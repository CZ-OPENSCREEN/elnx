from django.core.exceptions import BadRequest
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import ScryptPasswordHasher
from django.contrib import auth
from django.db.models import Q
from django.conf import settings

User = auth.get_user_model()


class ScreenxModelBackend(ModelBackend):
    """
    Authentication backend which allows users to authenticate using either their
    username or email address

    Source: https://stackoverflow.com/a/35836674/59984
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not kwargs.get("i_promise_i_will_verify_2FA"):
            # prevent login through any kind of Django built-in login mechanism
            # (admin has its own login page, who know what's there)
            return None

        if password is None:
            return None

        user_model = User

        if username is None:
            username = kwargs.get(user_model.USERNAME_FIELD)

        # The `username` field is allows to contain `@` characters so
        # technically a given email address could be present in either field,
        # possibly even for different users, so we'll query for all matching
        # records and test each one.
        users = user_model._default_manager.filter(
            Q(**{user_model.USERNAME_FIELD: username})
        )

        if getattr(settings, "LOGIN_EMAIL", False):
            users |= user_model._default_manager.filter(email__iexact=username)

        # Test whether any matched user has the provided password:

        for user in users:
            if user.check_password(password):
                return user
        if not users:
            # Run the default password hasher once to reduce the timing
            # difference between an existing and a non-existing user (see
            # https://code.djangoproject.com/ticket/20760)
            user_model().set_password(password)
        return None


class PasswordlessAuthBackend(ModelBackend):
    """Log in to Django without providing a password.

    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not request or not request.user.is_superuser:
            return None
        if not kwargs.get("allow_password_bypass"):
            return None
        try:
            return User.objects.get(username=username)
        except User.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None


class ScreenXScryptPasswordHasher(ScryptPasswordHasher):
    parallelism = 1 # it does not work anyway and runs serially
    work_factor = 2 ** 18 # better use the time to increase the memory consumption
    maxmem = 300_000_000 # to 256M, so good luck running 1000 threads on your GPU

class ScreenXTestOnlyPasswordHasher(ScryptPasswordHasher):
    # faster, only for tests
    parallelism = 1
    work_factor = 2 ** 1

    def encode(self, password, salt, n=None, r=None, p=None):
        if "test" not in password.lower() and password != "password":  # noqa: S105
            # prevent accidental real usage
            raise BadRequest(f"Password {password} must contain 'test'")
        return super().encode(password, salt, n, r, p)


    def verify(self, password, encoded):
        if "test" not in password.lower():
            return False
        return super().verify(password, encoded)
