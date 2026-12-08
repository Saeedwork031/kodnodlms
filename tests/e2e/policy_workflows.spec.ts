import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';
const fixture = JSON.parse(readFileSync(process.env.DAYMARK_E2E_FIXTURE!, 'utf8'));
if (fixture.site !== 'daymark-test.localhost') throw new Error('Synthetic test site only.');
async function login(page: Page, role: string, password?: string) {
  await page.goto('/daymark/login');
  await page.getByLabel('Email or username').fill(fixture.accounts[role].user);
  await page
    .getByLabel('Password', { exact: true })
    .fill(password || fixture.accounts[role].password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  if (role === 'owner')
    await page.getByRole('combobox', { name: 'Campus', exact: true }).selectOption(fixture.campus);
}

test('owner approves tuition, security and waiver rules; real worker posts one persisted batch', async ({
  page,
}) => {
  await login(page, 'owner');
  await page.goto('/daymark/fees/policies');
  await page.getByRole('button', { name: 'New policy version', exact: true }).click();
  await page.getByLabel('Policy name', { exact: true }).fill('Browser approved class rules');
  await page
    .getByRole('combobox', { name: 'Class', exact: true })
    .selectOption(fixture.school_class);
  await page
    .getByRole('combobox', { name: 'Billing calendar', exact: true })
    .selectOption('Monthly');
  await page
    .getByRole('combobox', { name: 'Partial-month rule', exact: true })
    .selectOption('Calendar Days');
  await page.getByLabel('Maximum manual discount (%)').fill('10');
  await page
    .getByRole('combobox', { name: 'Security accounting', exact: true })
    .selectOption('Refundable Deposit');
  await page
    .getByRole('combobox', { name: 'Security concession rule', exact: true })
    .selectOption('Forbidden');
  let charge = page.getByRole('group', { name: 'Charge 1', exact: true });
  await charge.getByLabel('Charge name', { exact: true }).fill('Tuition');
  await charge.getByLabel('Amount (PKR)', { exact: true }).fill('1000');
  await charge.getByLabel('Allow approved percentage discounts').check();
  await page.getByRole('button', { name: 'Add charge', exact: true }).click();
  charge = page.getByRole('group', { name: 'Charge 2', exact: true });
  await charge.getByLabel('Charge name', { exact: true }).fill('Security deposit');
  await charge.getByLabel('Amount (PKR)', { exact: true }).fill('500');
  await charge.getByRole('combobox', { name: 'Category', exact: true }).selectOption('Security');
  await charge.getByRole('combobox', { name: 'Frequency', exact: true }).selectOption('Annual');
  await page.getByRole('button', { name: 'Add charge', exact: true }).click();
  charge = page.getByRole('group', { name: 'Charge 3', exact: true });
  await charge.getByLabel('Charge name', { exact: true }).fill('Activity');
  await charge.getByLabel('Amount (PKR)', { exact: true }).fill('200');
  await charge.getByLabel('Allow an individually approved full waiver').check();
  await page.getByRole('button', { name: 'Approve policy', exact: true }).click();
  await expect(
    page.getByText('Class fee rules approved. Posted history is preserved.', { exact: true }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Assign a student plan', exact: true }).click();
  await page.getByRole('combobox', { name: 'Student', exact: true }).selectOption(fixture.student);
  const policies = (
    await (
      await page.request.get('/api/method/daymark.api.v1.fees.policies', {
        params: { campus: fixture.campus },
      })
    ).json()
  ).message.data;
  await page
    .getByRole('combobox', { name: 'Class policy', exact: true })
    .selectOption(policies.policies[0].name);
  await page.getByLabel('Approved discount (%)').fill('10');
  await page.getByLabel('Activity', { exact: true }).check();
  await page
    .getByLabel('Reason and eligibility evidence')
    .fill('Synthetic owner approved tuition discount and activity waiver');
  await page.getByRole('button', { name: 'Approve student plan', exact: true }).click();
  await expect(page.getByText('Student fee plan approved.', { exact: true })).toBeVisible();
  const scoped = await page.request.get('/api/method/daymark.api.v1.fees.policies', {
    params: { campus: fixture.campus, student: fixture.student },
  });
  expect(scoped.status()).toBe(200);
  const plans = (await scoped.json()).message.data.plans;
  expect(plans).toHaveLength(1);
  expect(plans[0].student).toBe(fixture.student);
  const foreignOptions = await page.request.get('/api/method/daymark.api.v1.lookups.search', {
    params: { campus: fixture.other_campus, purpose: 'fees', kind: 'Student' },
  });
  const foreignStudent = (await foreignOptions.json()).message.data.options[0].value;
  const deniedPlan = await page.request.get('/api/method/daymark.api.v1.fees.policies', {
    params: { campus: fixture.campus, student: foreignStudent },
  });
  expect(deniedPlan.status()).toBe(404);
  const deniedBody = (await deniedPlan.json()).message;
  expect(deniedBody.error.code).toBe('NOT_FOUND');
  expect(deniedBody).not.toHaveProperty('data');
  await page.getByRole('button', { name: 'Preview charges', exact: true }).click();
  await expect(page.getByText(/Batch total.*1,400/)).toBeVisible();
  const queued = page.waitForResponse(
    (r) => r.url().includes('fees.post_batch') && r.request().method() === 'POST',
  );
  await page.getByRole('button', { name: 'Post reviewed batch', exact: true }).click();
  const job = (await (await queued).json()).message.data.job;
  await expect
    .poll(
      async () =>
        (
          await (
            await page.request.get('/api/method/daymark.api.v1.fees.billing_job', {
              params: { campus: fixture.campus, name: job },
            })
          ).json()
        ).message.data.state,
      { timeout: 30000 },
    )
    .toBe('Completed');
  await page.reload();
  await expect(page.getByRole('cell', { name: 'Completed', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Refresh status', exact: true }).click();
  await expect(page.getByText(/1 invoices.*1,400.*1 waived lines/)).toBeVisible();
  await page.getByRole('button', { name: 'Preview charges', exact: true }).click();
  await expect(page.getByRole('cell', { name: 'No unbilled charges.', exact: true })).toBeVisible();
  await page.screenshot({ path: 'docs/testing/evidence/fee-policy-browser.png', fullPage: true });
});

test('verified recovery invalidates an existing session; reused link and revoked invitation fail', async ({
  browser,
  page,
}) => {
  const teacherContext = await browser.newContext({
    extraHTTPHeaders: { 'X-Frappe-Site-Name': 'daymark-test.localhost' },
  });
  const teacher = await teacherContext.newPage();
  // An explicit URL is needed because this independent browser context has no baseURL.
  await teacher.goto('http://127.0.0.1:8017/daymark/login');
  await teacher.getByLabel('Email or username').fill(fixture.accounts.teacher.user);
  await teacher.getByLabel('Password', { exact: true }).fill(fixture.accounts.teacher.password);
  await teacher.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(teacher.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  await login(page, 'owner');
  await page.goto('/daymark/access');
  await page.getByText('Verified account recovery', { exact: true }).click();
  await page
    .getByRole('combobox', { name: 'School member to recover', exact: true })
    .selectOption(fixture.accounts.teacher.user);
  await page
    .getByLabel('Identity verification record')
    .fill('Synthetic owner verified staff identity in the private test fixture');
  await page.getByRole('button', { name: 'Create private recovery link', exact: true }).click();
  const url = await page.getByLabel('Recovery link', { exact: true }).inputValue();
  expect(url).toContain('/daymark/recover#');
  const recoveryContext = await browser.newContext({
    extraHTTPHeaders: { 'X-Frappe-Site-Name': 'daymark-test.localhost' },
  });
  const recovery = await recoveryContext.newPage();
  await recovery.goto(url);
  const password = 'Recovered-local-passphrase-' + randomUUID();
  await recovery.getByLabel('New password', { exact: true }).fill(password);
  await recovery.getByLabel('Confirm new password', { exact: true }).fill(password);
  await recovery.getByRole('button', { name: 'Set new password', exact: true }).click();
  await expect(
    recovery.getByRole('heading', { name: 'Your password is updated.', exact: true }),
  ).toBeVisible();
  const oldSession = await teacher.request.get(
    'http://127.0.0.1:8017/api/method/daymark.api.v1.school.classes',
    { params: { campus: fixture.campus } },
  );
  expect([401, 403]).toContain(oldSession.status());
  await recovery.goto(url);
  await recovery.getByLabel('New password', { exact: true }).fill(password);
  await recovery.getByLabel('Confirm new password', { exact: true }).fill(password);
  await recovery.getByRole('button', { name: 'Set new password', exact: true }).click();
  await expect(
    recovery.getByText('This recovery link is expired or has already been used.', { exact: true }),
  ).toBeVisible();
  await recovery.goto('http://127.0.0.1:8017/daymark/login');
  await recovery.getByLabel('Email or username').fill(fixture.accounts.teacher.user);
  await recovery.getByLabel('Password', { exact: true }).fill(password);
  await recovery.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(recovery.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Invite someone', exact: true }).click();
  await page.getByLabel('Full name', { exact: true }).fill('Revoked synthetic invite');
  await page.getByLabel('Email', { exact: true }).fill(fixture.invitee);
  await page.getByRole('button', { name: 'Create invitation', exact: true }).click();
  const invitationUrl = await page.getByLabel('Invitation link', { exact: true }).inputValue();
  await page.getByRole('button', { name: 'Revoke', exact: true }).click();
  await page.getByLabel('Revocation reason').fill('Synthetic test invitation withdrawn');
  await page.getByRole('button', { name: 'Revoke invitation', exact: true }).click();
  await expect(page.getByRole('cell', { name: 'Revoked', exact: true })).toBeVisible();
  await recovery.goto(invitationUrl);
  await expect(
    recovery.getByText('This invitation is expired or has already been used.', { exact: true }),
  ).toBeVisible();
  await teacherContext.close();
  await recoveryContext.close();
});
