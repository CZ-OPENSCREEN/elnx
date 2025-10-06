import os
from pathlib import Path
import shutil
from typing import Literal, Union
from django.conf import settings

bwrap_binary = shutil.which("bwrap")
allow_downgrade = getattr(settings, "DEBUG_ALLOW_WITHOUT_SANDBOX", False)

FsMountOption = Union[
    tuple[Literal["ro"], str],
    tuple[Literal["ro"], str, str],
    tuple[Literal["writable"], str, str],
    tuple[Literal["tmp"], str],
    tuple[Literal["blackhole"], str],
]

DEFAULT_MOUNT: list[FsMountOption] = [
    ("ro", "/"),
    ("tmp", "/tmp"),
    ("tmp", "/run"),
    ("tmp", str(Path.home() / ".cache"))
]

def bubblewrap(cmd_args: list[str], *,
               allow_network=False,
               allowed_env={"PWD", "HOME", "USER", "PATH"},
               mount: list[FsMountOption] = DEFAULT_MOUNT,
               mount_writable: list[str] = [],
               mount_tmp: list[str] = [],
               mount_blackhole: list[str] = []) -> list[str]:
    if bwrap_binary is None:
        if allow_downgrade:
            return cmd_args
        else:
            raise Exception(f"Bubblwrap binary (bwrap) not found. Please install bubblewrap or the set the DEBUG_ALLOW_WITHOUT_SANDBOX=True setting to disable sandboxing for debugging purposes")

    bw_args = [
        "--unshare-user-try", "--unshare-ipc", "--unshare-pid", "--unshare-cgroup-try",
        "--unshare-uts", "--hostname", "BWRAP",
        "--die-with-parent",
    ]

    if not allow_network:
        bw_args.extend(["--unshare-net"])
    for var_name in os.environ:
        if var_name not in allowed_env:
            bw_args.extend(["--unsetenv", var_name])

    mount.extend(("tmp", path) for path in mount_tmp)
    mount.extend(("writable", path, path) for path in mount_writable)
    mount.extend(("blackhole", path) for path in mount_blackhole)
    for mtype, *args in mount:
        if mtype == "writable":
            bw_args.extend(["--bind", args[0], args[-1]])
        elif mtype == "ro":
            bw_args.extend(["--ro-bind", args[0], args[-1]])
        elif mtype == "tmp":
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

