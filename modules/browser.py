"""Shared Chrome/Chromium startup for Windows, macOS and Linux."""
import os
from pathlib import Path


class BrowserConfigurationError(RuntimeError):
    """Invalid user-supplied browser settings."""


def missing_browser(error):
    message = str(error).lower()
    return ("executable doesn't exist" in message
            or ("distribution 'chrome'" in message
                and ("not found" in message or "not supported" in message)))


async def launch_browser(playwright, *, interactive=False, profile_dir=None):
    """Prefer Chrome; fall back only when its executable is unavailable."""
    selection = os.environ.get("WATSON_BROWSER", "auto").strip().lower()
    executable = os.environ.get("WATSON_BROWSER_PATH", "").strip()
    if selection not in ("auto", "chrome", "chromium"):
        raise BrowserConfigurationError("WATSON_BROWSER must be auto, chrome or chromium")
    options = {"headless": not interactive}
    if profile_dir is None:
        launch = playwright.chromium.launch
    else:
        directory = Path(profile_dir)
        directory.mkdir(parents=True, exist_ok=True)
        launch = playwright.chromium.launch_persistent_context
        options.update(user_data_dir=str(directory), locale="en-US", service_workers="block")
    if executable:
        executable_path = Path(executable).expanduser().resolve()
        if not executable_path.is_file():
            raise BrowserConfigurationError("WATSON_BROWSER_PATH must point to an existing Chrome or Chromium executable")
        return await launch(executable_path=str(executable_path), **options)
    if selection == "chromium":
        return await launch(channel="chromium", **options)
    try:
        return await launch(channel="chrome", **options)
    except Exception as error:
        if selection != "auto" or not missing_browser(error):
            raise
    return await launch(channel="chromium", **options)
