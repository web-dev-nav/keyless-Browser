import type { BrowserContext } from 'playwright-core';

export type PrivacyMode = 'standard' | 'no-webgl' | 'restricted';

export interface SessionOptions {
  privacyMode?: PrivacyMode;
  profile?: string;
  profileRoot?: string;
  headless?: boolean;
  sandbox?: boolean;
  viewport?: { width: number; height: number };
  locale?: string;
  timezoneId?: string;
  executablePath?: string;
}
export interface Session {
  context: BrowserContext;
  close(): Promise<void>;
}
export function profileDirectory(name: string, root?: string): Promise<string>;
export function openSession(options?: SessionOptions): Promise<Session>;
export function withSession<T>(options: SessionOptions, callback: (context: BrowserContext) => T | Promise<T>): Promise<T>;
