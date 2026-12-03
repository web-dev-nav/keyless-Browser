"""Managed Chromium browser contexts with optional local persistence."""

from contextlib import AsyncExitStack, ExitStack, asynccontextmanager, contextmanager
import os
from pathlib import Path
from typing import AsyncIterator, Iterator, Literal

from playwright.async_api import BrowserContext as AsyncBrowserContext, async_playwright
from playwright.sync_api import BrowserContext, sync_playwright

from .profiles import profile_directory


PrivacyMode = Literal['standard', 'no-webgl', 'restricted']
PRIVACY_MODES = ('standard', 'no-webgl', 'restricted')


def _options(profile, profile_root, headless, executable_path, sandbox, viewport, locale, timezone_id, privacy_mode='standard'):
    if privacy_mode not in PRIVACY_MODES:
        raise ValueError('Unknown privacy mode. Use standard, no-webgl, or restricted.')
    if len(viewport) != 2 or any(type(v) is not int or v < 1 for v in viewport):
        raise ValueError("Viewport must contain two positive integers.")
    if profile is None and profile_root is not None:
        raise ValueError("profile_root requires a named profile.")
    directory = profile_directory(profile, root=profile_root) if profile is not None else None
    launch_options = {"headless": headless, "chromium_sandbox": sandbox}
    if executable_path is None:
        executable_path = os.environ.get("KEYLESS_CHROMIUM_EXECUTABLE") or None
    if executable_path is not None:
        path = Path(executable_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Chromium executable not found: {path}")
        launch_options["executable_path"] = str(path)
    context_options = {"viewport": {"width": viewport[0], "height": viewport[1]}}
    if locale is not None:
        context_options["locale"] = locale
    if timezone_id is not None:
        context_options["timezone_id"] = timezone_id
    # Reduce access to capabilities rather than fabricating device identities.
    if privacy_mode in ("no-webgl", "restricted"):
        launch_options["args"] = ["--disable-webgl"]
    if privacy_mode == "restricted":
        context_options.update(java_script_enabled=False, service_workers="block", accept_downloads=False)
    return directory, launch_options, context_options


@contextmanager
def session(
    *,
    profile: str | None = None,
    profile_root: str | Path | None = None,
    headless: bool = True,
    executable_path: str | Path | None = None,
    sandbox: bool = True,
    viewport: tuple[int, int] = (1280, 800),
    locale: str | None = None,
    timezone_id: str | None = None,
    privacy_mode: PrivacyMode = 'standard',
) -> Iterator[BrowserContext]:
    """Yield a synchronous Playwright context and close resources on exit.

    Named profiles persist site data. Never run two sessions with the same
    named profile. Use async_session for overlapping sessions in one thread.
    The sandbox is enabled by default. Locale/timezone are for localization QA.
    Privacy modes restrict capabilities; they do not conceal automation.
    """
    directory, launch, context_opts = _options(profile, profile_root, headless, executable_path, sandbox, viewport, locale, timezone_id, privacy_mode)
    with ExitStack() as stack:
        playwright = stack.enter_context(sync_playwright())
        if directory is None:
            browser = playwright.chromium.launch(**launch)
            stack.callback(browser.close)
            context = browser.new_context(**context_opts)
        else:
            context = playwright.chromium.launch_persistent_context(str(directory), **launch, **context_opts)
        stack.callback(context.close)
        yield context


@asynccontextmanager
async def async_session(
    *,
    profile: str | None = None,
    profile_root: str | Path | None = None,
    headless: bool = True,
    executable_path: str | Path | None = None,
    sandbox: bool = True,
    viewport: tuple[int, int] = (1280, 800),
    locale: str | None = None,
    timezone_id: str | None = None,
    privacy_mode: PrivacyMode = 'standard',
) -> AsyncIterator[AsyncBrowserContext]:
    """Asynchronous equivalent of session(), suitable for concurrent tasks."""
    directory, launch, context_opts = _options(profile, profile_root, headless, executable_path, sandbox, viewport, locale, timezone_id, privacy_mode)
    async with AsyncExitStack() as stack:
        playwright = await stack.enter_async_context(async_playwright())
        if directory is None:
            browser = await playwright.chromium.launch(**launch)
            stack.push_async_callback(browser.close)
            context = await browser.new_context(**context_opts)
        else:
            context = await playwright.chromium.launch_persistent_context(str(directory), **launch, **context_opts)
        stack.push_async_callback(context.close)
        yield context
