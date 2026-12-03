#!/usr/bin/env python3
"""Verify native privacy defaults in our compiled Chromium, on fresh local profiles.

Run only against an independently built, trusted browser with its sandbox enabled.
The web fixture is loopback-only and contains no personal data.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "engine/chromium-version.txt").read_text().strip()
PREF = "net.network_prediction_options"
SUGGEST_PREF = "search.suggest_enabled"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/start":
            body = b'<!doctype html><a id="link" href="/finish">Continue</a>'
        elif self.path == "/finish":
            referrer = self.headers.get("Referer")
            body = json.dumps({"referrer": referrer}).encode()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if self.path == "/start" else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def verify(executable: Path, strict: bool) -> dict:
    executable = executable.resolve(strict=True)
    if not executable.is_file():
        raise ValueError("Expected a local Chromium executable")
    version = subprocess.check_output([str(executable), "--version"], text=True, timeout=20).strip()
    if VERSION not in version.split():
        raise AssertionError(f"Expected pinned Chromium {VERSION}, got {version}")
    evidence = {
        "expected_chromium": VERSION,
        "version_output": version,
        "executable_sha256": sha256_file(executable),
        "strict_referrers": strict,
        "sandbox_requested": True,
    }
    with tempfile.TemporaryDirectory(prefix="keyless-native-qa-") as directory, \
            ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                # Use an explicit custom binary and an empty profile. No JS
                # spoofing, pref overrides, or sandbox disabling.
                context = pw.chromium.launch_persistent_context(
                    directory, executable_path=str(executable),
                    headless=True, chromium_sandbox=True,
                )
                try:
                    page = context.pages[0] if context.pages else context.new_page()
                    page.goto("chrome://settings/", timeout=30_000)
                    page.wait_for_function("typeof chrome.settingsPrivate?.getPref === 'function'", timeout=15_000)
                    for name, expected, evidence_key in (
                        (PREF, 2, "preload_preference"),
                        (SUGGEST_PREF, False, "search_suggestions"),
                    ):
                        pref = page.evaluate(
                            """name => new Promise((resolve, reject) => {
                              chrome.settingsPrivate.getPref(name, value => {
                                if (!value) reject(new Error('Native preference unavailable'));
                                else resolve(value);
                              });
                            })""",
                            name,
                        )
                        value = pref.get("value")
                        evidence[evidence_key] = value
                        if type(value) is not type(expected) or value != expected:
                            raise AssertionError(f"Expected {name}={expected!r}, got {pref!r}")
                        if pref.get("controlledBy") or pref.get("enforcement") == "ENFORCED":
                            raise AssertionError("Preference is policy controlled; not a valid default test")
                    start = f"http://127.0.0.1:{server.server_port}/start"
                    page.goto(start, timeout=30_000)
                    with page.expect_navigation(timeout=30_000):
                        page.locator("#link").click()
                    observed = json.loads(page.locator("body").inner_text())["referrer"]
                    evidence["referrer_observed"] = observed
                    expected = None if strict else start
                    if observed != expected:
                        raise AssertionError(f"Referrer mismatch: expected {expected!r}, got {observed!r}")
                finally:
                    context.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)
    evidence["result"] = "pass"
    return evidence


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--strict-referrers", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Prevent stale pass evidence after a failed rerun.
    if args.output.exists():
        parser.error("Output already exists; choose a fresh evidence file")
    evidence = verify(args.executable, args.strict_referrers)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"Native acceptance passed: {args.output}")


if __name__ == "__main__":
    main()
