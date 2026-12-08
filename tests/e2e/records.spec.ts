import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';

const f = JSON.parse(readFileSync(process.env.DAYMARK_E2E_FIXTURE!, 'utf8'));
if (f.site !== 'daymark-test.localhost') throw new Error('Wrong fixture site.');

async function login(page: Page, role: 'owner' | 'hr' | 'teacher' | 'accountant' | 'principal') {
  await page.goto('/daymark/');
  await page.getByLabel('Email or username').fill(f.accounts[role].user);
  await page.getByLabel('Password', { exact: true }).fill(f.accounts[role].password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  if (role === 'owner')
    await page.getByRole('combobox', { name: 'Campus', exact: true }).selectOption(f.campus);
}
async function stage(page: Page, kind: string, csv: string, source: string) {
  await page.goto('/daymark/imports');
  await page.getByRole('button', { name: 'Import records', exact: true }).click();
  await page.getByRole('combobox', { name: 'Record type', exact: true }).selectOption(kind);
  await page.getByLabel('Source system ID').fill(source);
  await page.getByLabel('CSV records').fill(csv);
  await page.getByRole('button', { name: 'Run dry review' }).click();
  await expect(page).toHaveURL(/\/imports\/.+/);
  await expect(page.getByRole('heading', { name: new RegExp(kind + ' ·') })).toContainText('Draft');
  return new URL(page.url()).pathname;
}
async function approve(page: Page, path: string) {
  await page.goto(path);
  await page.getByLabel('Import action reason').fill('Verified the original signed records');
  await page.getByRole('button', { name: /Approve 1 valid rows/ }).click();
  await expect(page.getByRole('heading', { name: /Completed/ })).toBeVisible({ timeout: 45000 });
  await expect(page.getByText(/1 accepted/)).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: /Completed/ })).toBeVisible();
}

test('HR attendance import is reviewed and persisted without duplicate workdays', async ({
  page,
  browser,
}) => {
  await login(page, 'hr');
  const csv = `external_id,employee,attendance_date,status,reason,campus\nDAY1,${f.employee},${f.day},Half Day,Verified signed register,${f.campus}\nBAD,missing-employee,${f.day},Present,Verified source row,${f.campus}`;
  const source = 'staff-' + randomUUID();
  const path = await stage(page, 'Staff Attendance', csv, source);
  await expect(page.getByText(/1 rejected.*1 ready/)).toBeVisible();
  const context = await browser.newContext({
    baseURL: 'http://127.0.0.1:8017',
    extraHTTPHeaders: { 'X-Frappe-Site-Name': f.site },
  });
  const owner = await context.newPage();
  await login(owner, 'owner');
  await approve(owner, path);
  await page.reload();
  await expect(page.getByText('Half Day', { exact: false }).first()).toBeVisible();
  await stage(page, 'Staff Attendance', csv, source);
  await expect(page.getByText(/1 already imported/)).toBeVisible();
  await page.goto('/daymark/staff-attendance');
  await expect(page.getByText('Browser Teacher', { exact: false }).first()).toBeVisible();
  await context.close();
});

test('opening-balance import posts through independent approval and survives reload', async ({
  page,
  browser,
}) => {
  await login(page, 'accountant');
  const csv = `external_id,student,amount,posting_date,due_date,source_reference,reason,campus\nINV1,${f.student},5000,${f.day},${f.day},LEGACY-OPEN-1,Verified original unpaid invoice,${f.campus}\nBAD,${f.student},-20,${f.day},${f.day},LEGACY-BAD,Invalid negative example,${f.campus}`;
  const path = await stage(page, 'Opening Balances', csv, 'opening-' + randomUUID());
  await expect(page.getByText(/1 rejected.*1 ready/)).toBeVisible();
  const context = await browser.newContext({
    baseURL: 'http://127.0.0.1:8017',
    extraHTTPHeaders: { 'X-Frappe-Site-Name': f.site },
  });
  const owner = await context.newPage();
  await login(owner, 'owner');
  await approve(owner, path);
  await owner.goto('/daymark/students/' + f.student);
  await expect(owner.getByText(/5,000.*due/)).toBeVisible();
  await owner.reload();
  await expect(owner.getByText(/5,000.*due/)).toBeVisible();
  await owner.screenshot({
    path: 'docs/testing/evidence/student-profile-browser.png',
    fullPage: true,
  });
  await context.close();
});

test('student enrollment needs no document and optional private uploads remain available', async ({
  page,
}) => {
  await login(page, 'owner');
  await page.goto('/daymark/students');
  await page.getByRole('link', { name: 'Add student', exact: true }).click();
  await page.getByLabel('First name (required)', { exact: true }).fill('BrowserAdmission');
  await page.getByLabel('Last name (optional)', { exact: true }).fill('Fixture');
  await page.getByLabel('Date of birth (required)', { exact: true }).fill('2014-02-01');
  await page.getByRole('button', { name: 'Save and enroll', exact: true }).first().click();
  await expect(page).toHaveURL(/\/students\?/);
  await expect(
    page.getByRole('link', { name: 'BrowserAdmission Fixture', exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole('link', { name: 'BrowserAdmission Fixture', exact: true }),
  ).toBeVisible();
  await page.goto('/daymark/students/admissions');
  const row = page.getByRole('row').filter({ hasText: 'BrowserAdmission Fixture' });
  await expect(row).toContainText('Approved');
  await row.getByRole('button', { name: 'Documents (optional)', exact: true }).click();
  await page.getByLabel('Document category', { exact: true }).fill('Signed form');
  await page
    .getByLabel('Verification note', { exact: true })
    .fill('Reviewed synthetic signed admission form');
  await page.getByLabel('Document image', { exact: true }).setInputFiles({
    name: 'synthetic-scan.png',
    mimeType: 'image/png',
    buffer: Buffer.from(f.image, 'base64'),
  });
  await page.getByRole('button', { name: 'Save private document', exact: true }).click();
  await expect(page.getByText('Private document saved.', { exact: true })).toBeVisible();
  await row.getByRole('link', { name: 'View student', exact: true }).click();
  await expect(
    page.getByRole('heading', { name: 'BrowserAdmission Fixture', exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(page.getByText('Signed form', { exact: true })).toBeVisible();
  const event = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Download image', exact: true }).click();
  const download = await event;
  const bytes = readFileSync((await download.path())!);
  expect(bytes.subarray(0, 2)).toEqual(Buffer.from([255, 216]));
});

test('personnel image stays private to HR after upload and reload', async ({ page, browser }) => {
  await login(page, 'hr');
  await page.goto('/daymark/employees/' + f.employee);
  await page.getByLabel('Document category', { exact: true }).fill('Contract scan');
  await page
    .getByLabel('Verification note', { exact: true })
    .fill('Checked the synthetic signed contract');
  await page.getByLabel('Document image', { exact: true }).setInputFiles({
    name: 'synthetic-contract.png',
    mimeType: 'image/png',
    buffer: Buffer.from(f.image, 'base64'),
  });
  await page.getByRole('button', { name: 'Save private document', exact: true }).click();
  await expect(page.getByText('Private document saved.', { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText('Contract scan', { exact: true })).toBeVisible();
  const href = await page
    .getByRole('link', { name: 'Download image', exact: true })
    .getAttribute('href');
  const context = await browser.newContext({
    baseURL: 'http://127.0.0.1:8017',
    extraHTTPHeaders: { 'X-Frappe-Site-Name': f.site },
  });
  const teacher = await context.newPage();
  await login(teacher, 'teacher');
  const denied = await teacher.request.get(href!);
  expect(denied.status()).toBe(403);
  await context.close();
});

test('owner approves a campus reorder level and sees persisted stock advice', async ({ page }) => {
  await login(page, 'owner');
  await page.goto('/daymark/inventory');
  await page
    .getByRole('button', { name: 'Reorder policy for Browser Mathematics Book', exact: true })
    .click();
  await page.getByLabel('Reorder at or below', { exact: true }).fill('5');
  await page.getByLabel('Target stock quantity', { exact: true }).fill('20');
  await page
    .getByLabel('Reorder approval reason', { exact: true })
    .fill('Reviewed upcoming classroom supplies');
  await page.getByRole('button', { name: 'Approve reorder policy', exact: true }).click();
  await expect(page.getByText('Review purchase of 20 units', { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText('At 5 · target 20 · version 1', { exact: true })).toBeVisible();
  await page.screenshot({ path: 'docs/testing/evidence/reorder-browser.png', fullPage: true });
});

test('a second principal approves a historical exit while posted dues remain collectible', async ({
  page,
  browser,
}) => {
  await login(page, 'owner');
  await page.goto('/daymark/students/' + f.student);
  const date = new Date(f.day + 'T12:00:00Z');
  date.setUTCDate(date.getUTCDate() - 1);
  const actual = date.toISOString().slice(0, 10);
  await page.getByLabel('Actual exit date', { exact: true }).fill(actual);
  await page.getByRole('button', { name: 'Review exit impact', exact: true }).click();
  await expect(page.getByText(/1 posted or cancelled invoices/)).toBeVisible();
  await page
    .getByLabel('Historical exit reason', { exact: true })
    .fill('Verified historical departure against school records');
  await page
    .getByRole('checkbox', {
      name: 'I have reviewed the records and request that posted dues remain collectible.',
    })
    .check();
  await page.getByRole('button', { name: 'Request historical exit', exact: true }).click();
  await expect(
    page.getByText('Waiting for a different owner or principal.', { exact: true }),
  ).toBeVisible();
  const context = await browser.newContext({
    baseURL: 'http://127.0.0.1:8017',
    extraHTTPHeaders: { 'X-Frappe-Site-Name': f.site },
  });
  const principal = await context.newPage();
  await login(principal, 'principal');
  await principal.goto('/daymark/students/' + f.student);
  await principal
    .getByLabel('Exit review reason', { exact: true })
    .fill('Reviewed original invoice and retain the historical due');
  await principal
    .getByRole('checkbox', {
      name: 'I reviewed the effective date and posted dues; approval keeps these dues collectible.',
    })
    .check();
  await principal.getByRole('button', { name: 'Approve historical exit', exact: true }).click();
  await expect(
    principal.getByRole('heading', { name: 'Approved · exit from ' + actual, exact: true }),
  ).toBeVisible();
  await principal.reload();
  await expect(
    principal.getByRole('heading', { name: 'Approved · exit from ' + actual, exact: true }),
  ).toBeVisible();
  await expect(principal.getByText(/5,000.*due/, { exact: false }).first()).toBeVisible();
  await principal.screenshot({
    path: 'docs/testing/evidence/reviewed-exit-browser.png',
    fullPage: true,
  });
  await context.close();
});
