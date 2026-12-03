# Native Chromium engine: experimental developer build

The engine work is independent of CloakBrowser and does not use its binary or patches.
It reduces unnecessary disclosure using native Chromium preferences. It does not hide
automation, emulate another device, circumvent CAPTCHAs, or promise anonymity.

## Build status

This source distribution contains original patch deltas and a Linux build recipe, not a
compiled browser. The patches are based on upstream Chromium main source and have
passed synthetic patch fixtures and exact-tag upstream preflight in CI for the previous series.
The expanded series must pass the same checks.
Full compilation and native runtime behavior must still be verified. The build
fails without applying changes if patch contexts do not match. Do not publish binaries
or claim engine support until a real build and runtime verification succeed.

Initial source pin: **158.0.8127.107**, the desktop Linux stable update announced
December 1, 2026. Review upstream security updates before building or distributing.
The pin fixes Chromium source, not the depot_tools version, compiler environment, or
all build inputs; this is a repeatable recipe, not a bit-for-bit reproducibility claim.

## Linux x86-64 prerequisites

- An Ubuntu development machine, normal user account, git and Python 3.
- At least 100 GB available disk (prefer considerably more), 16 GB+ RAM and swap.
- Upstream Chromium build system dependencies and network access to upstream sources.
- Follow the upstream Linux instructions for your distribution:
  https://chromium.googlesource.com/chromium/src/+/main/docs/linux/build_instructions.md

If dependencies are not already installed, follow the upstream instructions to fetch
Chromium and run its `build/install-build-deps.sh` on the development machine. Review
that script before permitting it to install system packages. The project build script
never invokes sudo. If a preexisting checkout is used, it must be at the pinned tag,
with a valid `.gclient` config and depot_tools in the specified workspace. Use a dedicated
workspace; do not run against unrelated work in progress.

## Build

From the project directory:

```bash
./scripts/build-linux.sh "$HOME/keyless-engine" --jobs 4
```

Use `--prepare-only` to fetch and patch without compiling. Use a separate workspace
and `--strict-referrers` for the optional strict mode. The patch tool can also check
an existing source checkout without modifying it:

```bash
python3 scripts/apply_engine_patches.py "$HOME/keyless-engine/src" --check
```

`0001` changes the native default for page preloading to Disabled. This may slow
some navigation. It does not prohibit all background network traffic, and users or
policies may override the default. `0002` (optional strict mode) defaults HTTP referrer
sending to false; sites that depend on referrers may fail, so this is not the standard
build. Existing profiles may retain their stored settings. Patch `0003` defaults
address-bar search suggestions to off in both build modes, reducing disclosure of
partial input to search providers. Search still works; users or policies may override
this preference. None of the patches disable Chromium's sandbox or other security protections.
Use a fresh checkout when upgrading from an earlier partially applied patch series.

## Use and verify

Install the Python SDK in a venv (`python -m pip install -e '.[dev]'`), then:

```bash
export KEYLESS_CHROMIUM_EXECUTABLE="$HOME/keyless-engine/src/out/Keyless/chrome"
keyless-browser doctor
KEYLESS_TEST_EXECUTABLE="$KEYLESS_CHROMIUM_EXECUTABLE" python -m pytest -q
python scripts/verify_native.py "$KEYLESS_CHROMIUM_EXECUTABLE" --output native-evidence.json
```

Add `--strict-referrers` to the acceptance command for a strict-mode build. The test
requires the native settings API to report a fresh profile's preload preference as
Disabled and search suggestions as false, and verifies the same-origin Referer header on a loopback-only site. It fails
if the expected defaults are not observed. The evidence includes the executable hash
and version; this is a planned acceptance test, not a completed native runtime test.

Keep the whole `out/Keyless` directory, not just `chrome`. Browser launch is tested
by `doctor`; it does not prove the native patches are active. For acceptance, open
an entirely new browser profile without Playwright, inspect Settings > Performance >
Preload pages (off by default), and confirm the preference may still be changed.
For strict mode, run a local HTTP test server with two test pages; click a same-origin
link and inspect the receiving server's `Referer` request header. Test with a fresh
profile and compare to stock Chromium. Test normal site compatibility and retain
sandboxing. Browser and upstream tests must pass before release.

A manually dispatched workflow is included for an administrator-provisioned,
dedicated disposable self-hosted runner labeled `chromium-build`. It is not a
configured hosted build service and has not been run. Do not give untrusted PRs
access to that runner. The workflow collects validation evidence, Chromium and depot_tools revisions,
GN arguments, and (if selected) REA ELF notes for the project-built executable.
No release binaries are produced or uploaded automatically.

## Upstream references

- https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop.html
- https://github.com/chromium/chromium/blob/main/chrome/browser/preloading/preloading_prefs.cc
- https://github.com/chromium/chromium/blob/main/chrome/browser/ui/prefs/prefs_tab_helper.cc

The original patch deltas are MIT licensed; patched upstream files retain Chromium's
BSD-style license and applicable component notices. No upstream sources are bundled.
