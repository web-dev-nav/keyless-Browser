#!/usr/bin/env bash
# Static analysis of the three public Keyless SDK files only.
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo 'Usage: bash scripts/rea-audit.sh /path/to/rea /path/to/evidence.json' >&2
  exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
rea="$(realpath "$1")"
output="$2"
[[ -x "$rea" ]] || { echo 'REA executable unavailable' >&2; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/sdk"
for file in index.js index.d.ts package.json; do
  [[ -f "$root/js/$file" && ! -L "$root/js/$file" ]] || exit 1
  cp -- "$root/js/$file" "$work/sdk/$file"
done
"$rea" analyze-javascript-application "$work/sdk" --json > "$work/evidence.json"
node -e 'const fs = require("node:fs"); const value = JSON.parse(fs.readFileSync(process.argv[1], "utf8")); if (!value || typeof value !== "object") process.exit(1)' "$work/evidence.json"
mkdir -p -- "$(dirname "$output")"
cp -- "$work/evidence.json" "$output"
echo "REA evidence saved to $output"
