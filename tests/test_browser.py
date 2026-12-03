"""Browser tests use synthetic content and a loopback server only."""

import asyncio
import os
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from keyless_browser import session, async_session, profile_directory
from keyless_browser.cli import main


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = b"<title>Local QA</title><h1>Keyless Browser</h1>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def local_url():
    if os.getenv("KEYLESS_TEST_OFFLINE") == "1":
        pytest.skip("HTTP navigation unavailable in this environment")
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


@pytest.fixture
def options():
    return {
        "executable_path": os.getenv("KEYLESS_TEST_EXECUTABLE") or None,
        "sandbox": os.getenv("KEYLESS_TEST_NO_SANDBOX") != "1",
    }


TEST_URL = "https://example.test"


def cookie(value):
    return {"name": "qa", "value": value, "url": TEST_URL, "expires": time.time() + 3600}


def test_rendering_and_screenshot(options, tmp_path):
    path = tmp_path / "test.png"
    with session(**options) as context:
        page = context.new_page()
        page.set_content("<title>Local QA</title><h1>Keyless Browser</h1>")
        assert page.title() == "Local QA"
        assert page.locator("h1").inner_text() == "Keyless Browser"
        page.screenshot(path=str(path))
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_ephemeral_isolation(options):
    with session(**options) as context:
        context.add_cookies([cookie("temporary")])
        assert context.cookies(TEST_URL)[0]["value"] == "temporary"
    with session(**options) as context:
        assert context.cookies(TEST_URL) == []


def test_persistent_profile(options, tmp_path):
    with session(profile="qa", profile_root=tmp_path, **options) as context:
        context.add_cookies([cookie("saved")])
    with session(profile="qa", profile_root=tmp_path, **options) as context:
        assert context.cookies(TEST_URL)[0]["value"] == "saved"
    with session(profile="another", profile_root=tmp_path, **options) as context:
        assert context.cookies(TEST_URL) == []


def test_parallel_independent_contexts(options):
    async def check():
        async with async_session(**options) as a, async_session(**options) as b:
            await a.add_cookies([cookie("only_a")])
            assert (await a.cookies(TEST_URL))[0]["value"] == "only_a"
            assert await b.cookies(TEST_URL) == []
            page = await b.new_page()
            await page.set_content("<h1>Async OK</h1>")
            assert await page.locator("h1").inner_text() == "Async OK"
    asyncio.run(check())


def test_async_persistent_profile(options, tmp_path):
    async def check():
        async with async_session(profile="asyncqa", profile_root=tmp_path, **options) as context:
            await context.add_cookies([cookie("saved")])
        async with async_session(profile="asyncqa", profile_root=tmp_path, **options) as context:
            assert (await context.cookies(TEST_URL))[0]["value"] == "saved"
    asyncio.run(check())


def test_http_navigation(options, local_url):
    with session(**options) as context:
        page = context.new_page()
        page.goto(local_url)
        assert page.title() == "Local QA"


@pytest.mark.parametrize("name", ["../escape", "a/b", "..", "", "CON", "a\\b"])
def test_invalid_profile_names(name, tmp_path):
    with pytest.raises(ValueError):
        profile_directory(name, root=tmp_path)


def test_invalid_viewport():
    with pytest.raises(ValueError):
        with session(viewport=(0, 800)):
            pass


def test_cli_doctor(options, capsys):
    args = ["doctor"]
    if options["executable_path"]:
        args += ["--executable", options["executable_path"]]
    if not options["sandbox"]:
        args += ["--no-sandbox"]
    assert main(args) == 0
    assert "rendering OK" in capsys.readouterr().out


def test_cli_capture(options, local_url, tmp_path):
    path = tmp_path / "capture.png"
    args = ["capture", local_url, "-o", str(path)]
    if options["executable_path"]:
        args += ["--executable", options["executable_path"]]
    if not options["sandbox"]:
        args += ["--no-sandbox"]
    assert main(args) == 0
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

@pytest.mark.parametrize("mode,expected", [("standard", "executed"), ("restricted", "blocked")])
def test_privacy_mode_page_scripts(options, mode, expected):
    with session(privacy_mode=mode, **options) as context:
        page = context.new_page()
        page.set_content("<p id='status'>blocked</p><script>document.getElementById('status').textContent='executed'</script>")
        assert page.locator("#status").text_content() == expected


def test_privacy_mode_blocks_webgl(options):
    with session(privacy_mode="no-webgl", **options) as context:
        page = context.new_page()
        page.set_content("<canvas id='c'></canvas>")
        assert page.evaluate("document.getElementById('c').getContext('webgl') === null")
        assert page.evaluate("document.createElement('canvas').getContext('webgl2') === null")


def test_async_restricted_mode(options):
    async def check():
        async with async_session(privacy_mode="restricted", **options) as context:
            page = await context.new_page()
            await page.set_content("<p id='status'>blocked</p><script>document.getElementById('status').textContent='executed'</script>")
            assert await page.locator("#status").text_content() == "blocked"
    asyncio.run(check())
