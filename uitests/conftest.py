# """
# Playwright pytest configuration and fixtures
# """
import shutil
import tempfile
import os
import pytest
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', '1')

# See https://playwright.dev/docs/test-configuration.
# + guesswork and experimentation to get how the hell it works in Python

@pytest.fixture(scope="session")
def base_url(live_server):
    return live_server.url

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    use_system_chromium = not (os.environ.get("CI") or os.environ.get("UITEST_PLAYWRIGHT_BROWSERS"))

    args = dict(browser_type_launch_args)

    if use_system_chromium:
        args["executable_path"] = shutil.which("chromium")
        # Chromium computes its crashpad database path from the XDG dirs; if they
        # are not writable (containers, sandboxes), it launches the crashpad
        # handler without --database, which aborts and takes the browser down
        # with SIGTRAP. Point them at a writable temp dir.
        xdg_dir = os.path.join(tempfile.gettempdir(), "playwright-chromium-xdg")
        os.makedirs(xdg_dir, exist_ok=True, mode=0o700)
        args["env"] = {**os.environ,
                       "XDG_CONFIG_HOME": xdg_dir, "XDG_CACHE_HOME": xdg_dir}

    args["headless"] = True
    return args


@pytest.fixture(scope="session", autouse=True)
def _vite_assets_built():
    # for some reason this fixes local UI tests, no idea what's the problem
    from django.conf import settings
    settings.DJANGO_VITE = {
        "default": {
            "dev_mode": False,
            "manifest_path": f"{settings.BASE_DIR}/assets/manifest.json",
        }
    }
    # the loader is a singleton built from the settings on first use --
    # reset it so the config above takes effect
    from django_vite.core.asset_loader import DjangoViteAssetLoader
    DjangoViteAssetLoader._instance = None

    # build frontend: stale builds are super annoying when re-running tests locally
    if os.environ.get("UITEST_SKIP_FRONTEND_BUILD"):
        return

    from screenx.bubblewrap_helper import bubblewrap
    from pathlib import Path
    import subprocess

    repo = Path(settings.BASE_DIR)
    frontend = repo / "screenx" / "frontend"
    node_modules = frontend / "node_modules"
    if not node_modules.exists():
        node_modules.mkdir()
        subprocess.run(bubblewrap(["npm", "ci"],
                                  allow_network=True,
                                  mount_overlay_tmp=[str(repo)],
                                  mount_ro_try=[str(Path.home() / ".nvm")],
                                  mount_writable=[str(node_modules)]),
                       cwd=str(frontend),
                       check=True)
    subprocess.run(bubblewrap(["npm", "run", "build"],
                              mount_overlay_tmp=[str(repo)],
                              mount_writable=[str(repo / "assets")]),
                   cwd=str(frontend),
                   check=True)
