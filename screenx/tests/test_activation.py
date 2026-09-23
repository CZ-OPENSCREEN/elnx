import time
from unittest.mock import patch

from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import signing
from django.test import TestCase, override_settings
from django.urls import reverse

from screenx.views_users import REGISTRATION_SALT

User = get_user_model()


def make_activation_key(username, salt=REGISTRATION_SALT, age_days=0):
    """
    Build an activation key the same way django-registration does
    (HMAC-signed timestamped username).

    ``age_days`` allows signing with a backdated timestamp to produce
    an expired key.

    """
    with patch.object(time, "time", return_value=time.time() - age_days * 86400):
        return signing.dumps(obj=username, salt=salt)


@override_settings(PWNED_PASSWORDS_MOCK=True)
class ScreenxActivationViewTest(TestCase):

    # password used for the activation POST flow; passes all
    # AUTH_PASSWORD_VALIDATORS and the (mocked) breach check
    new_password = "n0t-So-s3cret-pass-test"  # noqa: S105

    def setUp(self):
        # mirror an invited user: inactive account created by the invite
        # flow (UserInviteForm) with an empty password
        self.user = User(
            username="invitee",
            email="invitee@example.com",
            is_active=False,
        )
        self.user.save()

    def get_init_data(self, activation_key):
        # with "Accept: application/json" the view returns init_data() as JSON
        response = self.client.get(
            reverse("activate", args=[activation_key]),
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def post_activation(self, activation_key, username="activated-user"):
        response = self.client.post(
            reverse("activate", args=[activation_key]),
            data={
                "username": username,
                "password1": self.new_password,
                "password2": self.new_password,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    #
    # GET (init_data) -- valid keys
    #

    def test_init_data_with_valid_key(self):
        key = make_activation_key(self.user.username)
        data = self.get_init_data(key)
        self.assertTrue(data["status"])
        # the activation form is pre-filled with the invited user's e-mail
        self.assertIn("invitee@example.com", str(data["form"]))
        # user was not activated by the GET request alone
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    #
    # GET (init_data) -- invalid keys
    #

    def test_init_data_with_garbage_key(self):
        data = self.get_init_data("not-a-valid-key")
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The activation key you provided is invalid."
        )

    def test_init_data_with_wrong_salt_key(self):
        key = make_activation_key(self.user.username, salt="some-other-salt")
        data = self.get_init_data(key)
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The activation key you provided is invalid."
        )

    def test_init_data_with_tampered_key(self):
        key = make_activation_key(self.user.username)
        data = self.get_init_data(key[:-2] + "xx")
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The activation key you provided is invalid."
        )

    def test_init_data_with_expired_key(self):
        # ACCOUNT_ACTIVATION_DAYS is 30, sign with a 40 days old timestamp
        key = make_activation_key(self.user.username, age_days=40)
        data = self.get_init_data(key)
        self.assertFalse(data["status"])
        self.assertEqual(data["message"], "This account has expired.")

    def test_init_data_with_unknown_username_key(self):
        key = make_activation_key("nobody")
        data = self.get_init_data(key)
        self.assertFalse(data["status"])

    #
    # POST (activate) -- valid keys
    #

    def test_activation_with_valid_key(self):
        key = make_activation_key(self.user.username)
        data = self.post_activation(key)
        self.assertTrue(data.get("status"), data)

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertEqual(self.user.username, "activated-user")
        self.assertTrue(self.user.check_password(self.new_password))
        # the user was logged in by the view
        self.assertIn(SESSION_KEY, self.client.session)

    def test_activation_with_unknown_username_key(self):
        key = make_activation_key("nobody")
        data = self.post_activation(key)
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The account you attempted to activate is invalid."
        )

    #
    # POST (activate) -- invalid keys
    #

    def test_activation_with_garbage_key(self):
        data = self.post_activation("not-a-valid-key")
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The activation key you provided is invalid."
        )
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_activation_with_wrong_salt_key(self):
        key = make_activation_key(self.user.username, salt="some-other-salt")
        data = self.post_activation(key)
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"], "The activation key you provided is invalid."
        )

    def test_activation_with_expired_key(self):
        key = make_activation_key(self.user.username, age_days=40)
        data = self.post_activation(key)
        self.assertFalse(data["status"])
        self.assertEqual(data["message"], "This account has expired.")
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_activation_of_already_activated_user(self):
        self.user.is_active = True
        self.user.save()
        key = make_activation_key(self.user.username)
        data = self.post_activation(key)
        # django-registration refuses to re-activate an active account
        self.assertFalse(data["status"])
        self.assertEqual(
            data["message"],
            "The account you tried to activate has already been activated.",
        )
