"""Prints a report page to PDF with the browser that is already on this computer."""

import shutil
import subprocess
import tempfile
from pathlib import Path

BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
)  # fmt: skip


def browser() -> str | None:
    return next((found for name in BROWSERS if (found := shutil.which(name))), None)


def save(url: str, target: Path) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:  # never the user's own profile
        subprocess.run(
            [browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", f"--user-data-dir={profile}",
             "--no-pdf-header-footer", "--virtual-time-budget=15000", f"--print-to-pdf={target}", url],
            capture_output=True, timeout=60, check=True,
        )  # fmt: skip
    if not target.is_file():
        raise OSError("the browser wrote no file")
