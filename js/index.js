import { chromium } from 'playwright-core';
import { lstat, mkdir, realpath, stat } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

export async function profileDirectory(name, root = join(homedir(), '.keyless-browser', 'profiles')) {
  if (typeof name !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(name) || /^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i.test(name)) {
    throw new Error('Invalid profile name');
  }
  const base = resolve(root);
  await mkdir(base, { recursive: true, mode: 0o700 });
  const path = join(base, name);
  await mkdir(path, { recursive: true, mode: 0o700 });
  const info = await lstat(path);
  if (!info.isDirectory() || info.isSymbolicLink()) throw new Error('Profile must be a real directory');
  return realpath(path);
}

export async function openSession(options = {}) {
  const { profile, profileRoot, headless = true, sandbox = true,
    viewport = { width: 1280, height: 800 }, locale, timezoneId, privacyMode = 'standard',
    executablePath = process.env.KEYLESS_CHROMIUM_EXECUTABLE || undefined } = options;
  if (!['standard', 'no-webgl', 'restricted'].includes(privacyMode)) throw new Error('Unknown privacy mode');
  if (!viewport || !Number.isInteger(viewport.width) || viewport.width < 1 || !Number.isInteger(viewport.height) || viewport.height < 1) {
    throw new Error('Viewport must have positive integer dimensions');
  }
  if (profile === undefined && profileRoot !== undefined) throw new Error('profileRoot requires a named profile');
  const launch = { headless, chromiumSandbox: sandbox };
  if (executablePath !== undefined) {
    const path = resolve(executablePath);
    if (!(await stat(path)).isFile()) throw new Error('Chromium executable must be a file');
    launch.executablePath = path;
  }
  const settings = { viewport, ...(locale === undefined ? {} : { locale }), ...(timezoneId === undefined ? {} : { timezoneId }) };
  if (privacyMode !== 'standard') launch.args = ['--disable-webgl'];
  if (privacyMode === 'restricted') Object.assign(settings, { javaScriptEnabled: false, serviceWorkers: 'block', acceptDownloads: false });
  let browser;
  let context;
  try {
    if (profile === undefined) {
      browser = await chromium.launch(launch);
      context = await browser.newContext(settings);
    } else {
      const directory = await profileDirectory(profile, profileRoot);
      context = await chromium.launchPersistentContext(directory, { ...launch, ...settings });
    }
  } catch (error) {
    if (browser) await browser.close().catch(() => {});
    throw error;
  }
  let closing;
  return {
    context,
    close() {
      closing ??= (async () => {
        try { await context.close(); }
        finally { if (browser) await browser.close(); }
      })();
      return closing;
    },
  };
}

export async function withSession(options, callback) {
  const session = await openSession(options);
  try { return await callback(session.context); }
  finally { await session.close(); }
}
