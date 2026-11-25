import itertools
import os
from pathlib import Path
import subprocess
import re
import shutil
from typing import Iterable, Literal, Sequence, Union, AbstractSet
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

bwrap_binary = shutil.which("bwrap")
allow_downgrade = getattr(settings, "DEBUG_ALLOW_WITHOUT_SANDBOX", False)

FsMountOption = Union[
    tuple[Literal["ro"], str],
    tuple[Literal["ro"], str, str],
    tuple[Literal["ro_try"], str, str],
    tuple[Literal["ro_tmp_overlay"], str, str],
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
    ("tmp-mask", "/opt/media"), # protect attachments
    ("tmp-mask", "/opt/screenx"), # protect source code (secrets in settings.py, etc.)
    ("tmp-mask", "/home"), # simulate /opt/screnx protection on dev machines
    ("tmp-mask", "/opt/tmp"),
    ("tmp", "/tmp"),
    ("tmp", "/run"),
    ("tmp", "/var"),
    ("tmp", str(Path.home() / ".cache")),
)


# This does not work in (unprivileged) Docker and Podman containers
# it's not a big deal, but it's better to limit access to other running processes if we can
# * https://github.com/containers/bubblewrap/issues/284
_can_use_pid_namespace = None
def can_use_pid_namespace() -> bool:
    """
    Detects if `bwrap --unshare-pid --proc /proc  ...` works on this machine.
    """
    global _can_use_pid_namespace  # noqa: PLW0603
    if _can_use_pid_namespace is None:
        # stdout is captured: the probe command is `echo 1` and would leak into
        # the caller's output otherwise
        proc = subprocess.run(["bwrap", "--unshare-user", "--unshare-pid", "--ro-bind", "/", "/", "--proc", "/proc", "--dev", "/dev", "echo", "1"], check=False, stdout=subprocess.DEVNULL)
        if proc.returncode != 0:
            logger.info("Disabling bwrap PID namespace, because it seems to be broken (it's fine if it's running in a nested sandbox)")
            _can_use_pid_namespace = False
        else:
            _can_use_pid_namespace = True
    return _can_use_pid_namespace


# cached result of check_sandbox()
_sandbox_ok: bool | None = None

def check_sandbox():
    global _sandbox_ok  # noqa: PLW0603
    if _sandbox_ok:
        return _sandbox_ok
    if bwrap_binary is None:
        raise Exception("bubblewrap not found")
    proc = subprocess.run(
        ["bwrap", "--unshare-user", "--unshare-ipc", "--unshare-uts", "--unshare-net", "--ro-bind", "/", "/", "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev", "echo", "1"],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
    )
    if proc.returncode == 0:
        _sandbox_ok = True
        return True

    _sandbox_ok = False
    raise Exception(
        f"""bwrap exited with status {proc.returncode}: {proc.stderr.strip()!r}.
        If running in Docker, make sure to apply the seccomp:.../podman-seccomp-profile.json security option."""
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
               allowed_env: AbstractSet[str] = frozenset({"PWD", "HOME", "USER", "PATH"}),
               mount: Sequence[FsMountOption] = DEFAULT_MOUNT,
               mount_writable: Sequence[str] = (),
               mount_ro: Sequence[str] = (),
               mount_ro_try: Sequence[str] = (),
               mount_overlay_tmp: Sequence[str] = (),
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
    check_sandbox()

    bw_args = [
        "--unshare-user", "--unshare-ipc", "--unshare-cgroup-try",
        "--unshare-uts",
        # does not work when nested in docker: "--hostname", "BWRAP",
        "--die-with-parent", # kill all subprocesses when main exits
        "--new-session", # easier than filtering TIOCSTI with seccomp
    ]
    if can_use_pid_namespace():
        bw_args.append("--unshare-pid")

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
        *(("ro", path, path) for path in mount_ro),
        *(("ro_tmp_overlay", path, path) for path in mount_overlay_tmp),
        *(("writable", path, path) for path in mount_writable),
        *(("blackhole", path) for path in mount_blackhole),
        *(("writable", path, file_replacement[path]) for path in replace_paths_writable),
        *(("ro", path, file_replacement[path]) for path in replace_paths_ro),
    ]

    if allow_network and os.path.exists("/run/systemd/resolve/stub-resolv.conf"):
        # systemd-resolved has to have resolv.conf somewhere else
        mount.append(("ro", "/run/systemd/resolve/stub-resolv.conf"))

    for mtype, *args in mount:
        if mtype == "writable":
            bw_args.extend(["--bind", args[0], args[-1]])
        elif mtype == "ro":
            bw_args.extend(["--ro-bind", args[0], args[-1]])
        elif mtype == "ro_try":
            bw_args.extend(["--ro-bind-try", args[0], args[-1]])
        elif mtype == "ro_tmp_overlay":
            bw_args.extend(["--overlay-src", args[0], "--tmp-overlay", args[-1]])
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
        "--proc", "/proc",
    ])

    binary, *args = cmd_args
    binary_path = shutil.which(binary)
    if binary_path is None:
        raise Exception(f"Binary {binary} not found")

    logger.debug("Running '%s' bubblewrap: %s", binary_path, bw_args)

    return [bwrap_binary, *bw_args, binary_path, *args]
