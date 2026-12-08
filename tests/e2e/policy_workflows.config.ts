import { defineConfig } from '@playwright/test';
if (!process.env.DAYMARK_E2E_FIXTURE) throw new Error('Seed a private disposable fixture first.');
export default defineConfig({
  testDir: '.',
  testMatch: 'policy_workflows.spec.ts',
  workers: 1,
  retries: 0,
  timeout: 60000,
  expect: { timeout: 15000 },
  reporter: [['list']],
  outputDir: '../../test-results/policies',
  use: {
    baseURL: 'http://127.0.0.1:8017',
    browserName: 'chromium',
    channel: 'chrome',
    headless: true,
    viewport: { width: 1440, height: 1100 },
    extraHTTPHeaders: { 'X-Frappe-Site-Name': 'daymark-test.localhost' },
    trace: 'off',
    screenshot: 'off',
    video: 'off',
  },
});
