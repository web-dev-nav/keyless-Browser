#!/usr/bin/env python3
"""Apply the reviewed patch series to an exact Chromium version (no fuzzy edits)."""
import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATCH_DIR = ROOT / "engine" / "patches"
VERSION = (ROOT / "engine" / "chromium-version.txt").read_text().strip()


def chromium_version(src: Path) -> str:
    fields = dict(line.split("=", 1) for line in (src / "chrome/VERSION").read_text().splitlines() if "=" in line)
    return ".".join(fields[key].strip() for key in ("MAJOR", "MINOR", "BUILD", "PATCH"))


def git_apply(src: Path, paths: list[Path], *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(src), "apply", *flags, *map(str, paths)], capture_output=True, text=True)


def apply(src: Path, *, check_only: bool = False, strict_referrers: bool = False) -> str:
    src = src.resolve()
    if chromium_version(src) != VERSION:
        raise ValueError(f"Expected Chromium {VERSION}; found {chromium_version(src)}")
    series = PATCH_DIR / ("strict-series" if strict_referrers else "series")
    patches = [PATCH_DIR / item.strip() for item in series.read_text().splitlines() if item.strip()]
    # A workspace cannot switch privacy modes without a clean upstream tree.
    if not strict_referrers and git_apply(src, [PATCH_DIR / "0002-disable-referrers-by-default.patch"], "--check", "--reverse").returncode == 0:
        raise RuntimeError("Strict referrer patch is already present; use a separate checkout or select strict mode.")
    # Check the entire series before modifying the tree. Never force an apply.
    check = git_apply(src, patches, "--check")
    if check.returncode:
        reverse = git_apply(src, patches, "--check", "--reverse")
        if reverse.returncode == 0:
            return "Patch series already present."
        raise RuntimeError("Patch context mismatch; no changes applied.\n" + check.stderr.strip())
    if check_only:
        return "Patch series applies cleanly (dry run)."
    result = git_apply(src, patches)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return "Patch series applied."


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path, help="Path to Chromium's src directory")
    p.add_argument("--check", action="store_true", help="Validate without writing")
    p.add_argument("--strict-referrers", action="store_true", help="Also disable HTTP referrers by default (may break sites)")
    args = p.parse_args()
    try:
        print(apply(args.src, check_only=args.check, strict_referrers=args.strict_referrers))
    except (OSError, KeyError, ValueError, RuntimeError) as exc:
        p.exit(1, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
