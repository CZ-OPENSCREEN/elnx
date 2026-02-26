from django.core.exceptions import BadRequest
from collections import defaultdict
import json
import os
import re
import tempfile
import urllib.parse
import uuid
import requests

from django.conf import settings
# from django.core import exceptions
from django.core.exceptions import ValidationError

from screenx.file_utils import join_path


def tmpdir(user, id: str):
    """ Returns full path of user's temporary directory """
    uid = int(user.pk)
    id = str(uuid.UUID(id))
    return join_path(tempfile.gettempdir(), "screenx-BigRequest", f"u{uid}-{id}")


def targetpath(user, dtype: str, name: str):
    """
    Returns full path of permanent user_data directory with the specified name
    (the name will be encoded to prevent special characters getting into filenames)
    """
    name_enc = "ud:" + urllib.parse.quote_plus(name)
    return join_path(user_dir(user, dtype), name_enc)


def init_tmpdir(user, dtype: str | None, name: str | None, rewrite: bool) -> str:
    """
    Checks for name conflicts and creates a temporary directory.
    Returns the directory ID, full path can be obtained from `tmpdir` function
    """
    if name and dtype and not rewrite:
        upath = targetpath(user, dtype, name)
        if os.path.exists(upath) or os.path.exists(upath + ".json"):
            raise BadRequest(f"Name '{name}' already exists")
    dir_id = str(uuid.uuid4())
    dir = tmpdir(user, dir_id)
    os.makedirs(dir)
    return dir_id


def list_keys(dir: str, encoded: bool, prefix: str = "k:") -> dict[str, str]:
    """
    Returns a mapping of key -> full_path from the specified directory.

    If encoded=False, plain file names are used as keys. Otherwise the URL-encoding scheme is used.
    """
    keys = {}
    if os.path.isdir(dir):
        for i in os.listdir(dir):
            item_path = join_path(dir, i)
            if os.path.isdir(item_path):
                fn = i
            else:
                fn, fext = os.path.splitext(i)
                if fext.lower() != ".json":
                    continue
            if encoded:
                if not fn.startswith(prefix):
                    continue
                key = urllib.parse.unquote_plus(fn.removeprefix(prefix))
            else:
                key = fn
            keys[key] = join_path(dir, i)
    return keys


def key_path(dir: str, key: str) -> str:
    """ Encodes `key` into a file path """
    assert os.path.isabs(dir)
    return join_path(dir, f"k:{urllib.parse.quote_plus(key)}.json")


def write_json_file(path: str, data):
    """ Atomically writes JSON file """
    try:
        with open(f"{path}.tmp", "w") as w:
            json.dump(data, w)
        os.rename(f"{path}.tmp", path)
    finally:
        try:
            os.remove(f"{path}.tmp")
        except FileNotFoundError:
            pass


_list_pattern = re.compile(r"_list_(\d+)_(.+)")


def json_dir2data(datadir: str):
    """
    Converts BigRequest-created directory to the single JSON object
    """
    assert os.path.isabs(datadir)
    res = {}
    lists = defaultdict(list)
    keys = list_keys(datadir, encoded=True)
    for key, fpath in sorted(keys.items()):
        _, ext = os.path.splitext(fpath)
        if ext.lower() == ".json":
            data = None
            with open(fpath, "r") as r:
                data = json.load(r)
            m = _list_pattern.match(key)
            if m:
                fi, fn = m.groups()
                # if fn not in lists:
                #     lists[fn] = []
                lists[fn].append((int(fi), data))
            else:
                res[key] = data
    for ln, lds in lists.items():
        lds.sort(key=lambda x: x[0])
        rl = []
        for _, ld in lds:
            rl.extend(ld)
        res[ln] = rl
        # res[ln] = map(lambda x: x[1], ld)
    return res


def user_dir(user, dtype: str):
    """ Returns full path of the /media/user_data/{user.id}/{dtype} directory """
    if len(dtype) == 0 or not dtype[0].isalpha():
        raise ValueError(f"Invalid dtype: '{dtype}'")
    path = join_path(
        settings.MEDIA_ROOT, "user_data",
        str(user.pk), urllib.parse.quote_plus(dtype)
    )
    if not os.path.exists(path):
        os.makedirs(path)
    return path


def validate_orcid(orcid: str):
    """
    Validate an ORCID identifier.
    Raises ValidationError if the ORCID is invalid or cannot be verified.
    """
    if not re.match(r"^\d{4}-\d{4}-\d{4}-\d{3}(\d|X)$", orcid):
        raise ValidationError("Invalid ORCID format")

    url = getattr(settings, "ORCID_URL", None) + orcid
    headers = {"Accept": "application/json"}

    try:
        response = requests.get(url, headers=headers, timeout=5)
    except requests.RequestException as exc:
        raise ValidationError(f"Error validating ORCID: {exc}") from exc

    if response.status_code != 200:
        raise ValidationError("ORCID not found or invalid")
