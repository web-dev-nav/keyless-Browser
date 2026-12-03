# Keyless Browser (v0.4.0-dev)

A local-first Chromium browser distribution in development, with an MIT-licensed
Python SDK built on Playwright. No service registration, API keys, license tokens, or
hosted control plane. This is a provisional project name and an independent
implementation, not a fork of CloakBrowser.

## Engine development

This experimental release adds native C++ privacy-default patches and a Linux x86-64
source build recipe. No custom binary has been compiled or validated yet. See
[Engine build guide](docs/engine-build.md). The upstream Playwright Chromium mode
continues to work as before.

## Quick start

Requires Python 3.10+ and a supported Playwright operating system. Clone this repository, then run these commands from the project directory:

```sh
git clone https://github.com/web-dev-nav/keyless-Browser.git
cd keyless-Browser
```

```sh
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```sh
source .venv/bin/activate
```

Then:

```sh
python -m pip install -e .
python -m keyless_browser install
python -m keyless_browser doctor
```

On Linux, if browser system libraries are missing, use
`python -m keyless_browser install --with-deps`. Installation needs internet
access to fetch dependencies and Chromium; local browser operation does not
need an external control service. Web navigation still needs access to the
requested site.

## Install from a development package

The automated [SDK package workflow](https://github.com/web-dev-nav/keyless-Browser/actions/workflows/packages.yml) builds and clean-install checks Python wheels, source archives and npm tarballs. See [installation and checksum verification](docs/install-packages.md). Development artifacts use standard Playwright-managed Chromium; they are not custom engine binaries.

## Python SDK

```python
from keyless_browser import session

with session() as browser:
    page = browser.new_page()
    page.goto("https://example.com")
    print(page.title())
```

The object returned by `session()` is a context manager yielding the standard
Playwright `BrowserContext`. Use its normal page and context APIs. The browser
and context are automatically closed when leaving the `with` block.

For concurrent sessions in the same thread, use `async_session`:

```python
import asyncio
from keyless_browser import async_session

async def main():
    async with async_session() as browser:
        page = await browser.new_page()
        await page.set_content("<h1>Hello</h1>")
        print(await page.locator("h1").inner_text())

asyncio.run(main())
```

Do not nest synchronous `session()` blocks in the same thread.

### Persistent profiles

```python
with session(profile="qa-demo", headless=False) as browser:
    page = browser.pages[0] if browser.pages else browser.new_page()
    page.goto("https://example.com")
    input("Press Enter to close: ")
```

Named profiles live under `~/.keyless-browser/profiles/` unless you pass a
`profile_root` directory. They retain site storage, including persistent
cookies, between sessions. Use a dedicated profile per simultaneous browser.
Treat profile files as sensitive; do not commit them or share them. On Windows,
access depends on your account and filesystem ACLs.

### CLI

```sh
python -m keyless_browser --help
python -m keyless_browser doctor
python -m keyless_browser capture https://example.com -o page.png
```

The `capture` command supports `--headed`, `--full-page`, and `--profile NAME`.
To use a separately installed compatible Chromium, use `--executable PATH`
or `session(executable_path=...)`. To select your local custom build for all sessions,
set `KEYLESS_CHROMIUM_EXECUTABLE` to its executable path. Invalid explicit paths fail
without falling back to another engine. Use current, security-supported browsers;
the upstream Playwright-managed build is recommended.

## Optional privacy modes

Both SDKs support three modes. Standard is unchanged. No-WebGL disables WebGL;
restricted also disables page JavaScript, blocks new service worker registration,
and declines saving downloads. These controls reduce access to capabilities; they
do not spoof a device or hide automation. Sites requiring scripts or graphics
may not work. Existing profile data is not erased. Prefer fresh dedicated profiles.

```python
with session(privacy_mode="restricted") as browser:
    page = browser.new_page()
    page.set_content("<h1>Static page</h1>")
```

`keyless-browser doctor --privacy-mode no-webgl` checks launch and rendering.
See [Privacy controls and limits](docs/privacy.md) for details.

## Architecture

```text
Python SDK / CLI
    -> session and profile manager
    -> Playwright
    -> upstream Chromium (local process)
```

There is no project-operated license server or concurrent-session cap. Your
machine and browser's limits still apply. Multiple distinct profiles or
separate temporary sessions can run independently. Default sessions are
headless and ephemeral; the Chromium sandbox is enabled by default. Experimental native privacy patches are supplied as source only. No fingerprint
spoofing, CAPTCHA handling, or anti-bot bypass capabilities are provided. Use the SDK on your own systems or authorized test
sites.

## Tests

```sh
python -m pip install -e '.[dev]'
python -m pytest -q
```

Tests use synthetic content and a loopback HTTP server to verify rendering, screenshots, isolation,
persistence, concurrency, profile validation, and CLI operation. CI is
configured for Windows, Linux and macOS; verify the latest run in Actions.
For a trusted, isolated CI environment that cannot enable the Chromium
sandbox, set `KEYLESS_TEST_NO_SANDBOX=1` only for these local fixtures. To test
with a compatible system Chromium, set `KEYLESS_TEST_EXECUTABLE` to its path.
Never disable the sandbox for untrusted browsing. Set `KEYLESS_TEST_OFFLINE=1`
only in environments that prohibit loopback HTTP navigation; the two HTTP
integration tests will be skipped, not counted as passing.

## JavaScript, Docker and profiles

- [JavaScript / TypeScript SDK](js/README.md)
- [Desktop profile manager, Docker, native builds and release gates](docs/milestones.md)

## Optional REA audit

[Developer-only REA analysis](docs/rea-audit.md) uses the open-source REA project to inspect Keyless Browser's own JavaScript SDK. It is not required to install or run the browser.

## Roadmap

- v0.1: local Python SDK, profiles, diagnostics, CLI, and test suite.
- v0.2 development: native privacy-default patches and pinned Linux build recipe.
- Next: compile and verify the actual engine on a suitable Linux machine.
- v0.3 development: JavaScript/TypeScript SDK, non-root Docker recipe, local
  profile manager, upstream patch preflight and SDK package artifact workflow.
- v0.4 development: optional SDK privacy modes and native search-suggestion default.
- Remaining: native Linux/Windows/macOS builds, runtime tests and reviewed binary distribution.

Before publishing, verify package/project-name availability, run CI on all
supported operating systems, review dependencies and license notices, and
choose release version pins for reproducible installations. The included
source is not yet published to PyPI.

## License

MIT for the original project. See `THIRD_PARTY.md` for upstream licensing.
