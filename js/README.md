# Keyless Browser for JavaScript / TypeScript

Experimental ESM SDK for Node.js 20+. No service key, account, or remote control server.
Uses standard Playwright Chromium or a compatible local executable. The custom
Chromium engine has not been built yet; no anti-bot bypass is provided.

From this directory: `npm install`, `npm run install-browser`, `npm test`.
On Linux use `npx playwright-core install --with-deps chromium` if libraries are missing.

```js
import { withSession } from './index.js';

await withSession({ profile: 'demo' }, async context => {
  const page = await context.newPage();
  await page.setContent('<h1>Hello</h1>');
  console.log(await page.locator('h1').innerText());
});
```

TypeScript declarations are included. `openSession()` returns a context and an
idempotent async `close()` function. Always close in `finally`, or use `withSession`.
For a custom local binary, set `KEYLESS_CHROMIUM_EXECUTABLE` or `executablePath`.
Profiles use the same default root and naming rules as the Python SDK. Treat profiles
as sensitive and never use the same profile concurrently across either SDK.
The sandbox is enabled by default. `sandbox: false` is only for trusted isolated tests.
Not published to npm. Install from source or an explicitly built package archive.

### Privacy modes

`privacyMode: 'standard'` preserves default behavior. `'no-webgl'` disables WebGL.
`'restricted'` also disables page JavaScript, blocks new service worker registrations
and declines saving downloads. These are capability restrictions, not spoofing or
anonymity. Existing profile data is not cleared. Prefer dedicated fresh profiles.

```js
await withSession({ privacyMode: 'restricted' }, async context => {
  const page = await context.newPage();
  await page.setContent('<h1>Static content</h1>');
});
```

See [privacy controls](../docs/privacy.md).
