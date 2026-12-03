# Development milestones and release gates

Keyless Browser is a clean-room, local-first project, not a feature-equivalent
CloakBrowser clone. The SDK operates on standard Chromium until native builds
are produced and verified. No API or license key is needed for local operation.

| Milestone | Implementation | Remaining verification |
| --- | --- | --- |
| Python SDK and CLI | Implemented | v0.4 CI passed; recheck after changes |
| JavaScript / TypeScript SDK | ESM wrapper and declarations | v0.4 CI passed on all three OSs; archive installation review |
| Desktop profile manager | Local Tkinter GUI and listing command | Interactive smoke test on target desktops |
| Docker | Non-root image and build check | v0.4 image build passed; actual sandboxed runtime on target host |
| SDK privacy controls | Optional capability restrictions in Python and JavaScript | v0.4 SDK tests passed on all three OSs |
| Native engine privacy defaults | Three independent source patches and exact-tag preflight | Full compilation and native settings/network verification |
| Linux custom Chromium | Source recipe, manual runner, native acceptance and evidence workflow | Provision runner, compile and pass runtime checks |
| REA developer audit | Pinned optional static SDK audit; first run passed | Optional static native metadata inspection after compilation |
| Windows / macOS custom Chromium | Manual build instructions below | Compile, validate, sign and package on target OS |
| SDK distribution | Automatic wheel, sdist and npm tarball workflow with checksums and clean-install checks | Verify package workflow, review dependencies, decide publication |
| Native binary distribution | Release gates below | Runtime bundle, notices, checksums, security maintenance |

## Local desktop profile manager

Install the Python SDK, then run `python -m keyless_browser.profile_manager`.
It requires Tkinter and a graphical desktop (on Ubuntu install `python3-tk`
for the appropriate Python distribution). Use `--list` to list profiles from
an existing root, or `--open NAME` to open a browser directly. Use a dedicated
profile per simultaneously running session. There is no HTTP listener or remote
profile service. Profile directories may contain sensitive login data.

## Docker

Build locally: `docker build -t keyless-browser .`.
Check the installed CLI: `docker run --rm keyless-browser --version`.
To run a browser diagnostic: `docker run --rm --init --shm-size=1g keyless-browser doctor`.
Chromium's sandbox remains enabled. The host/container security policy must
permit the sandbox's user namespaces; some Docker defaults block them. If the
diagnostic fails, configure a reviewed sandbox-compatible container policy or
use a VM. Do not run the image privileged, mount host credentials, expose a
remote browser port, or disable the sandbox for untrusted sites. A Docker build
and CLI version check alone do not prove browser runtime support.

## Native cross-platform source builds

Use a dedicated Windows/macOS Chromium development host, follow the official
[Windows](https://chromium.googlesource.com/chromium/src/+/main/docs/windows_build_instructions.md)
or [macOS](https://chromium.googlesource.com/chromium/src/+/main/docs/mac_build_instructions.md)
instructions, and obtain a checkout at the exact tag in `engine/chromium-version.txt`.
Sync the tagged dependencies and run the upstream hooks. With Python and
`depot_tools` available, run `python scripts/apply_engine_patches.py /path/to/src --check`
and then the same command without `--check`. From Chromium's `src` directory,
run `gn gen out/Keyless` and configure release GN args via `gn args out/Keyless`
(`is_debug=false`, `is_component_build=false`, `is_chrome_branded=false`, `symbol_level=0`).
Run `autoninja -C out/Keyless chrome`. Use the platform's actual executable from
the output bundle (Linux `chrome`, Windows `chrome.exe`, macOS the executable
inside `Chromium.app`). Set `KEYLESS_CHROMIUM_EXECUTABLE` and run the SDK tests.
These are source-build instructions, not verified native Windows/macOS support.
See the Linux engine guide for actual acceptance tests.

## Before distributing a native binary

1. Verify exact source pin and all patch contexts with `python scripts/check_upstream.py`.
2. Compile on a disposable, adequately provisioned runner; do not run public PR
   code on a privileged self-hosted machine.
3. Verify sandboxed launch, fresh-profile privacy defaults, expected HTTP
   referrer behavior, normal browsing and upstream regression tests.
4. Use upstream platform packaging tools to include all required runtime files,
   notices and third-party licenses. Review the contents; sign where required.
5. Generate SHA-256 checksums for all packages. Verify them on a clean machine.
6. Publish only reviewed packages and maintain a Chromium security update plan.
   Do not ship stale builds merely because they compile.

The **SDK package artifacts** GitHub Actions workflow runs for relevant pushes
on main and manual dispatch. It builds Python and Node packages, checks archive
contents, installs the artifacts outside the checkout, and creates checksums.
See [development package installation](install-packages.md). It does not publish
to package registries or create a GitHub release. No native binary is included. Native builds and public package
publication require separate acceptance.
