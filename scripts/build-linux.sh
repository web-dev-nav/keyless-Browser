#!/usr/bin/env bash
# Fetch pinned upstream Chromium and build with project privacy patches.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(cat "$ROOT/engine/chromium-version.txt")"
usage() {
  cat <<USAGE
Usage: $0 WORKSPACE [--prepare-only] [--strict-referrers] [--jobs N]
Linux x86-64, preferably Ubuntu; 100 GB free disk minimum, 16+ GB RAM recommended.
WORKSPACE is a dedicated directory outside this project, holding depot_tools and src.
--prepare-only       Fetch sources, dependencies and apply patches; do not compile.
--strict-referrers   Also disable HTTP referrers by default (may break websites).
--jobs N             Limit build parallelism (positive integer).
Requires git, python3 and Chromium's system build dependencies. No API key required.
USAGE
}
if [[ $# -eq 0 || "$1" == --help || "$1" == -h ]]; then usage; exit 0; fi
WORKSPACE="$1"; shift
PREPARE_ONLY=0
STRICT=0
JOBS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --prepare-only) PREPARE_ONLY=1; shift ;;
    --strict-referrers) STRICT=1; shift ;;
    --jobs) [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { usage >&2; exit 2; }; JOBS=(-j "$2"); shift 2 ;;
    *) usage >&2; exit 2 ;;
  esac
done
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || { echo 'Linux x86-64 required.' >&2; exit 1; }
[[ "$(id -u)" != 0 ]] || { echo 'Run as a normal user, not root.' >&2; exit 1; }
mkdir -p "$WORKSPACE"
WORKSPACE="$(cd "$WORKSPACE" && pwd)"
[[ "$WORKSPACE/" != "$ROOT/"* ]] || { echo 'Workspace must be outside the project.' >&2; exit 1; }
# Upstream recommends at least 100 GB of available space for a new checkout.
if [[ ! -d "$WORKSPACE/src/.git" ]]; then
  free_kb="$(df -Pk "$WORKSPACE" | awk 'NR==2 {print $4}')"
  [[ "$free_kb" -ge 104857600 ]] || { echo 'At least 100 GiB free disk required for a fresh checkout.' >&2; exit 1; }
fi
command -v git >/dev/null
command -v python3 >/dev/null
if [[ ! -d "$WORKSPACE/depot_tools/.git" ]]; then
  git clone https://chromium.googlesource.com/chromium/tools/depot_tools.git "$WORKSPACE/depot_tools"
fi
export PATH="$WORKSPACE/depot_tools:$PATH"
export DEPOT_TOOLS_UPDATE=0
cd "$WORKSPACE"
if [[ ! -f .gclient ]]; then
  gclient config --name src --unmanaged https://chromium.googlesource.com/chromium/src.git
fi
if [[ ! -d src/.git ]]; then
  mkdir -p src
  git -C src init
  git -C src remote add origin https://chromium.googlesource.com/chromium/src.git
  git -C src fetch --depth=1 origin "refs/tags/$VERSION"
  git -C src checkout --detach FETCH_HEAD
  git -C src tag "$VERSION" HEAD
fi
# Never reset or overwrite an existing checkout. Existing workspaces must match the pin.
[[ "$(git -C src rev-parse HEAD)" == "$(git -C src rev-parse "refs/tags/$VERSION^{commit}")" ]] || { echo "Checkout must be at tag $VERSION." >&2; exit 1; }
REVISION="$(git -C src rev-parse HEAD)"
gclient sync --nohooks --no-history --revision "src@$REVISION"
cd src
printf '%s\n' 'If hooks report missing system packages, follow docs/engine-build.md.'
gclient runhooks
PATCH_FLAGS=()
if [[ "$STRICT" == 1 ]]; then PATCH_FLAGS+=(--strict-referrers); fi
python3 "$ROOT/scripts/apply_engine_patches.py" "$WORKSPACE/src" "${PATCH_FLAGS[@]}"
if [[ "$PREPARE_ONLY" == 1 ]]; then echo "Prepared source: $WORKSPACE/src"; exit 0; fi
OUT=out/Keyless
GN_ARGS='is_debug=false is_component_build=false is_chrome_branded=false symbol_level=0'
gn gen "$OUT" --args="$GN_ARGS"
autoninja -C "$OUT" "${JOBS[@]}" chrome
printf '\nChromium executable: %s/src/%s/chrome\n' "$WORKSPACE" "$OUT"
printf 'Keep the entire output directory; the executable requires adjacent runtime assets.\n'
