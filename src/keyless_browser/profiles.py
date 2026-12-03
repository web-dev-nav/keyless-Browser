"""Named, application-owned browser profiles."""

import re
from pathlib import Path


def profile_directory(name: str, *, root: str | Path | None = None) -> Path:
    """Return a dedicated profile directory, creating it if needed.

    The root must be a directory controlled by the caller. Names cannot
    contain separators, and existing symlinked profiles are rejected.
    """
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise ValueError("Profile names must contain 1-64 letters, numbers, underscores or hyphens.")
    # Avoid Windows device names, including when running on another platform.
    if name.upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        raise ValueError("Reserved profile name.")
    base = Path(root).expanduser() if root is not None else Path.home() / ".keyless-browser" / "profiles"
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = base / name
    if target.is_symlink():
        raise ValueError("Symlinked profiles are not supported.")
    target.mkdir(mode=0o700, exist_ok=True)
    return target.resolve()
