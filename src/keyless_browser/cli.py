"""Command-line interface. No account, API token, or remote service required."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error

from . import __version__, session
from .browser import PRIVACY_MODES


def add_browser_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--executable", type=Path, help="Use an explicitly selected local Chromium executable.")
    parser.add_argument("--no-sandbox", action="store_true", help="Disable Chromium sandbox (unsafe; isolated trusted tests only).")
    parser.add_argument("--headed", action="store_true", help="Show the browser window.")
    parser.add_argument("--privacy-mode", choices=PRIVACY_MODES, default="standard", help="Restrict WebGL or page scripts; may break sites.")


def browser_options(args: argparse.Namespace) -> dict:
    return {"headless": not args.headed, "sandbox": not args.no_sandbox, "executable_path": args.executable, "privacy_mode": args.privacy_mode}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="keyless-browser", description="Local Chromium automation without service credentials.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="Download the upstream Chromium build via Playwright.")
    install.add_argument("--with-deps", action="store_true", help="Also install system dependencies (Linux).")
    doctor = commands.add_parser("doctor", help="Perform a local browser launch and rendering check.")
    add_browser_options(doctor)
    capture = commands.add_parser("capture", help="Take a screenshot of a page you are authorized to access.")
    add_browser_options(capture)
    capture.add_argument("url", help="HTTP or HTTPS URL.")
    capture.add_argument("-o", "--output", type=Path, default=Path("screenshot.png"))
    capture.add_argument("--profile", help="Optional local profile name.")
    capture.add_argument("--full-page", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "install":
        cmd = [sys.executable, "-m", "playwright", "install"]
        if args.with_deps:
            cmd.append("--with-deps")
        return subprocess.call([*cmd, "chromium"])
    if args.no_sandbox:
        print("Warning: browser sandbox disabled. Use only in an isolated, trusted test environment.", file=sys.stderr)
    try:
        if args.command == "doctor":
            with session(**browser_options(args)) as context:
                page = context.new_page()
                page.set_content("<title>Keyless Browser check</title><h1>Ready</h1>")
                if page.locator("h1").inner_text() != "Ready":
                    raise RuntimeError("Browser rendering check failed.")
                print(f"Keyless Browser {__version__}: Chromium launch and rendering OK.")
                selected = args.executable or os.environ.get("KEYLESS_CHROMIUM_EXECUTABLE")
                print(f"Engine: {selected or 'Playwright-managed upstream Chromium'}")
                print("No service API key or license token required.")
            return 0
        parsed = urlsplit(args.url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            parser.error("capture requires an HTTP or HTTPS URL")
        if args.output.suffix.lower() != ".png":
            parser.error("output must end in .png")
        with session(profile=args.profile, **browser_options(args)) as context:
            page = context.new_page()
            page.goto(args.url, wait_until="load", timeout=30_000)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(args.output), full_page=args.full_page, timeout=30_000)
        print(f"Saved {args.output.resolve()}")
        return 0
    except (Error, OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
