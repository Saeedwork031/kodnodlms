import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';

const fixture = JSON.parse(readFileSync(process.env.DAYMARK_E2E_FIXTURE!, 'utf8'));
if (fixture.site !== 'daymark-test.localhost') throw new Error('Wrong fixture site.');

test.beforeEach(async ({ page }) => {
  page.on('pageerror', (error) => console.error('Browser runtime:', error.message));
  page.on('response', (response) => {
    if (response.status() >= 500)
      console.error('HTTP failure:', response.status(), new URL(response.url()).pathname);
  });
});

async function login(page: Page, role: 'teacher' | 'owner' | 'outsider' | 'reviewer' | 'operator') {
  await page.goto('/daymark/');
  await expect(page.getByLabel('Email or username')).toBeVisible();
  await page.getByLabel('Email or username').fill(fixture.accounts[role].user);
  await page.getByLabel('Password', { exact: true }).fill(fixture.accounts[role].password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  if (role === 'owner')
    await page.getByRole('combobox', { name: 'Campus', exact: true }).selectOption(fixture.campus);
}

test.describe.serial('Real school records', () => {
  test('teacher saves 7/1 attendance, reloads, and signs in again', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await login(page, 'teacher');
    await page.goto(`/daymark/attendance?class=${fixture.school_class}&date=${fixture.day}`);
    await expect(page.getByText('8 students in this class', { exact: true })).toBeVisible();
    await page
      .getByRole('group', { name: 'Attendance for Bilal Raza', exact: true })
      .getByRole('button', { name: 'Absent', exact: true })
      .click();
    await page.getByRole('button', { name: 'Save register', exact: true }).click();
    await expect(
      page.getByText('Grade 7 A saved · 7 present, 1 absent', { exact: true }),
    ).toBeVisible();
    await page.reload();
    await expect(page.getByText('Saved register', { exact: true })).toBeVisible();
    await expect(page.getByText('7 present', { exact: true })).toBeVisible();
    await expect(page.getByText('1 absent', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Sign out', exact: true }).click();
    await expect(page.getByLabel('Email or username')).toBeVisible();
    await login(page, 'teacher');
    await page.goto(`/daymark/attendance?class=${fixture.school_class}&date=${fixture.day}`);
    await expect(page.getByText('Saved register', { exact: true })).toBeVisible();
    await expect(page.getByText('7 present', { exact: true })).toBeVisible();
    expect(errors).toEqual([]);
  });

  test('owner sees saved register and posts 5000 fee with 3000 payment', async ({ page }) => {
    await login(page, 'owner');
    await page.goto(`/daymark/attendance?class=${fixture.school_class}&date=${fixture.day}`);
    await expect(page.getByText('Saved register', { exact: true })).toBeVisible();
    await page.getByRole('link', { name: 'Fees & accounts', exact: true }).click();
    await page.getByRole('button', { name: 'New fee', exact: true }).click();
    await page
      .getByRole('combobox', { name: 'Student', exact: true })
      .selectOption(fixture.student);
    await page.getByLabel('Amount (PKR)', { exact: true }).fill('5000');
    await page.getByLabel('Unique charge reference').fill('e2e-' + randomUUID());
    await page.getByRole('button', { name: 'Post fee', exact: true }).click();
    const invoice = page.getByRole('row').filter({ hasText: 'Ayesha Ali' });
    await expect(invoice).toHaveCount(1);
    await invoice.getByRole('button', { name: 'Collect', exact: true }).click();
    await page.getByLabel('Amount received (PKR)').fill('3000');
    await page.getByRole('button', { name: 'Record payment', exact: true }).click();
    await expect(page.getByText(/3,000.*received.*2,000.*still due/)).toBeVisible();
    await page.reload();
    await expect(invoice).toContainText('5,000');
    await expect(invoice).toContainText('2,000');
    await page.getByRole('tab', { name: 'Receipts', exact: true }).click();
    await expect(page.getByRole('row').filter({ hasText: 'Ayesha Ali' })).toContainText('3,000');
  });

  test('private queued report completes and its CSV downloads', async ({ page }) => {
    await login(page, 'owner');
    await page.getByRole('link', { name: 'Reports', exact: true }).click();
    await page
      .getByRole('combobox', { name: 'Report type', exact: true })
      .selectOption('Collections');
    await page.getByRole('button', { name: 'Queue report', exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Completed', exact: true })).toBeVisible({
      timeout: 30000,
    });
    const downloadEvent = page.waitForEvent('download', { timeout: 10000 });
    await page.getByRole('button', { name: 'Download private CSV', exact: true }).click();
    const downloaded = await downloadEvent;
    const path = await downloaded.path();
    expect(path).toBeTruthy();
    const csv = readFileSync(path!, 'utf8');
    expect(csv).toContain('base_received_amount');
    expect(csv).toContain('3000.00');
    expect(csv).toContain(fixture.campus);
    expect(csv).not.toContain(fixture.other_campus);
  });

  test('foreign campus teacher gets no roster or finance through direct URLs', async ({ page }) => {
    await login(page, 'outsider');
    await page.goto(`/daymark/attendance?class=${fixture.school_class}&date=${fixture.day}`);
    // The UI chooses an authorized class; server denial is checked with the foreign IDs.
    const denied = await page.request.get('/api/method/daymark.api.v1.attendance.register', {
      params: {
        campus: fixture.campus,
        school_class: fixture.school_class,
        school_date: fixture.day,
      },
    });
    expect(denied.status()).toBe(403);
    expect(await denied.text()).not.toContain('Ayesha Ali');
    const upstream = await page.request.get('/api/resource/Student');
    expect(upstream.status()).toBe(403);
    const financeResponse = page.waitForResponse((r) => r.url().includes('fees.workspace'));
    await page.goto('/daymark/fees');
    expect((await financeResponse).status()).toBe(403);
    await expect(
      page.getByText('Your role cannot perform this action.', { exact: true }),
    ).toBeVisible();
    await expect(page.getByText('TOTAL OUTSTANDING', { exact: true })).toHaveCount(0);
  });

  test('mobile register stays usable with reduced motion and keyboard focus', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await login(page, 'teacher');
    await page.goto(`/daymark/attendance?class=${fixture.school_class}&date=${fixture.day}`);
    await expect(page.getByText('Saved register', { exact: true })).toBeVisible();
    const sizes = await page.evaluate(() => ({
      width: innerWidth,
      scroll: document.documentElement.scrollWidth,
    }));
    expect(sizes.scroll).toBeLessThanOrEqual(sizes.width);
    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe('BODY');
    await expect(
      page
        .getByRole('group', { name: 'Attendance for Bilal Raza', exact: true })
        .getByRole('button', { name: 'Absent', exact: true }),
    ).toHaveAttribute('aria-pressed', 'true');
  });

  test('expense requires independent review through the common inbox and survives reload', async ({
    page,
  }) => {
    await login(page, 'owner');
    await page.getByRole('link', { name: 'Accounting approvals', exact: true }).click();
    await page.getByRole('button', { name: 'Approval policy', exact: true }).click();
    await page.getByLabel('Principal approval limit · PKR', { exact: true }).fill('10000');
    await page.getByLabel('Approval validity · days', { exact: true }).fill('7');
    await page.getByRole('checkbox', { name: fixture.expense_label, exact: true }).check();
    await page
      .getByLabel('Approved policy reference and reason')
      .fill('Synthetic browser approval policy');
    await page.getByRole('button', { name: 'Save policy version', exact: true }).click();
    await expect(page.getByText('Approval policy v1', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'New request', exact: true }).click();
    await page
      .getByRole('combobox', { name: 'Expense account', exact: true })
      .selectOption(fixture.expense_account);
    await page.getByLabel('Amount · PKR', { exact: true }).fill('250');
    const reference = 'e2e-expense-' + randomUUID();
    await page.getByLabel('Unique source reference', { exact: true }).fill(reference);
    await page
      .getByLabel('Reason and supporting document reference')
      .fill('Synthetic office supplies receipt');
    await page.getByRole('button', { name: 'Send for approval', exact: true }).click();
    await expect(page.getByText('Expense · Pending', { exact: true })).toBeVisible();
    const path = new URL(page.url()).pathname;
    await expect(page.getByRole('button', { name: 'Approve and post', exact: true })).toHaveCount(
      0,
    );
    await page.getByRole('button', { name: 'Sign out', exact: true }).click();
    await expect(page.getByLabel('Email or username')).toBeVisible();
    await login(page, 'reviewer');
    await page.getByRole('link', { name: 'Inbox & approvals', exact: true }).click();
    const task = page.getByRole('row').filter({ hasText: 'Accounting' });
    await expect(task).toHaveCount(1);
    await task.getByRole('link', { name: 'Open review', exact: true }).click();
    await expect(page.getByText(reference, { exact: true })).toBeVisible();
    await page.getByLabel('Review reason').fill('Verified source receipt and campus budget');
    await page.getByRole('button', { name: 'Approve and post', exact: true }).click();
    await expect(page.getByText('Expense · Posted', { exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByText('Expense · Posted', { exact: true })).toBeVisible();
    expect(new URL(page.url()).pathname).toBe(path);
    await expect(page.getByText(/Journal Entry ACC-JV-/)).toBeVisible();
  });

  test('notification preferences persist without granting teacher approval access', async ({
    page,
  }) => {
    await login(page, 'teacher');
    await page.getByRole('link', { name: 'Inbox & approvals', exact: true }).click();
    await expect(
      page.getByText('No approvals waiting for your role.', { exact: true }),
    ).toBeVisible();
    await page.getByRole('checkbox', { name: 'My saved registers', exact: true }).check();
    await page.getByRole('button', { name: 'Save preferences', exact: true }).click();
    await expect(
      page.getByText('Notification preferences saved for this campus.', { exact: true }),
    ).toBeVisible();
    await page.reload();
    await expect(
      page.getByRole('checkbox', { name: 'My saved registers', exact: true }),
    ).toBeChecked();
    await expect(page.getByText('email · Not configured', { exact: true })).toBeVisible();
    const denied = await page.request.get('/api/method/daymark.api.v1.accounting.workspace', {
      params: { campus: fixture.campus },
    });
    expect(denied.status()).toBe(403);
  });

  test('module activation controls persist and the class export downloads', async ({ page }) => {
    await login(page, 'owner');
    await page.getByRole('link', { name: 'School service', exact: true }).click();
    await page.getByLabel('Reason for the next change').fill('Synthetic module access review');
    const row = page.getByRole('row').filter({ hasText: 'Learning and homework' });
    await row.getByRole('button', { name: 'Disable', exact: true }).click();
    await expect(row.getByRole('button', { name: 'Activate', exact: true })).toBeVisible();
    await page.reload();
    await expect(row.getByRole('button', { name: 'Activate', exact: true })).toBeVisible();
    const session = await page.request.get('/api/method/daymark.api.v1.session.bootstrap');
    const csrf = (await session.json()).message.data.csrf_token;
    const denied = await page.request.post('/api/method/daymark.api.v1.courses.create', {
      headers: { 'X-Frappe-CSRF-Token': csrf },
      data: {
        payload: {
          campus: fixture.campus,
          idempotency_key: randomUUID(),
          school_class: fixture.school_class,
          title: 'Disabled course',
          introduction: 'A synthetic disabled module check.',
          description: 'This course must never be inserted while learning is disabled.',
        },
      },
    });
    expect(denied.status()).toBe(409);
    expect((await denied.json()).message.error.code).toBe('MODULE_DISABLED');
    await page
      .getByLabel('Reason for the next change')
      .fill('Restore learning after synthetic check');
    await row.getByRole('button', { name: 'Activate', exact: true }).click();
    await expect(row.getByRole('button', { name: 'Disable', exact: true })).toBeVisible();
    await page
      .getByRole('combobox', { name: 'Class list', exact: true })
      .selectOption(fixture.school_class);
    const download = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download class CSV', exact: true }).click();
    expect((await download).suggestedFilename()).toBe('daymark-enrollments.csv');
  });

  test('owner grants classroom-only support and revokes an open operator session', async ({
    page,
    browser,
  }) => {
    await login(page, 'owner');
    await page.getByRole('link', { name: 'School service', exact: true }).click();
    await page
      .getByLabel('Reason for the next change')
      .fill('Investigate the synthetic classroom roster');
    await page
      .getByRole('combobox', { name: 'Platform operator', exact: true })
      .selectOption(fixture.operator);
    await page.getByRole('button', { name: 'Grant read-only access', exact: true }).click();
    await expect(
      page.getByText('Temporary classroom support access granted.', { exact: true }),
    ).toBeVisible();
    await page.getByRole('button', { name: 'Sign out', exact: true }).click();
    await expect(page.getByLabel('Email or username')).toBeVisible();
    await login(page, 'operator');
    await expect(
      page.getByRole('heading', { name: 'Classroom support.', exact: true }),
    ).toBeVisible();
    await expect(page.getByRole('cell', { name: 'Bilal Raza', exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Save register', exact: true })).toHaveCount(0);
    for (const path of [
      '/api/method/daymark.api.v1.fees.workspace',
      '/api/method/daymark.api.v1.employees.workspace',
      '/api/resource/Student',
    ]) {
      expect((await page.request.get(path, { params: { campus: fixture.campus } })).status()).toBe(
        403,
      );
    }
    const auth = (
      await (await page.request.get('/api/method/daymark.api.v1.session.bootstrap')).json()
    ).message.data;
    expect(
      (
        await page.request.post('/api/method/daymark.api.v1.attendance.submit', {
          headers: { 'X-Frappe-CSRF-Token': auth.csrf_token },
          data: { payload: {} },
        })
      ).status(),
    ).toBe(403);
    const ownerContext = await browser.newContext({
      baseURL: new URL(page.url()).origin,
      extraHTTPHeaders: { 'X-Frappe-Site-Name': fixture.site },
    });
    try {
      const ownerPage = await ownerContext.newPage();
      await login(ownerPage, 'owner');
      await ownerPage.getByRole('link', { name: 'School service', exact: true }).click();
      await ownerPage
        .getByLabel('Reason for the next change')
        .fill('Investigation complete; revoke temporary access');
      await ownerPage
        .getByRole('row')
        .filter({ hasText: fixture.operator })
        .getByRole('button', { name: 'Revoke', exact: true })
        .click();
      await expect(ownerPage.getByText('Support access revoked.', { exact: true })).toBeVisible();
      expect(
        (
          await page.request.get('/api/method/daymark.api.v1.school.classes', {
            params: { campus: fixture.campus },
          })
        ).status(),
      ).toBe(403);
      await page.reload();
      await expect(
        page.getByText('No active grant for this campus.', { exact: false }),
      ).toBeVisible();
    } finally {
      await ownerContext.close();
    }
  });
});
