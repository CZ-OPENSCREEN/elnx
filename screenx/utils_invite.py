from collections import defaultdict

from django import forms as dj_forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.utils.datastructures import MultiValueDict
from django.urls import reverse
from django.conf import settings

from django_registration.backends.activation.views import (
    RegistrationView as BaseRegistrationView
)


from screenx import models as screenx_models

from . import forms

User = get_user_model()


class RegistrationView(BaseRegistrationView):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.send_email = True

    def get_email_context(self, activation_key):
        ret = super().get_email_context(activation_key)
        ret["activation_url"] = self.request.build_absolute_uri(
            reverse('activate', args=[activation_key])
        )
        ret["site_name"] = getattr(settings, "SITE_TITLE", "")
        return ret

    def register(self, form, send_email=True):
        self.send_email = send_email
        return super().register(form)

    def send_activation_email(self, user):
        if not self.send_email:
            return
        return super().send_activation_email(user)


class UserForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = User

    email = dj_forms.EmailField(required=False)


class UserInviteForm(dj_forms.ModelForm):

    class Meta(UserForm.Meta):
        model = User
        fields = ("username", "email")

    usergroup = forms.ModelMultipleField(screenx_models.UserGroup.objects.all(), required=False)
    group = forms.ModelMultipleField(Group.objects.all(), required=False)

    def clean_email(self):
        mail = self.cleaned_data["email"]
        if not mail:
            self.add_error(
                "email",
                self.fields["email"].error_messages["required"]
            )
        return mail


class InviteError(Exception):
    def __init__(self, errors, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.errors = errors


def invite_users(req, emails, group=None, usergroup=None, send_email=True, exist_ok=False):
    forms = []
    errors = []
    mail_set = set()
    mail_res = {}
    for mail in emails:
        if not mail or mail in mail_set:
            continue
        form = UserInviteForm(MultiValueDict({
            "email": [mail],
            "username": [f"__TEMP_{mail}"[:160]],
            "group": group or [],
            "usergroup": usergroup or [],
        }))
        forms.append(form)
        try:
            usr = User.objects.get(email__iexact=mail)
            if not exist_ok:
                errors.append(f"User with e-mail {mail} already exists")
            usr._created = False
            mail_res[usr.email.lower()] = usr
        except User.DoesNotExist:
            mail_set.add(mail)
            pass
    if errors:
        raise InviteError(errors)
    ferrors = defaultdict(set)
    for form in forms:
        if not form.is_valid():
            for k, v in form.errors.items():
                ferrors[k].update(v)
    if ferrors:
        raise InviteError({k: list(v) for k, v in ferrors.items()})
    else:
        for form in forms:
            rv = RegistrationView(request=req)
            new_user = rv.register(form, send_email)
            new_user._created = True
            mail_res[new_user.email.lower()] = new_user
            ugs = form.cleaned_data.get("usergroup")
            if ugs:
                new_user.user_groups.set(ugs)
            grp = form.cleaned_data.get("group")
            if grp:
                new_user.groups.set(grp)
        return mail_res
