import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { openSession, profileDirectory, withSession } from '../index.js';

const options = {
  executablePath: process.env.KEYLESS_TEST_EXECUTABLE || undefined,
  sandbox: process.env.KEYLESS_TEST_NO_SANDBOX !== '1',
};
const url = 'https://example.test';
const cookie = { name: 'qa', value: 'saved', url, expires: Math.floor(Date.now() / 1000) + 3600 };

test('validates profile names and viewport before launch', async () => {
  for (const name of ['../escape', '', 'CON', 'x/y']) await assert.rejects(profileDirectory(name), /Invalid profile/);
  await assert.rejects(openSession({ viewport: { width: 0, height: 600 } }), /Viewport/);
  await assert.rejects(openSession({ profileRoot: '/tmp' }), /named profile/);
});

test('renders and closes the browser', async () => {
  const result = await withSession(options, async context => {
    const page = await context.newPage();
    await page.setContent('<h1>Keyless</h1>');
    return page.locator('h1').innerText();
  });
  assert.equal(result, 'Keyless');
});

test('concurrent independent sessions and idempotent close', async () => {
  const a = await openSession(options);
  try {
    const b = await openSession(options);
    try {
      await a.context.addCookies([cookie]);
      assert.equal((await a.context.cookies(url))[0].value, 'saved');
      assert.deepEqual(await b.context.cookies(url), []);
    } finally { await b.close(); await b.close(); }
  } finally { await a.close(); }
});

test('named profile persists cookies across launches', async () => {
  const root = await mkdtemp(join(tmpdir(), 'keyless-profile-'));
  try {
    const config = { ...options, profile: 'qa', profileRoot: root };
    await withSession(config, context => context.addCookies([cookie]));
    await withSession(config, async context => assert.equal((await context.cookies(url))[0].value, 'saved'));
  } finally { await rm(root, { recursive: true, force: true }); }
});

test('callback failure closes its context', async () => {
  let page;
  await assert.rejects(withSession(options, async context => {
    page = await context.newPage();
    throw new Error('test failure');
  }), /test failure/);
  assert.equal(page.isClosed(), true);
});

test('invalid privacy mode rejected before launch', async () => {
  await assert.rejects(openSession({ privacyMode: 'invalid' }), /Unknown privacy mode/);
});

test('restricted mode prevents page script execution', async () => {
  const html = "<p id='status'>blocked</p><script>document.getElementById('status').textContent='executed'</script>";
  for (const [privacyMode, expected] of [['standard', 'executed'], ['restricted', 'blocked']]) {
    await withSession({ ...options, privacyMode }, async context => {
      const page = await context.newPage();
      await page.setContent(html);
      assert.equal(await page.locator('#status').textContent(), expected);
    });
  }
});

test('no-webgl disables both WebGL context versions', async () => {
  await withSession({ ...options, privacyMode: 'no-webgl' }, async context => {
    const page = await context.newPage();
    await page.setContent('<canvas id="c"></canvas>');
    assert.equal(await page.evaluate(() => document.getElementById('c').getContext('webgl') === null), true);
    assert.equal(await page.evaluate(() => document.createElement('canvas').getContext('webgl2') === null), true);
  });
});
