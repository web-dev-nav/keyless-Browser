"""Local-first browser automation, built on upstream Playwright."""

from .browser import session, async_session
from .profiles import profile_directory

__version__ = "0.4.0.dev0"
__all__ = ["session", "async_session", "profile_directory", "__version__"]
