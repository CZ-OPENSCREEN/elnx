import base64
import logging
import re
import secrets
import time

from collections import defaultdict
from typing import TypedDict, Annotated, NotRequired, Literal

import pyotp

from django.conf import settings
from django.contrib.auth import (
    _get_backends,  # noqa: PLC2701  # type: ignore
    authenticate,
    login,
    logout,
)
from django.contrib.auth.password_validation import validate_password

# from django.contrib.auth.forms import UserCreationForm
from django.contrib.messages import info, success
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import send_mail

# from django.contrib.auth.models import Group
from django.db import transaction

# from django.views.generic import View
from django.http import (
    HttpRequest,
    HttpResponseBadRequest,
    HttpResponseNotAllowed,
    HttpResponseRedirect,
    JsonResponse,
)
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods
from django_registration.backends.activation.forms import ActivationForm
from django_registration.backends.activation.views import ActivationView
from django_registration.backends.activation.views import RegistrationView as BaseRegistrationView

# from django.utils.datastructures import MultiValueDict
from django_registration.exceptions import ActivationError

from screenx.middleware import get_current_user  # , get_current_request
from screenx.utils.urls import path  # , user_view_permission
from screenx.password_validation import password_leak_count
from screenx.utils.db import get_cursor

# from screenx.api.serializers import ScreenXSerializer
from . import forms  # , views_cryo
from . import models as screenx_models
from .models import User
from .api.serializers import UserSerializer
from .base import Browse, ScreenxView
from .utils_invite import InviteError, UserForm, invite_users
from .utils_settings import GROUP_SETTINGS, CustomSettings, NotificationSettings

logger = logging.getLogger(__name__)
REGISTRATION_SALT = getattr(settings, "REGISTRATION_SALT", "registration")
# must differ from REGISTRATION_SALT, otherwise a reset key works as an activation key
PASSWORD_RESET_SALT = getattr(settings, "PASSWORD_RESET_SALT", "password-reset")
PASSWORD_RESET_MAX_AGE = 15 * 60


def password_reset_fingerprint(user) -> str:
    """Changes whenever the password changes, which makes reset keys single-use."""
    return salted_hmac(PASSWORD_RESET_SALT, user.password or "", algorithm="sha256").hexdigest()[:32]


def never_activated(user) -> bool:
    """
    Only invited accounts which have never been used may be activated by an activation key.
    Accounts deactivated later (is_active=False as well) must be re-invited by an admin.
    """
    return not user.is_active and user.last_login is None


def verify_totp(user, otp: str) -> bool:
    """
    Verifies TOTP code and rejects reuse of an already accepted time step.
    Must be called with the per-user login lock held.
    Originaly, we had pyotp.TOTP(user.twofa).verify(otp, valid_window=1)
    """
    totp = pyotp.TOTP(user.twofa)
    now = time.time()
    last_step = user.totp_last_step
    if getattr(settings, "TOTP_ANTI_REPLAY_MOCK", False):
        # disable for UI tests
        last_step = 0
    for offset in (-1, 0, 1):
        for_time = now + offset * totp.interval
        step = int(for_time // totp.interval)
        if step > last_step and totp.verify(otp, for_time=int(for_time)):
            user.totp_last_step = step
            user.save(update_fields=["totp_last_step"])
            return True
    return False

user_settings = CustomSettings()
user_settings.add_section("slack", "Slack notifications")
user_settings.add_section("zenodo", "Zenodo Integration")

user_notifications = NotificationSettings()
user_notifications.add_section("project", "Project")
user_notifications.add_setting("project", "Project.created", "Project created")
user_notifications.add_setting("project", "Project.role", "Project role changed")
user_notifications.add_setting("project", "Project.status", "Project status changed")

LOGIN_OPTIONS = []


def register_login_option(module, method, label):
    LOGIN_OPTIONS.append({"module": module, "method": method, "label": label})


def slack_name(user):
    res = []
    for ug in user.user_groups.all():
        res.append({
            "name": f"slack_name_{ug.pk}",
            "label": f"Slack member ID ({ug.name})",
            "type": str,
            "default": "",
        })
    return res


user_settings.add_dynamic_setting("slack", slack_name)

user_settings.add_setting(
    section="zenodo", name="zenodo_access_token", label="Zenodo access token", type=str, default=""
)
user_settings.add_setting(
    section="zenodo", name="zenodo_sand_access_token", label="Sandbox Zenodo access token",
    type=str, default=""
)


def is_user_2fa_locked(user):
    max_fail_count = 10
    # fail_count = screenx_models.LoginAttempt.objects\
    #     .filter(user=user)\
    #     .exclude(kind=screenx_models.LoginAttemptKind.failed_password)\
    #     .order_by('-id')\
    #     [:10]\
    #     .exclude(kind=screenx_models.LoginAttemptKind.ok)\
    #     .count()
    # fails with "Cannot filter a query once a slice has been taken." because it does not translate well into SQL or something
    # the SQL
    with get_cursor() as cur:
        cur.execute("""
            select count(*) filter (where kind <> 'ok' and kind <> 'ok_unlocked') from (
                select * from screenx_loginattempt
                where kind <> 'failed_password'
                  and user_id = %s
                order by id desc
                limit %s
            ) nested
        """, [user.pk, max_fail_count])
        fail_count = cur.fetchone()[0]
    logger.info("User %s has %s out of %s failed OTP attempts", user, fail_count, max_fail_count)
    return fail_count >= max_fail_count


def chunk_string(str, chunk_size):
    return "-".join(
        str[ix:ix+chunk_size]
        for ix in range(0, len(str), chunk_size)
    )


def mask_exceptions_hack(f):
    """
    Replaces all exceptions with Http 400 response to avoid sending debug page via email
    """
    def inner(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            logger.warning(
                "View failed, returning 400 to avoid sending sensitive data via e-mail",
                exc_info=e
            )
            return HttpResponseBadRequest("Internal server error")
    return inner


# it would be security bug if we login user and
# THEN fail to commit a transaction with LoginAttempt write
@method_decorator(transaction.non_atomic_requests, name='dispatch')
class Login(ScreenxView):

    app = "simpleForm"

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["component"] = "login"
        ret["label"] = "Login"
        ret["loginOptions"] = LOGIN_OPTIONS

        return ret

    @method_decorator(sensitive_post_parameters("password", "otp"))
    @method_decorator(sensitive_variables("password", "otp", "otp_code", "otp_num"))
    @method_decorator(mask_exceptions_hack)
    def post(self, req: HttpRequest):
        username = req.POST["username"]
        password = req.POST["password"]
        user = authenticate(
            req, username=username, password=password, i_promise_i_will_verify_2FA=True
        )
        # attempts must be recorded for the authenticated account, the login name may differ
        # from username (e-mail login, case-insensitive LDAP), which would bypass 2FA lockout
        user_id = (
            user.pk if user is not None
            else User.objects.filter(username=username).values_list('pk', flat=True).first()
        )

        def record_attempt(kind: screenx_models.LoginAttemptKind):
            attempt = screenx_models.LoginAttempt(
                user_id=user_id,
                kind=kind,
                username=username,
            )
            attempt.save()

        def successful_login():
            record_attempt(screenx_models.LoginAttemptKind.ok)
            login(req, user)
            return JsonResponse({"status": True, })

        def send_2fa_unlock_mail():
            token_len = 16
            # the user has entered invalid OTP code too many times:
            #  * we send 16-character code which is unfeasible to bruteforce
            #  * after entering the correct code:
            #     - if twofa_method == 'email': user is logged in
            #     - if twofa_method == 'auth': user needs to enter the TOTP code
            #       to avoid account compromise if email is compromised
            otp_code = base64.b32encode(
                secrets.token_bytes(token_len)
            )[:token_len].decode().lower()
            lv = screenx_models.LoginVerification.create(user, otp_code, is_unlock=True)
            site = settings.SITE_TITLE
            chunked_string = chunk_string(otp_code, 4)
            send_mail(
                f"{site} 2FA unlock",
                f"You have exceeded the maximum number of unsuccessful logins to {site}.\n"
                f"Please enter the following code to unlock your account: {chunked_string}\n\n"
                "If this wasn't you who entered the invalid code multiple times, "
                "please also reset your password.",
                settings.DEFAULT_FROM_EMAIL, [user.email]
            )
            return JsonResponse({
                "status": True,
                "twofa_expires": lv.expires(),
                "twofa_method": "email_unlock"
            })

        def send_otp_mail():
            otp_num = f"{secrets.randbelow(1000_000):06}"
            lv = screenx_models.LoginVerification.create(user, otp_num)
            send_mail(
                f"{settings.SITE_TITLE} login",
                f"Your one time password for log into {settings.SITE_TITLE} is: " +
                chunk_string(otp_num, 3),
                settings.DEFAULT_FROM_EMAIL, [user.email]
            )
            return JsonResponse({
                "status": True,
                "twofa_expires": lv.expires(),
                "twofa_method": twofa_method.name,
            })

        if user is None:
            record_attempt(screenx_models.LoginAttemptKind.failed_password)
            if settings.DEBUG or "@" in username:
                # email addresses also leak from Password Reset, no need to hide them here
                return JsonResponse({
                    "status": False,
                    "user_exists": user_id is not None,
                })
            else:
                return JsonResponse({
                    "status": False
                })

        if not user.is_active:
            return JsonResponse({
                "status": False,
                "user_deactivated": True,
            })

        if not user.ldap:  # not our problem I guess

            pwned_count = password_leak_count(password)
            if pwned_count is None and not user.twofa:
                # service is down, allow access only to users with 2FA
                raise Exception(
                    "haveibeenpwned range service is down and user does not have 2FA enabled"
                )
            if pwned_count:
                return JsonResponse({
                    "status": False,
                    "pwned": pwned_count,
                })

        if not user.twofa or getattr(settings, "TWOFA_DISABLED", False):
            return successful_login()
        otp = req.POST.get("otp")
        twofa_method = User.TwofaMethods(user.twofa_method)
        if otp:
            otp = otp.replace(" ", "").replace("-", "").lower()
            with transaction.atomic(durable=True):
                with get_cursor() as cur:
                    if not settings.DEBUG:
                        cur.execute("SET LOCAL idle_in_transaction_session_timeout = '15s'")
                        cur.execute("SET LOCAL lock_timeout = '15s'")
                    # prevent getting more attempts through race conditions
                    # OTP validation MUST take this transaction-scoped exclusive lock
                    cur.execute("SELECT pg_advisory_xact_lock('screenx_user'::regclass::oid::int, %s)", [user.pk])
                locked = is_user_2fa_locked(user)
                if not locked and twofa_method is User.TwofaMethods.auth:
                    if verify_totp(user, otp):
                        return successful_login()
                    record_attempt(screenx_models.LoginAttemptKind.failed_twofa_code)
                    return JsonResponse({
                        "status": False,
                        "twofa_failed": True
                    })
                else:
                    lv = screenx_models.LoginVerification.objects.filter(
                        user=user
                    ).order_by("-created").first()
                    if locked and len(otp) < 10:
                        return send_2fa_unlock_mail()
                    if lv is not None and (lv.expires() < timezone.now() or lv.is_used):
                        return JsonResponse({
                            "status": False,
                            "twofa_expired": True,
                        })
                    if not lv.verify_code(otp):
                        record_attempt(
                            screenx_models.LoginAttemptKind.failed_unlock_code
                            if lv.is_unlock else screenx_models.LoginAttemptKind.failed_twofa_code
                        )
                        return JsonResponse({
                            "status": False,
                            "twofa_failed": True
                        })
                    lv.is_used = True
                    lv.save()
                    record_attempt(screenx_models.LoginAttemptKind.ok_unlocked)
                    if twofa_method is User.TwofaMethods.email:
                        return successful_login()
                    # this was only 2FA unlock, now also request the real TOTP code
                    return JsonResponse({
                        "status": True,
                        "twofa_locked": False,
                        "twofa_method": twofa_method.name,
                    })
        locked = is_user_2fa_locked(user)
        if locked:
            return send_2fa_unlock_mail()

        if twofa_method is User.TwofaMethods.email:
            return send_otp_mail()
        return JsonResponse({
            "status": True,
            "twofa_method": twofa_method.name,
        })

    def get(self, request):
        if request.user.is_authenticated:
            return HttpResponseRedirect("/")
        return super().get(request)

    @classmethod
    def logout(cls, req):
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        logout(req)
        if getattr(settings, "LOGOUT_REDIRECT", False):
            return HttpResponseRedirect("/")
        return JsonResponse({
            "status": True,
        })


type ProfileHookType = Literal['main', 'tab']

class ProfileHookProps(TypedDict):
    label: NotRequired[str]
    icon: NotRequired[str]
    name: NotRequired[Annotated[str, "Unique for identification"]]
    init_data: NotRequired[Annotated[
        bool,
        (
            "Profile app wil take care of initial data fetch. "
            "Component must export 'getData' function."
        )
    ]]
    hide_if_empty: NotRequired[Annotated[bool, "Hide component if initial data fetch results in no data"]]

class ProfileHookDefinition(TypedDict, ProfileHookProps):
    module: Annotated[str, "Module name (this module)"]
    component: Annotated[str, "Component name located in [your_module_vue_dir]/hooks"]
    type: Literal["main", "tab"]

class ProfileUpdate(ScreenxView):

    app = "profile"
    title = "User profile"
    form_class = forms.UserForm
    success_url = reverse_lazy("profile")

    _hooks: dict[ProfileHookType, list[ProfileHookDefinition]] = {"main": [], "tab": []}

    @classmethod
    def hook(
        cls, module: str, component: str, type: Literal["main", "tab"] = "main", props: ProfileHookProps | None = None
    ):
        hook = ProfileHookDefinition(
            module=module, component=component, type=type,
            **(props or {})
        )
        cls._hooks[type].append(hook)

    @property
    def notifications(self):
        return screenx_models.Notification.objects.filter(
            user=self.request.user
        ).exclude(type="object")

    def init_provide(self):
        ret = super().init_provide()
        if User.user_groups.through.objects.filter(head=True).count() > 0:
            ret["groupSettings"] = GROUP_SETTINGS
        return ret

    def init_data(self, *args, **kwargs):
        user = self.request.user
        form = self.form_class(instance=user)
        form.fields["username"].disabled = True
        form.fields["username"].help_text = ""
        form.fields["username"].required = False
        form.fields["email"].disabled = True

        us = user.settings or {}
        usettings = user_settings.get_settings(us.get("settings") or {}, user)

        ret = {
            **super().init_data(),
            "form": forms.ScreenxSerializer(form, True).get_result(),
            "twofa": not getattr(us, "TWOFA_DISABLED", False),
            # "deviceBooking": (
            #     # getattr(settings, "DEVICE_BOOKING", False)
            #     apps.is_installed("sxassay.device_booking")
            #     and user_view_permission(user, name="device-calendar")
            # ),
            "notifications": user_notifications.get_settings(user),
            "settings": usettings,
            "hooks": self._hooks,
        }
        return ret

    def post(self, req):
        user = self.request.user
        form = self.form_class(req.POST, instance=user)

        if form.is_valid():
            auth = User.TwofaMethods.auth
            orig_tfa = User.TwofaMethods(user.twofa_method) if user.twofa else None
            new_user = form.save(commit=False)
            tfaval = form.twofa_vals(new_user)
            current_tfa = (
                User.TwofaMethods(form.cleaned_data["twofa_method"])
                if form.cleaned_data["twofa_enabled"] else None
            )
            # print(orig_tfa, current_tfa, tfaval)
            if orig_tfa is not auth and current_tfa is auth:
                auth_confirm = form.cleaned_data["twofa_auth_confirm"].replace(" ", "")
                if auth_confirm:
                    ck = form.cleaned_data["twofa_auth_confirm_key"]
                    otp = pyotp.TOTP(ck).now()
                    if otp != auth_confirm:
                        return JsonResponse({
                            "status": True,
                            "otpError": True,
                            "confirmAuth": new_user.twofa,
                        })
                    else:
                        new_user.twofa = ck
                else:
                    return JsonResponse({
                        "status": True,
                        "confirmAuth": new_user.twofa,
                        "twofa_authenticator": tfaval["twofa_authenticator"],
                    })
            new_user.save()
            sform = forms.ScreenxSerializer(form).get_result()
            sform["data"].update(tfaval)
            pns = sform["data"]["phone_numbers"]
            if pns:
                pns = pns.split(",")
            else:
                pns = []
            sform["data"]["phone_numbers"] = pns
            # ed = req.POST.get("extraData")
            ed = form.cleaned_data["extraData"]
            if ed:
                # ed = json.loads(ed)
                if "notifications" in ed:
                    cnot = defaultdict(defaultdict)
                    for cn in self.notifications:
                        cnot[cn.key][cn.type] = cn
                        # nl.append(cn)
                    new_not = []
                    for nn in ed["notifications"]:
                        key = nn["name"]
                        for t, val in nn["value"].items():
                            if t in cnot[key]:
                                cn = cnot[key][t]
                                if cn.enabled != val:
                                    cn.enabled = val
                                    cn.save()
                            else:
                                new_not.append(
                                    screenx_models.Notification(
                                        user=req.user,
                                        key=key,
                                        enabled=val,
                                        type=t
                                    )
                                )
                    if new_not:
                        screenx_models.Notification.objects.bulk_create(new_not)
                if "settings" in ed:
                    user.settings = user.settings or {}
                    user.settings.setdefault("settings", {}).update(ed["settings"])
                    user.save()

            return JsonResponse({
                "status": True,
                "form": sform
            })
        else:
            return JsonResponse({
                "form": forms.ScreenxSerializer(form).get_result()
            })


# class UserForm(UserCreationForm):

#     class Meta(UserCreationForm.Meta):
#         model = User

#     email = dj_forms.EmailField(required=False)


class RegistrationView(BaseRegistrationView):

    def get_email_context(self, activation_key):
        ret = super().get_email_context(activation_key)
        ret["activation_url"] = self.request.build_absolute_uri(
            reverse('activate', args=[activation_key])
        )
        ret["site_name"] = getattr(settings, "SITE_TITLE", "")
        return ret


class ScreenxActivationView(ScreenxView):

    def init_data(self, *args, **kwargs):
        # rv = RegistrationView(request=self.request)
        # print(rv.get_activation_key(User.objects.get(username="test")))

        try:
            key_form = ActivationForm({"activation_key": self.activation_key})
            if not key_form.is_valid():
                raise ActivationError(str(key_form.errors["activation_key"][0]))
            username = key_form.cleaned_data["activation_key"]
            if not username:
                raise ActivationError(
                    ActivationView.ALREADY_ACTIVATED_MESSAGE, code="already_activated"
                )
            user = User.objects.get(username=username)
            if not never_activated(user):
                raise ActivationError(ActivationView.ALREADY_ACTIVATED_MESSAGE, code="already_activated")
            email = user.email
            return {
                **super().init_data(),
                "form": forms.ScreenxSerializer(
                    UserForm(initial={'email': email})
                ).get_result(),
                "status": True,
            }
        except Exception as err:
            logger.warning("Request %s init_data failed", self.request.path, exc_info=True)
            return {
                **super().init_data(),
                "status": False,
                "message": str(err.args[0])
            }

    def get(self, req, activation_key):
        self.activation_key = activation_key
        return super().get(req)

    def post(self, req, activation_key):
        form = UserForm(req.POST)
        if form.is_valid():
            try:
                av = ActivationView(request=self.request)
                key_form = ActivationForm({"activation_key": activation_key})
                if not key_form.is_valid():
                    raise ActivationError(str(key_form.errors["activation_key"][0]))
                # all checks must pass before the account is activated
                user = av.get_user(key_form.cleaned_data["activation_key"])
                if not never_activated(user):
                    raise ActivationError(
                        ActivationView.ALREADY_ACTIVATED_MESSAGE, code="already_activated"
                    )
                if not user.has_usable_password() or user.ldap:
                    return JsonResponse({
                        "status": False,
                        "message": "This user cannot be activated",
                    })
                user = av.activate(key_form)
                user.username = form.cleaned_data["username"]
                user.set_password(form.cleaned_data["password1"])
                user.save()
                _, backend_path = _get_backends(True)[0]
                login(req, user, backend_path)
                return JsonResponse({
                    "status": True,
                })
            except ActivationError as e:
                logger.warning("Failed to activate user", exc_info=True)
                return JsonResponse({
                    "status": False,
                    "message": str(e.args[0]),
                })

        else:
            return JsonResponse({
                "status": False,
                "form": forms.ScreenxSerializer(form).get_result(),
            })


# class UserInviteForm(dj_forms.ModelForm):

#     class Meta(UserForm.Meta):
#         model = User
#         fields = ("username", "email")

#     usergroup = forms.ModelMultipleField(screenx_models.UserGroup.objects.all(), required=False)
#     group = forms.ModelMultipleField(Group.objects.all(), required=False)

#     def clean_email(self):
#         mail = self.cleaned_data["email"]
#         if not mail:
#             self.add_error(
#                 "email",
#                 self.fields["email"].error_messages["required"]
#             )
#         return mail


class ScreenxInviteView(ScreenxView):

    @transaction.atomic
    def post(self, req):
        mails = re.split(
            r"\s+", req.POST.get("email"), re.S
        )
        try:
            ms = invite_users(req, mails, req.POST.getlist("group"), req.POST.getlist("usergroup"))
            return JsonResponse({
                "status": True,
                "count": len(ms),
            })
        except InviteError as e:
            logger.warning("Failed to invite users", exc_info=True)
            return JsonResponse({
                "status": False,
                "errors": e.errors
            })
        # forms = []
        # errors = []
        # mail_set = set()
        # for mail in mails:
        #     if not mail or mail in mail_set:
        #         continue
        #     mail_set.add(mail)
        #     form = UserInviteForm(MultiValueDict({
        #         "email": [mail],
        #         "username": [f"__TEMP_{mail}"[:160]],
        #         "group": req.POST.getlist("group"),
        #         "usergroup": req.POST.getlist("usergroup"),
        #     }))
        #     forms.append(form)
        #     try:
        #         User.objects.get(email=mail)
        #         errors.append(f"User with e-mail {mail} already exists")
        #     except User.DoesNotExist:
        #         pass
        # if errors:
        #     return JsonResponse({
        #         "status": False,
        #         "messages": errors
        #     })
        # ferrors = defaultdict(set)
        # for form in forms:
        #     if not form.is_valid():
        #         for k, v in form.errors.items():
        #             ferrors[k].update(v)
        # if ferrors:
        #     return JsonResponse({
        #         "status": False,
        #         "errors": {k: list(v) for k, v in ferrors.items()},
        #     })
        # else:
        #     for form in forms:
        #         rv = RegistrationView(request=req)
        #         new_user = rv.register(form)
        #         ugs = form.cleaned_data.get("usergroup")
        #         if ugs:
        #             new_user.user_groups.set(ugs)
        #         grp = form.cleaned_data.get("group")
        #         if grp:
        #             new_user.groups.set(grp)
        #     return JsonResponse({
        #         "status": True,
        #         "count": len(mail_set),
        #     })


def load_password_reset_key(key):
    """
    Validate a password reset key.
    Returns (user, error): exactly one of them is not None.
    """
    try:
        payload = signing.loads(
            key,
            salt=PASSWORD_RESET_SALT,
            max_age=PASSWORD_RESET_MAX_AGE,
        )
        if not isinstance(payload, dict):
            raise signing.BadSignature()
    except signing.SignatureExpired:
        return None, "Password reset key is expired"
    except signing.BadSignature:
        return None, "Password reset key is not valid"
    try:
        user = User.objects.get(username=payload.get("u"))
    except User.DoesNotExist:
        return None, "This user no longer exist"
    if not constant_time_compare(str(payload.get("p")), password_reset_fingerprint(user)):
        # the password was changed since the key was issued (key already used)
        return None, "Password reset key is not valid"
    if not user.is_active:
        return None, "This user account is disabled"
    if not user.has_usable_password() or user.ldap:
        return None, "Cannot change password for this user"
    return user, None


class ScreenxPasswordResetView(ScreenxView):

    app = "simpleForm"

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["resetKey"] = self.key
        if self.key:
            user, error = load_password_reset_key(self.key)
            if error:
                ret["resetError"] = error
                ret["resetUrl"] = reverse("reset-password")
            else:
                ret["username"] = user.get_username()
        ret["component"] = "passwordReset"
        ret["label"] = "Reset password"
        return ret

    def get(self, req, key=None):
        self.key = key
        if req.user.is_authenticated:
            return HttpResponseRedirect("/")
        return super().get(req)

    def post(self, req, key=None):
        if key is None:
            email = req.POST["email"].strip()
            try:
                user = User.objects.get(email=email)
                if not user.is_active:
                    return JsonResponse({
                        "status": False,
                        "error": "This user account is disabled",
                    })
                if not user.has_usable_password() or user.ldap:
                    return JsonResponse({
                        "status": False,
                        "error": "Cannot change password for this user",
                    })
                key = signing.dumps(
                    obj={"u": user.get_username(), "p": password_reset_fingerprint(user)},
                    salt=PASSWORD_RESET_SALT,
                )
                lnk = req.build_absolute_uri(reverse('reset-password-key', args=[key]))
                send_mail(
                    f"{settings.SITE_TITLE} password reset",
                    f"You can reset your password to {settings.SITE_TITLE} by clicking this link: "
                    f"{lnk}\n\n"
                    f"Link will be valid for {PASSWORD_RESET_MAX_AGE // 60} minutes",
                    settings.DEFAULT_FROM_EMAIL, [email]
                )
                return JsonResponse({"status": True})

            except User.DoesNotExist:
                return JsonResponse({
                    "status": False,
                    "error": "User with this e-mail does not exist"
                })
        else:
            password = req.POST.get("password")
            password_again = req.POST.get("password_again")
            user, error = load_password_reset_key(key)
            if not error and password != password_again:
                error = "Passwords must match"
            if not error:
                try:
                    validate_password(password, user)
                    user.set_password(password)
                    user.save()
                except ValidationError as ve:
                    error = "  ".join(ve.messages)
            if error:
                return JsonResponse({
                    "status": False, "error": error
                })
            else:
                return JsonResponse({
                    "status": True, "redirect": reverse("login")
                })


def session_expiration(req):
    expires = getattr(req.session, "expire_date", None)
    return JsonResponse({
        "expiration": expires,
    })


@require_http_methods(["GET", "POST"])
def object_notifications(req: HttpRequest):
    try:
        data = req.GET if req.method == "GET" else req.POST
        model = data["model"]
        pk = data["pk"]
        key = f"{model}.ID-{pk}"
        try:
            obj = screenx_models.Notification.objects.get(
                user=req.user, key=key
            )
        except screenx_models.Notification.DoesNotExist:
            obj = screenx_models.Notification(
                user=req.user, key=key, type="object"
            )
        if req.method == "POST":
            enabled = bool(int(data["enabled"]))
            obj.enabled = enabled
            obj.save()
        return JsonResponse({
            "status": obj.enabled if obj.pk else None,
        })
    except Exception:
        logger.warning("Failed %s object_notifications", req.method, exc_info=True)
        return HttpResponseBadRequest()


def unsubscribe_notifications(req, model, pk):
    if model and pk:
        obj, _ = screenx_models.Notification.objects.get_or_create(
            user=req.user, key=f"{model}.ID-{pk}", type="object"
        )
        obj.enabled = False
        obj.save()
        success(req, "You have unsubscribed from E-mail notifications for this object")
    else:
        info(req, "Missing parameters")

    return HttpResponseRedirect("/")


class UserBrowse(Browse):

    model = User
    serializer = UserSerializer
    idlist_fp = False
    app_namespace = "users"

    filters = {
        "user_groups": {
            "type": "select",
            "name": "user_groups",
            "label": "User groups",
            # "public": False,
            "model": "screenx.UserGroup",
            "public": False,
            "filter": lambda value: User.objects.filter(
                user_groups__in=value
            ).values_list("pk", flat=True),
        },
        "twofa": None,
        "twofa_method": None,
        "date_joined": None,
        "ldap": None,
        "password": None,
        "is_superuser": None,
        "is_staff": None,
        "phone_numbers": None,
        "tags": None,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    @classmethod
    def get_groups_head(cls, user):
        if not user.is_authenticated:
            return []

        utg = User.user_groups.through
        groups = utg.objects.filter(head=True, user=user).values_list("usergroup_id", flat=True)
        if not groups:
            return []
        return groups

    @classmethod
    def get_ids(cls, *args, **kwargs):
        user = get_current_user()
        # utg = User.user_groups.through
        # groups = cls.get_groups_head(user)
        # ret = utg.objects.filter(usergroup_id__in=groups).order_by(
        #     "user__last_name", "user__first_name", "user__username"
        # ).values_list("user_id", flat=True)
        # return ret
        return User.objects.filter(
            user_groups__in=user.user_groups.all()
        ).order_by("last_name", "first_name", "username").values_list("pk", flat=True)

    def get_object(self, pk):
        groups = set(self.get_groups_head(self.request.user))
        ret = super().get_object(pk)
        if ret and not (
            set(ret.first().user_groups.all().values_list("pk", flat=True)) and groups
        ):
            raise PermissionDenied()
        return ret

    @classmethod
    def urls(cls):
        ret = super().urls()
        ret.append(path("deactivate", cls.deactivate_users, name="deactivate"))
        return ret

    @classmethod
    def deactivate_users(cls, req):
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        user = req.user
        groups = set(cls.get_groups_head(user))
        td = User.objects.filter(pk__in=req.POST.getlist("id"))
        for u in td:
            if not (set(u.user_groups.all().values_list("pk")) and groups):
                raise PermissionDenied()
            u.is_active = not u.is_active
        for u in td:
            u.save()

        return JsonResponse({"status": True})
