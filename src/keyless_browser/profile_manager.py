"""A local-only desktop launcher for dedicated browser profiles."""

import argparse
import subprocess
import sys
from pathlib import Path

from .browser import session
from .profiles import profile_directory


def profile_root(root: str | Path | None = None) -> Path:
    return Path(root).expanduser() if root is not None else Path.home() / ".keyless-browser" / "profiles"


def list_profiles(root: str | Path | None = None) -> list[str]:
    base = profile_root(root)
    if not base.exists():
        return []
    # Reuse the profile validator without modifying existing directories.
    names = []
    for path in base.iterdir():
        if path.is_symlink() or not path.is_dir():
            continue
        try:
            profile_directory(path.name, root=base)
        except (ValueError, OSError):
            continue
        names.append(path.name)
    return sorted(names, key=str.casefold)


def launch_profile(name: str, root: Path, executable: str | None = None) -> None:
    with session(profile=name, profile_root=root, headless=False, executable_path=executable) as context:
        if not context.pages:
            context.new_page()
        context.wait_for_event("close", timeout=0)


def gui(root: Path, executable: str | None = None) -> None:
    import tkinter as tk
    from tkinter import ttk, messagebox

    window = tk.Tk()
    window.title("Keyless Browser - Profiles")
    window.geometry("540x360")
    frame = ttk.Frame(window, padding=16)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Local browser profiles", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Each profile stores its own cookies and site data.").pack(anchor="w", pady=(4, 12))
    listing = tk.Listbox(frame, height=8, exportselection=False)
    listing.pack(fill="both", expand=True)
    active: dict[str, subprocess.Popen] = {}
    name = tk.StringVar()
    status = tk.StringVar(value="Select a profile or enter a new name.")

    def refresh() -> None:
        selected = listing.get(tk.ACTIVE) if listing.size() else None
        listing.delete(0, tk.END)
        for profile in list_profiles(root):
            listing.insert(tk.END, profile)
        if selected in listing.get(0, tk.END):
            listing.selection_set(listing.get(0, tk.END).index(selected))

    def select(_event=None) -> None:
        if listing.curselection():
            name.set(listing.get(listing.curselection()[0]))

    def launch() -> None:
        value = name.get().strip()
        try:
            profile_directory(value, root=root)
            key = value.casefold()
            previous = active.get(key)
            if previous is not None and previous.poll() is None:
                status.set("This profile is already open from this launcher.")
                return
            command = [sys.executable, "-m", "keyless_browser.profile_manager", "--root", str(root), "--open", value]
            if executable:
                command.extend(["--executable", executable])
            active[key] = subprocess.Popen(command)
            status.set(f"Opening {value}. Keep this launcher open to monitor its status.")
            refresh()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot open profile", str(exc))

    def poll() -> None:
        for key, process in list(active.items()):
            if process.poll() is not None:
                status.set(f"{key} closed." if process.returncode == 0 else f"{key} failed. Check the terminal for details.")
                del active[key]
        window.after(750, poll)

    listing.bind("<<ListboxSelect>>", select)
    listing.bind("<Double-Button-1>", lambda _event: launch())
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=12)
    ttk.Entry(row, textvariable=name).pack(side="left", fill="x", expand=True)
    ttk.Button(row, text="Open / create", command=launch).pack(side="left", padx=(8, 0))
    ttk.Button(row, text="Refresh", command=refresh).pack(side="left", padx=(8, 0))
    ttk.Label(frame, textvariable=status, wraplength=480).pack(anchor="w")
    refresh()
    poll()
    window.mainloop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--executable", help="Compatible local Chromium executable")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list", action="store_true")
    group.add_argument("--open", metavar="NAME")
    args = parser.parse_args(argv)
    root = profile_root(args.root).resolve()
    try:
        if args.list:
            print("\n".join(list_profiles(root)))
        elif args.open:
            launch_profile(args.open, root, args.executable)
        else:
            gui(root, args.executable)
        return 0
    except (ImportError, RuntimeError, OSError, ValueError) as exc:
        print(f"Profile manager: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
