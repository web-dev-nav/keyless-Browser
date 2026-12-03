#!/usr/bin/env python3
"""Check SDK distribution contents before installation or artifact upload."""
import argparse
import hashlib
import json
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


def members(path: Path) -> list[str]:
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as archive:
            entries = archive.namelist()
    else:
        with tarfile.open(path, "r:gz") as archive:
            entries = archive.getnames()
            if any(member.issym() or member.islnk() for member in archive.getmembers()):
                raise ValueError(f"Unexpected links in SDK archive: {path.name}")
    for name in entries:
        item = PurePosixPath(name)
        if item.is_absolute() or ".." in item.parts or "\\" in name:
            raise ValueError(f"Unsafe archive entry: {name}")
        if any(part in {".git", ".env", ".venv", "node_modules", "__pycache__", "profiles"} for part in item.parts):
            raise ValueError(f"Unexpected local data in archive: {name}")
    return entries


def only(paths: list[Path], label: str) -> Path:
    if len(paths) != 1:
        raise ValueError(f"Expected exactly one {label}; found {len(paths)}")
    return paths[0]


def has_suffix(entries: list[str], suffix: str) -> bool:
    return any(name == suffix or name.endswith("/" + suffix) for name in entries)


def require(entries: list[str], required: list[str], archive: Path) -> None:
    missing = [name for name in required if not has_suffix(entries, name)]
    if missing:
        raise ValueError(f"{archive.name}: missing {', '.join(missing)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    directory = args.dist.resolve()
    wheel = only(sorted(directory.glob("*.whl")), "wheel")
    source = only(sorted(directory.glob("*.tar.gz")), "source distribution")
    node = only(sorted(directory.glob("*.tgz")), "npm package")
    require(members(wheel), ["keyless_browser/browser.py", "keyless_browser/cli.py",
        "keyless_browser/profile_manager.py", "licenses/LICENSE", "licenses/THIRD_PARTY.md"], wheel)
    require(members(source), ["pyproject.toml", "LICENSE", "THIRD_PARTY.md",
        "src/keyless_browser/browser.py", "scripts/apply_engine_patches.py",
        "engine/chromium-version.txt", "engine/patches/series", "docs/privacy.md"], source)
    require(members(node), ["package/index.js", "package/index.d.ts", "package/package.json",
        "package/LICENSE", "package/THIRD_PARTY.md"], node)
    with tarfile.open(node, "r:gz") as archive:
        metadata = archive.extractfile("package/package.json")
        if metadata is None:
            raise ValueError("Missing npm metadata")
        node_version = json.load(metadata)["version"]
    with zipfile.ZipFile(wheel) as archive:
        from email.parser import BytesParser
        metadata_names = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise ValueError("Expected one wheel METADATA file")
        python_version = BytesParser().parsebytes(archive.read(metadata_names[0]))["Version"]
    if python_version.replace(".dev0", "-dev.0") != node_version:
        raise ValueError(f"SDK versions disagree: {python_version}, {node_version}")
    manifest = {
        "commit": args.commit,
        "python_version": python_version,
        "npm_version": node_version,
        "contains_custom_chromium": False,
        "packages": [
            {"filename": path.name, "bytes": path.stat().st_size,
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in (wheel, source, node)
        ],
    }
    (directory / "build-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
