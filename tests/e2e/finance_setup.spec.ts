import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';

const fixture = JSON.parse(readFileSync(process.env.DAYMARK_PROVISION_FIXTURE!, 'utf8'));
if (fixture.site !== 'daymark-provision.localhost')
  throw new Error('Only the synthetic provisioned school is accepted.');

test('owner prepares legal company, approves mappings, activates fees and posts a reconciled receipt', async ({
  page,
}) => {
  await page.goto('/daymark/');
  await page.getByLabel('Email or username').fill(fixture.user);
  await page.getByLabel('Password', { exact: true }).fill(fixture.password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  const boot = (
    await (await page.request.get('/api/method/daymark.api.v1.session.bootstrap')).json()
  ).message.data;
  expect(boot.campuses.every((c: { is_demo: number }) => c.is_demo)).toBe(true);
  await page.goto('/daymark/fees/setup');
  await expect(
    page.getByRole('button', { name: 'Prepare legal company', exact: true }),
  ).toBeVisible();
  const company = 'Provisioned School Accounts ' + randomUUID().slice(0, 8);
  await page.getByLabel('Legal company name', { exact: true }).fill(company);
  await page
    .getByLabel('Company abbreviation', { exact: true })
    .fill(randomUUID().replaceAll('-', '').slice(0, 7).toUpperCase());
  await page
    .getByLabel('Company approval reference', { exact: true })
    .fill('Synthetic owner reviewed company and fiscal period');
  await page.getByRole('button', { name: 'Prepare legal company', exact: true }).click();
  await expect(
    page.getByText(
      'Legal company and chart prepared. Review and approve the campus account mappings below.',
      { exact: true },
    ),
  ).toBeVisible();
  await page
    .getByLabel('Mapping approval reason', { exact: true })
    .fill('Synthetic owner reviewed the campus account mapping');
  await page
    .getByLabel('Cost center name', { exact: true })
    .fill('Campus Operations ' + randomUUID().slice(0, 8));
  await page.getByRole('button', { name: 'Create campus cost center', exact: true }).click();
  await expect(page.getByText('Campus cost center created.', { exact: true })).toBeVisible();
  const response = await page.request.get('/api/method/daymark.api.v1.fees.setup_options', {
    params: { campus: fixture.campus, company },
  });
  expect(response.ok()).toBe(true);
  const setup = (await response.json()).message.data;
  for (const [label, kind] of [
    ['Student receivables', 'Receivable'],
    ['Cash receipts', 'Cash'],
  ]) {
    await page
      .getByRole('combobox', { name: label, exact: true })
      .selectOption(
        setup.accounts.find((a: { account_type: string }) => a.account_type === kind).name,
      );
  }
  await page
    .getByRole('combobox', { name: 'Fee income', exact: true })
    .selectOption(setup.accounts.find((a: { root_type: string }) => a.root_type === 'Income').name);
  await page
    .getByRole('combobox', { name: 'Student security-deposit liability', exact: true })
    .selectOption(
      setup.accounts.find(
        (a: { account_name: string }) => a.account_name === 'School security deposits',
      ).name,
    );
  await page.getByRole('button', { name: 'Approve account mappings', exact: true }).click();
  await expect(
    page.getByText(
      'Campus account mappings approved. Activate Fees in School service when ready.',
      { exact: true },
    ),
  ).toBeVisible();
  await page.reload();
  await expect(page.getByRole('combobox', { name: 'Legal company', exact: true })).toHaveValue(
    company,
  );
  // Re-saving a loaded mapping must not mass-assign the server's revision field.
  await page
    .getByLabel('Mapping approval reason', { exact: true })
    .fill('Synthetic reload review of persisted account mappings');
  await page.getByRole('button', { name: 'Approve account mappings', exact: true }).click();
  await expect(
    page.getByText(
      'Campus account mappings approved. Activate Fees in School service when ready.',
      { exact: true },
    ),
  ).toBeVisible();
  await page.getByRole('link', { name: 'School service', exact: true }).click();
  await page
    .getByLabel('Reason for the next change')
    .fill('Accounts and fiscal period reviewed for first billing');
  await page
    .getByRole('row')
    .filter({ hasText: 'Fees and receipts' })
    .getByRole('button', { name: 'Activate', exact: true })
    .click();
  await expect(
    page
      .getByRole('row')
      .filter({ hasText: 'Fees and receipts' })
      .getByRole('button', { name: 'Disable', exact: true }),
  ).toBeVisible();
  await page.getByRole('link', { name: 'Fees & accounts', exact: true }).click();
  await page.getByRole('button', { name: 'New fee', exact: true }).click();
  const students = (
    await (
      await page.request.get('/api/method/daymark.api.v1.fees.workspace', {
        params: { campus: fixture.campus },
      })
    ).json()
  ).message.data.students;
  const student = students.find((s: { student_name: string }) => s.student_name === 'Ayesha Ali');
  await page.getByRole('combobox', { name: 'Student', exact: true }).selectOption(student.name);
  await page.getByLabel('Amount (PKR)', { exact: true }).fill('5000');
  await page.getByLabel('Unique charge reference').fill('provisioned-e2e-' + randomUUID());
  await page.getByRole('button', { name: 'Post fee', exact: true }).click();
  const invoice = page.getByRole('row').filter({ hasText: 'Ayesha Ali' });
  await expect(invoice).toHaveCount(1);
  await invoice.getByRole('button', { name: 'Collect', exact: true }).click();
  await page.getByLabel('Amount received (PKR)').fill('3000');
  await page.getByRole('button', { name: 'Record payment', exact: true }).click();
  await expect(page.getByText(/3,000.*received.*2,000.*still due/)).toBeVisible();
  await page.reload();
  await expect(invoice).toContainText('2,000');
  await page.screenshot({
    path: 'docs/testing/evidence/finance-setup-browser.png',
    fullPage: true,
  });
});
