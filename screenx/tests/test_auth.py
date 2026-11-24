import re
import time
from typing import Any
import unittest.mock
from urllib.parse import urlsplit

import pyotp
from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.core import mail
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import resolve, reverse
from django.utils import timezone

from screenx.forms import UserForm
from screenx.models import User, UserGroup
from screenx.views_users import RegistrationView, verify_totp


@override_settings(
    LOGIN_EMAIL=True,
    TWOFA_DISABLED=False,
    PWNED_PASSWORDS_MOCK=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["screenx.auth_backends.ScreenXTestOnlyPasswordHasher"],
)
class AccountSecurityTests(TestCase):
    password1 = "první-test-password1"
    replacement = "další-test-password"

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="invitee",
                                            email="invitee@example.com",
                                            password=cls.password1)

    def get_mail_link(self, receiving_email):
        assert mail.outbox[-1].to == [receiving_email]
        link = re.search(r"https?://\S+", mail.outbox[-1].body + "")
        assert link is not None, f"link not found in email: {mail.outbox[-1]}"
        return urlsplit(link.group(0)).path

    def reset_link(self):
        response = self.client.post(reverse("reset-password"), {"email": self.user.email})
        assert response.json()["status"]
        return self.get_mail_link(self.user.email)

    def authenticated_browser(self, user: User):
        browser = Client()
        browser.force_login(user)
        response = browser.get(reverse("profile"), HTTP_ACCEPT="application/json")
        assert response.status_code == 200
        assert response.wsgi_request.user.pk == user.pk
        return browser

    def assert_profile_denied(self, browser: Client):
        response = browser.get(reverse("profile"), HTTP_ACCEPT="application/json")
        assert not response.wsgi_request.user.is_authenticated
        assert response.status_code in {302, 401, 403}

    # -------------------- TESTS

    def test_email_password_reset_then_totp_login(self):
        self.user.twofa = pyotp.random_base32()
        self.user.twofa_method = "auth"
        self.user.save()

        existing_session = self.authenticated_browser(self.user)
        link = self.reset_link()
        form = self.client.get(link, HTTP_ACCEPT="application/json").json()
        assert form["username"] == self.user.username
        passwords = {"password": self.replacement, "password_again": self.replacement}
        assert self.client.post(link, passwords).json()["status"] is True
        self.assert_profile_denied(existing_session)

        login = reverse("login")
        credentials = {"username": self.user.email, "password": self.replacement}
        challenge = self.client.post(login, credentials).json()
        assert challenge["twofa_method"] == "auth"
        assert SESSION_KEY not in self.client.session
        otp = pyotp.TOTP(self.user.twofa).now()
        assert self.client.post(login, {**credentials, "otp": otp}).json()["status"] is True
        assert self.client.session[SESSION_KEY] == str(self.user.pk)

    def test_password_login_without_two_factor(self):
        credentials = {"username": self.user.username, "password": self.password1}
        assert self.client.post(reverse("login"), credentials).json()["status"]
        assert self.client.session[SESSION_KEY] == str(self.user.pk)

    def test_invite_activate_and_deactivate(self):
        group = UserGroup.objects.create(name="Lab")
        self.user.user_groups.add(group, through_defaults={"head": True})
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        manager = Client()
        manager.force_login(self.user)
        invite = reverse("invite")
        assert manager.post(invite, {"email": "invalid", "usergroup": group.pk}).json()["status"] is False
        email = "new-member@example.com"
        assert manager.post(invite, {"email": email, "usergroup": group.pk}).json()["status"] is True
        member = User.objects.get(email=email)
        assert member.is_active is False
        assert {*member.user_groups.values_list("pk", flat=True)} == {group.pk}

        link = self.get_mail_link(email)
        assert self.client.get(link, HTTP_ACCEPT="application/json").json()["status"] is True

        form = {"username": "new-member", "password1": self.password1, "password2": "something-else"}
        assert self.client.post(link, form).json()["status"] is False

        form = {"username": "new-member", "password1": self.password1, "password2": self.password1}
        assert self.client.post(link, form).json()["status"] is True
        assert self.client.session[SESSION_KEY] == str(member.pk)

        credentials = {"username": form["username"], "password": self.password1}
        self.client.logout()
        assert self.client.post(reverse("login"), credentials).json()["status"]
        assert manager.post(reverse("users:deactivate"), {"id": member.pk}).json()["status"]
        member = User.objects.get(email=email)
        assert member.is_active is False
        self.assert_profile_denied(self.client)
        fresh = Client()
        assert fresh.post(reverse("login"), credentials).json()["status"] is False
        assert SESSION_KEY not in fresh.session

    def test_group_head_can_only_manage_members_of_their_group(self):
        lab = UserGroup.objects.create(name="Lab A")
        self.user.user_groups.add(lab, through_defaults={"head": True})
        member = User.objects.create_user(username="lab-a-member")
        member.user_groups.add(lab)
        other = User.objects.create_user(username="lab-b-member")
        other.user_groups.add(UserGroup.objects.create(name="Lab B"))

        request = RequestFactory().get("/")
        request.user = self.user

        self.client.force_login(self.user)
        assert self.client.post(reverse("users:deactivate"), {"id": member.pk}).json()["status"]
        member = User.objects.get(pk=member.pk)
        assert member.is_active is False
        for ids in ([other.pk], [member.pk, other.pk]):
            with self.subTest(ids=ids):
                User.objects.filter(pk__in=ids).update(is_active=True)
                response = self.client.post(reverse("users:deactivate"), {"id": ids})
                states = list(User.objects.filter(pk__in=ids).values_list("is_active", flat=True))
                assert (response.status_code, states) == (403, [True] * len(ids))

    def test_reset_tokens_are_scoped_to_purpose_and_password_version(self):
        link = self.reset_link()
        activation_key = RegistrationView().get_activation_key(self.user)
        passwords = {"password": self.replacement, "password_again": self.replacement}
        wrong_link = reverse("reset-password-key", args=[activation_key])
        assert self.client.post(wrong_link, passwords).json()["status"] is False

        # Make activation otherwise eligible so account state cannot mask a token mix-up.
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        reset_key = resolve(link).kwargs["key"]
        activate = {"username": "activated", "password1": self.replacement, "password2": self.replacement}
        assert self.client.post(reverse("activate", args=[reset_key]), activate).json()["status"] is False, \
               "user was activated with password reset link"
        assert self.client.post(link, passwords).json()["status"] is False, \
               "inactive user changed password"
        self.user.refresh_from_db()
        assert not self.user.is_active
        assert self.user.check_password(self.password1)

        self.user.is_active = True
        self.user.save()
        assert self.client.post(link, passwords).json()["status"] is True
        assert self.client.post(link, passwords).json()["status"] is False
        self.user.refresh_from_db()
        assert self.user.check_password(self.replacement) is True

    def test_rejected_activation_preserves_account(self):
        key = RegistrationView().get_activation_key(self.user)
        form = {"username": "activated", "password1": self.replacement, "password2": self.replacement}
        for changes in ({"last_login": timezone.now()}, {"ldap": True}, {"password": "!disabled"}):
            with self.subTest(changes=changes):
                account: dict[str, Any] = {"last_login": None,
                                           "ldap": False,
                                           "password": self.user.password,
                                           "is_active": False}
                account.update(changes)
                user_qs = User.objects.filter(pk=self.user.pk)
                user_qs.update(**account)
                assert self.client.post(reverse("activate", args=[key]), form).json()["status"] is False
                assert user_qs.values(*account.keys(), "username").get() == {**account, "username": "invitee"}
                assert SESSION_KEY not in self.client.session

    def test_profile_requires_current_password_for_local_security_changes(self):
        base = {"username": self.user.username, "email": self.user.email, "twofa_method": "email", "extraData": "{}"}
        for enrolled, changes in (
            (False, {"first_name": "Edited"}),
            (False, {"passwd": self.replacement, "passwd_again": self.replacement}),
            (False, {"twofa_enabled": True}),
            (True, {"twofa_enabled": False}),
            (True, {"twofa_enabled": False, "first_name": "Edited2"}),
            (True, {"twofa_enabled": True, "twofa_method": "auth"}),
        ):
            for supplied in ("", "incorrect", self.password1):
                with self.subTest(enrolled=enrolled, changes=changes, supplied=supplied):
                    user = User.objects.get(pk=self.user.pk)
                    user.twofa = pyotp.random_base32() if enrolled else None
                    form = UserForm({**base, **changes, "current_password": supplied}, instance=user)
                    assert form.is_valid() == ({"first_name"} == changes.keys() or supplied == self.password1), \
                           f"{form.errors}"
                    if form.errors:
                        assert "current_password" in form.errors

    def test_login_aliases_share_one_lockout(self):
        self.user.twofa = pyotp.random_base32()
        self.user.twofa_method = "auth"
        self.user.save()
        for alias in [self.user.email, self.user.username] * 5:
            data = {"username": alias, "password": self.password1, "otp": "invalid"}
            assert self.client.post(reverse("login"), data).json()["twofa_failed"] is True
        data["otp"] = pyotp.TOTP(self.user.twofa).now()  # pyrefly: ignore[unbound-name]
        assert self.client.post(reverse("login"), data).json()["twofa_method"], "email_unlock"
        assert SESSION_KEY not in self.client.session

    def test_totp_step_is_consumed_even_for_an_already_loaded_user(self):
        self.user.twofa = pyotp.random_base32()
        self.user.save()
        # Two logins can both load their account before either acquires the login lock.
        second_login = User.objects.get(pk=self.user.pk)
        now = int(time.time())
        otp = pyotp.TOTP(self.user.twofa).at(now)
        with unittest.mock.patch("screenx.views_users.time.time", return_value=now):
            assert verify_totp(self.user, otp)
            assert not verify_totp(second_login, otp)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        url = reverse("logout")
        assert self.client.get(url).status_code == 405
        assert SESSION_KEY in self.client.session

    def test_logout_invalidates_existing_session_cookie(self):
        self.client.force_login(self.user)
        cookie = settings.SESSION_COOKIE_NAME
        retained = Client()
        retained.cookies[cookie] = self.client.cookies[cookie].value
        before = retained.get(reverse("profile"), HTTP_ACCEPT="application/json")
        assert before.status_code == 200
        assert before.wsgi_request.user.pk == self.user.pk

        self.client.post(reverse("logout"))
        after = retained.get(reverse("profile"), HTTP_ACCEPT="application/json")
        assert after.wsgi_request.COOKIES[cookie] == before.wsgi_request.COOKIES[cookie]
        assert not after.wsgi_request.user.is_authenticated
        assert after.status_code in {302, 401, 403}
