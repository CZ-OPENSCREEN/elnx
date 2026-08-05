import logging
import hashlib
import os
import tempfile
import time
import uuid

from django.forms import ValidationError
from django.views.decorators.debug import sensitive_variables
from django.conf import settings
import requests
from screenx.file_utils import join_path

logger = logging.getLogger(__name__)


@sensitive_variables()
def get_leaked_password_list(hash_start: str) -> None | dict[str, int]:
    assert len(hash_start) == 5

    def parse(lines):
        return {hash.lower(): int(count) for hash, count in (line.split(':') for line in lines)}
    cache_dir = join_path(tempfile.gettempdir(), "haveibeenpwned_cache")
    cache_file = join_path(cache_dir, hash_start)
    max_age = 24 * 60 * 60
    if os.path.exists(cache_file) and (time.time() - os.path.getmtime(cache_file)) < max_age:
        with open(cache_file) as f:
            return parse(f.readlines())

    try:
        response = requests.get(f"https://api.pwnedpasswords.com/range/{hash_start}")
        response.raise_for_status()
        body = response.content.decode().splitlines()

        file_atomic = cache_file + f".{uuid.uuid4()}.part"
        os.makedirs(cache_dir, exist_ok=True)
        with open(file_atomic, "w") as f:
            for line in body:
                f.write(line + "\n")
        os.rename(file_atomic, cache_file)
        return parse(body)
    except Exception:
        logger.exception("Could not fetch leaked passwords for %s", hash_start)

        if os.path.exists(cache_file):
            with open(cache_file) as f:
                return parse(f.readlines())
        return None


@sensitive_variables()
def password_leak_count(password: str):
    if settings.PWNED_PASSWORDS_MOCK:
        return 111 if password == "test" else 0  # noqa: S105
    hash = hashlib.sha1(password.encode()).hexdigest()
    file_key = hash[0:5]
    pass_list = get_leaked_password_list(file_key)
    if pass_list is None:
        return None # could not download
    return pass_list.get(hash.lower()[5:], 0)


class NotPwnedPasswordValidator:
    @sensitive_variables()
    def validate(self, password, user=None):
        leak_count = password_leak_count(password.strip())
        if leak_count:
            raise ValidationError(
                f"This password has been found {leak_count} time{'s' if leak_count != 1 else ''} in data breaches.",
                code='password_leaked',
            )

    def get_help_text(self):
        return "Your password cannot be present in publicly available breaches"
