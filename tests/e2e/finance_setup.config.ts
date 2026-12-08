import { defineConfig } from '@playwright/test';

if (!process.env.DAYMARK_PROVISION_FIXTURE)
  throw new Error('Provide the private provisioned-school fixture.');
export default defineConfig({
  testDir: '.',
  testMatch: 'finance_setup.spec.ts',
  workers: 1,
  retries: 0,
  timeout: 60000,
  expect: { timeout: 15000 },
  reporter: [['list']],
  outputDir: '../../test-results/finance-setup',
  use: {
    baseURL: 'http://127.0.0.1:8017',
    browserName: 'chromium',
    channel: 'chrome',
    headless: true,
    viewport: { width: 1440, height: 1100 },
    extraHTTPHeaders: { 'X-Frappe-Site-Name': 'daymark-provision.localhost' },
    trace: 'off',
    screenshot: 'only-on-failure',
    video: 'off',
  },
});
