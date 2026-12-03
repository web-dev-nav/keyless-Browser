# Installing development SDK packages

Keyless Browser is a keyless local automation SDK. Development archives contain
the Python and JavaScript wrappers, not a custom Chromium binary.

Download the artifact named `keyless-sdk-packages-<commit>` from a successful
[SDK package workflow run](https://github.com/web-dev-nav/keyless-Browser/actions/workflows/packages.yml).
GitHub may require sign-in to download an Actions artifact. Check that the same
commit passed Python, JavaScript, Docker and upstream patch CI before use.
Extract the artifact ZIP and compare the package hashes with SHA256SUMS.

On Linux/macOS with GNU coreutils, run `sha256sum -c SHA256SUMS`.
On Windows, use `Get-FileHash -Algorithm SHA256 <filename>` and compare to the
listed value. Checksums help detect corruption but are not code signatures.

## Python

In a clean virtual environment, install the downloaded wheel (replace the
filename with the one in your artifact):

```sh
python -m pip install ./keyless_browser-0.4.0.dev0-py3-none-any.whl
python -m keyless_browser install
python -m keyless_browser doctor
```

The source distribution is also installable with pip. Linux systems may need
browser libraries; use the documented Playwright dependencies installation.

## JavaScript / TypeScript

In your Node project:

```sh
npm install ./keyless-browser-0.4.0-dev.0.tgz
npx playwright-core install chromium
```

```js
import { withSession } from 'keyless-browser';

await withSession({}, async context => {
  const page = await context.newPage();
  await page.setContent('<h1>Ready</h1>');
  console.log(await page.locator('h1').innerText());
});
```

The workflow inspects archive contents, checks licenses and version agreement,
records the exact source commit and SHA-256 hashes, installs the wheel, builds
and installs the source archive, and installs/imports the npm package in clean
directories. These installation checks are separate from browser runtime CI.
Development artifacts expire after 30 days. No package is published to npm or
PyPI, and no custom engine or anti-bot bypass is provided.
