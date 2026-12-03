# Optional REA developer audit

[REA](https://github.com/morluto/rea) is an MIT-licensed reverse-engineering and analysis tool. We use its static JavaScript analysis to inspect our own public SDK, document its module boundaries, and review local browser-launch and profile-management code.

## Version and scope

- REA release: [rea-agents-7.0.0](https://github.com/morluto/rea/releases/tag/rea-agents-7.0.0)
- Package: `rea-agents@7.0.0`
- Node: use a supported release listed in REA's package metadata (the workflow selects 24.22.1).
- Only the public `js/index.js`, `js/index.d.ts`, and `js/package.json` are staged. No profiles, cookies, credentials, dependencies, or other applications are included.
- REA is optional development tooling, not a browser dependency. Its license does not grant rights to third-party software. Do not use it to remove license checks, extract proprietary browser patches, or evade third-party access controls.

## Run locally

On a supported Linux/macOS development machine with Node and npm, review REA's release and install the pinned package in an isolated development directory:

```sh
tool_root="$(mktemp -d)"
npm install --prefix "$tool_root" --ignore-scripts --no-audit --no-fund --save-exact rea-agents@7.0.0
bash scripts/rea-audit.sh "$tool_root/node_modules/.bin/rea" "$PWD/artifacts/rea-sdk-evidence.json"
```

Review the JSON evidence yourself. It is a static analysis result, not a browser compatibility test or a security certification. No native decompiler is necessary for this JavaScript audit.

## GitHub Actions

The [REA audit workflow](../.github/workflows/rea-audit.yml) runs on GitHub-hosted Linux runners when the audit configuration changes on main, or when manually dispatched. It uses read-only repository permissions and does not persist checkout credentials. The evidence is uploaded as a short-lived workflow artifact; no package or browser binary is published.

The first REA SDK audit [completed successfully](https://github.com/web-dev-nav/keyless-Browser/actions/runs/47096172302). The evidence artifact is retained for seven days. This does not certify the SDK or confirm native engine behavior.

## Native build inspection

After independently compiling and passing the native acceptance suite, select
`inspect_with_rea` in the manual Linux engine workflow to collect static ELF notes
from our own compiled executable. This is an optional read-only metadata inspection,
not proprietary code reconstruction or a substitute for runtime testing. It requires
a disposable authorized runner and the same reviewed pinned REA package.
Native-engine compilation and runtime validation remain outstanding.
