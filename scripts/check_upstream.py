#!/usr/bin/env python3
"""Verify the patch series against real files from the exact upstream tag."""
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from apply_engine_patches import VERSION, apply

FILES = (
    "chrome/VERSION",
    "chrome/browser/preloading/preloading_prefs.cc",
    "chrome/browser/ui/prefs/prefs_tab_helper.cc",
    "chrome/browser/profiles/profile.cc",
)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="keyless-upstream-") as directory:
        src = Path(directory)
        subprocess.run(["git", "init", "-q", str(src)], check=True)
        for relative in FILES:
            url = f"https://raw.githubusercontent.com/chromium/chromium/{VERSION}/{relative}"
            target = src / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read(4 * 1024 * 1024 + 1)
            if len(data) > 4 * 1024 * 1024:
                raise RuntimeError(f"Unexpectedly large source file: {relative}")
            target.write_bytes(data)
        for strict in (False, True):
            print(f"Chromium {VERSION}; strict={strict}: {apply(src, check_only=True, strict_referrers=strict)}")


if __name__ == "__main__":
    main()
