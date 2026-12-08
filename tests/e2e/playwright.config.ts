import { defineConfig } from '@playwright/test';

const baseURL = process.env.DAYMARK_E2E_URL || 'http://127.0.0.1:8017';
if (!['127.0.0.1', 'localhost'].includes(new URL(baseURL).hostname))
  throw new Error('E2E tests only run against the local synthetic test site.');
if (!process.env.DAYMARK_E2E_FIXTURE) throw new Error('Seed the private E2E fixture first.');

export default defineConfig({
  testDir: '.',
  testMatch: 'school.spec.ts',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 45000,
  expect: { timeout: 15000 },
  reporter: [['list']],
  outputDir: '../../test-results',
  use: {
    baseURL,
    browserName: 'chromium',
    channel: process.env.DAYMARK_E2E_CHANNEL || 'chrome',
    headless: true,
    viewport: { width: 1440, height: 1000 },
    extraHTTPHeaders: { 'X-Frappe-Site-Name': 'daymark-test.localhost' },
    trace: 'off',
    screenshot: 'only-on-failure',
    video: 'off',
  },
});
