import { withSession, openSession, type SessionOptions } from '../index.js';

const options: SessionOptions = { headless: true, viewport: { width: 800, height: 600 } };
const title: Promise<string> = withSession(options, async context => {
  const page = await context.newPage();
  return page.title();
});
const close: Promise<void> = openSession(options).then(session => session.close());
void title;
void close;
