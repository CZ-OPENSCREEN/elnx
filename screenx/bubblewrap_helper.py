from itertools import count
import itertools
import os
from pathlib import Path
import re
import shutil
from typing import Iterable, Literal, ReadOnly, Sequence, Union
from celery import chain
from django.conf import settings

bwrap_binary = shutil.which("bwrap")
allow_downgrade = getattr(settings, "DEBUG_ALLOW_WITHOUT_SANDBOX", False)

FsMountOption = Union[
    tuple[Literal["ro"], str],
    tuple[Literal["ro"], str, str],
    tuple[Literal["writable"], str, str],
    tuple[Literal["tmp"], str],
    tuple[Literal["tmp-mask"], str], # only created if it exists on the system
    tuple[Literal["blackhole"], str],
]

DEFAULT_MOUNT: Sequence[FsMountOption] = (
    ("ro", "/bin"),
    ("ro", "/lib"),
    ("ro", "/lib64"),
    ("ro", "/usr"),
    ("ro", "/etc"),
    ("ro", "/opt"),
    ("ro", "/sys"),
    ("tmp-mask", "/opt/media"), # protect attachements
    ("tmp-mask", "/opt/screenx"), # protect source code (secrets in settings.py, etc.)
    ("tmp-mask", "/home"), # simulate /opt/screnx protection on dev machines
    ("tmp-mask", "/opt/tmp"),
    ("tmp", "/tmp"),
    ("tmp", "/run"),
    ("tmp", "/var"),
    ("tmp", str(Path.home() / ".cache")),
)

def replace_arg_files(files: Iterable[str], args: Iterable[str]) -> tuple[dict[str, str], list[str]]:
    """
    Replaces specified files with /tmp/something_{ix}
    Returns:
        * mapping of original file names to new file names
        * modified set of arguments
    """
    file_replacement = {
        f: f"/tmp/bwrap_replaced_{i}/{os.path.basename(f)}"
        for i, f in enumerate(files)
    }

    touched_files = set()

    new_args = list(args)
    if len(file_replacement) > 0:
        file_regex = "|".join(re.escape(f) for f in file_replacement.keys())
        arg_regex = f"^(?P<prefix>(--[-\\w]+=)?)(?P<file>{file_regex})$"
        for i, arg in enumerate(new_args):
            if (match := re.match(arg_regex, arg)):
                file = match.group('file')
                touched_files.add(file)
                new_args[i] = match.group("prefix") + file_replacement[file]

    return file_replacement, new_args

def bubblewrap(cmd_args: list[str], *,
               allow_network=False,
               allowed_env={"PWD", "HOME", "USER", "PATH"},
               mount: Sequence[FsMountOption] = DEFAULT_MOUNT,
               mount_writable: Sequence[str] = (),
               mount_ro: Sequence[str] = (),
               mount_tmp: Sequence[str] = (),
               mount_blackhole: Sequence[str] = (),
               replace_paths_ro: Sequence[str] = (),
               replace_paths_writable: Sequence[str] = (),
    ) -> list[str]:

    if bwrap_binary is None:
        if allow_downgrade:
            return cmd_args
        else:
            raise Exception(f"Bubblewrap binary (bwrap) not found. Please install bubblewrap or the set the DEBUG_ALLOW_WITHOUT_SANDBOX=True setting to disable sandboxing for debugging purposes")

    bw_args = [
        "--unshare-user-try", "--unshare-ipc", "--unshare-pid", "--unshare-cgroup-try",
        "--unshare-uts", "--hostname", "BWRAP",
        "--die-with-parent", # kill all subprocesses when main exits
        "--new-session", # easier than filtering TIOCSTI with seccomp
    ]

    if not allow_network:
        bw_args.extend(["--unshare-net"])
    for var_name in os.environ:
        if var_name not in allowed_env:
            bw_args.extend(["--unsetenv", var_name])

    file_replacement, cmd_args = replace_arg_files(
        itertools.chain(replace_paths_ro, replace_paths_writable),
        cmd_args
    )

    mount = [
        *mount,
        *(("tmp", path) for path in mount_tmp),
        *(("writable", path, path) for path in mount_writable),
        *(("ro", path, path) for path in mount_ro),
        *(("blackhole", path) for path in mount_blackhole),
        *(("writable", path, file_replacement[path]) for path in replace_paths_writable),
        *(("ro", path, file_replacement[path]) for path in replace_paths_ro),
    ]

    for mtype, *args in mount:
        if mtype == "writable":
            bw_args.extend(["--bind", args[0], args[-1]])
        elif mtype == "ro":
            bw_args.extend(["--ro-bind", args[0], args[-1]])
        elif mtype == "tmp":
            bw_args.extend(["--tmpfs", args[0]])
        elif mtype == "tmp-mask":
            if os.path.exists(args[0]):
                bw_args.extend(["--tmpfs", args[0]])
        elif mtype == "blackhole":
            bw_args.extend(["--perms", "000", "--tmpfs", args[0]])
        else:
            raise Exception(f"Unknown mount type {mtype} {args}")

    bw_args.extend([
        "--dev", "/dev",
        "--proc", "/proc"
    ])

    binary, *args = cmd_args
    binary_path = shutil.which(binary)
    if binary_path is None:
        raise Exception(f"Binary {binary} not found")

    return [bwrap_binary, *bw_args, binary_path, *args]

