import { test, expect, type Page, type Browser } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';
const f = JSON.parse(readFileSync(process.env.DAYMARK_E2E_FIXTURE!, 'utf8'));
if (f.site !== 'daymark-test.localhost') throw new Error('Wrong fixture site.');

async function login(page: Page, role: string) {
  await page.goto('/daymark/');
  await page.getByLabel('Email or username').fill(f.accounts[role].user);
  await page.getByLabel('Password', { exact: true }).fill(f.accounts[role].password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Campus', exact: true })).toBeVisible();
  if (role === 'owner')
    await page.getByRole('combobox', { name: 'Campus', exact: true }).selectOption(f.campus);
}
async function separate(browser: Browser, role: string) {
  const context = await browser.newContext({
    baseURL: 'http://127.0.0.1:8017',
    extraHTTPHeaders: { 'X-Frappe-Site-Name': f.site },
    viewport: { width: 1440, height: 1100 },
  });
  const page = await context.newPage();
  await login(page, role);
  return { context, page };
}

test('owner prepares a separate academic session, term, class and future holiday', async ({
  page,
}) => {
  await login(page, 'owner');
  await page.goto('/daymark/academics');
  const year = Number(f.day.slice(0, 4)) + 1;
  const label = `Browser ${year} ${randomUUID().slice(0, 6)}`;
  await page.getByRole('button', { name: 'New academic session', exact: true }).click();
  await page.getByLabel('Session name', { exact: true }).fill(label);
  await page.getByLabel('Session starts', { exact: true }).fill(`${year}-01-01`);
  await page.getByLabel('Session ends', { exact: true }).fill(`${year}-12-31`);
  await page.getByLabel('Session approval reason').fill('Reviewed synthetic next school session');
  await page.getByRole('button', { name: 'Approve academic session' }).click();
  await expect(page.getByRole('row').filter({ hasText: label })).toContainText('Upcoming');
  await page.reload();
  await expect(page.getByRole('row').filter({ hasText: label })).toContainText('Upcoming');
  await page.getByRole('button', { name: 'Add term', exact: true }).click();
  await page.getByRole('combobox', { name: 'Term session', exact: true }).selectOption(label);
  await page.getByLabel('Term name', { exact: true }).fill('First term');
  await page.getByLabel('Term starts', { exact: true }).fill(`${year}-01-01`);
  await page.getByLabel('Term ends', { exact: true }).fill(`${year}-06-30`);
  await page.getByRole('button', { name: 'Save academic term' }).click();
  await expect(page.getByText(`First term · ${label}`, { exact: false })).toBeVisible();
  const holiday = new Date(`${year}-01-01T12:00:00Z`);
  while ([0, 6].includes(holiday.getUTCDay())) holiday.setUTCDate(holiday.getUTCDate() + 1);
  await page.getByRole('button', { name: 'Change a future school day' }).click();
  await page.getByRole('combobox', { name: 'Calendar session', exact: true }).selectOption(label);
  await page.getByLabel('Calendar date', { exact: true }).fill(holiday.toISOString().slice(0, 10));
  await page.getByLabel('Calendar change reason').fill('Reviewed synthetic campus closure');
  await page.getByRole('button', { name: 'Save calendar change' }).click();
  await expect(page.getByText('Reviewed synthetic campus closure', { exact: true })).toBeVisible();
  await page.screenshot({
    path: 'docs/testing/evidence/academic-session-browser.png',
    fullPage: true,
  });
  await page.goto('/daymark/students');
  await page.getByRole('button', { name: 'Add class', exact: true }).click();
  await page
    .getByRole('combobox', { name: 'Class academic session', exact: true })
    .selectOption(label);
  await page.getByLabel('Class & section', { exact: true }).fill('Grade 8 A');
  await page.getByLabel('Grade / program', { exact: true }).fill('Grade 8');
  await page.getByRole('button', { name: 'Save class', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'CLASS & SECTION', exact: true })).toContainText(
    label,
  );
  await page.reload();
  await expect(page.getByRole('combobox', { name: 'CLASS & SECTION', exact: true })).toContainText(
    label,
  );
});

test('timetable offers an available substitute and saves a reviewed schedule change', async ({
  page,
}) => {
  await login(page, 'owner');
  await page.goto('/daymark/academics');
  for (const [kind, name] of [
    ['Course', 'Browser Mathematics'],
    ['Room', 'Browser Room'],
  ]) {
    await page.getByRole('combobox', { name: 'Record type', exact: true }).selectOption(kind);
    await page.getByLabel('Name', { exact: true }).fill(name);
    await page.getByRole('button', { name: 'Save record', exact: true }).click();
    await expect(page.getByText('Academic record saved.', { exact: true })).toBeVisible();
    await expect(page.getByText(name, { exact: false }).first()).toBeVisible();
  }
  await page.goto('/daymark/timetable');
  await page.getByRole('button', { name: 'Schedule lessons', exact: true }).click();
  await page.getByRole('combobox', { name: 'Class', exact: true }).selectOption(f.school_class);
  await page
    .getByRole('combobox', { name: 'Teacher', exact: true })
    .selectOption(f.accounts.teacher.user);
  const subject = page.getByRole('combobox', { name: 'Subject', exact: true });
  await subject.selectOption(
    (await subject
      .getByRole('option', { name: 'Browser Mathematics', exact: true })
      .getAttribute('value'))!,
  );
  const room = page.getByRole('combobox', { name: 'Room', exact: true });
  await room.selectOption(
    (await room.getByRole('option', { name: /Browser Room/ }).getAttribute('value'))!,
  );
  await page.getByLabel('First lesson', { exact: true }).fill(f.day);
  await page.getByRole('button', { name: 'Save timetable', exact: true }).click();
  const lesson = page.locator('.lesson-row').filter({ hasText: 'Browser Mathematics' });
  await expect(lesson).toContainText('Planned');
  await lesson.getByRole('button', { name: 'Update', exact: true }).click();
  await page
    .getByRole('combobox', { name: 'Lesson status', exact: true })
    .selectOption('Substituted');
  const available = page.getByRole('combobox', { name: 'Substitute teacher', exact: true });
  await expect(available.locator(`option[value="${f.accounts.teacher.user}"]`)).toHaveCount(0);
  await available.selectOption(f.accounts.substitute.user);
  await page
    .getByLabel('Teaching note / reason')
    .fill('Reviewed available substitute for this lesson');
  await page.getByRole('button', { name: 'Save lesson record' }).click();
  await expect(lesson).toContainText('Substituted');
  await page.reload();
  await expect(lesson).toContainText('Substituted');
  await lesson.getByRole('button', { name: 'Reschedule', exact: true }).click();
  await page.getByLabel('New start time', { exact: true }).fill('11:00');
  await page.getByLabel('New end time', { exact: true }).fill('12:00');
  await page
    .getByLabel('Rescheduling reason')
    .fill('Reviewed classroom availability for this period');
  await page.getByRole('button', { name: 'Save new schedule', exact: true }).click();
  await expect(lesson).toContainText('11:00');
  await page.reload();
  await expect(lesson).toContainText('11:00');
  await page.goto('/daymark/attendance/monthly');
  await page.getByRole('button', { name: 'Review reporting policy' }).click();
  await page.getByLabel('Reporting effective from').fill(`${f.day.slice(0, 4)}-01-01`);
  await page
    .getByRole('combobox', { name: 'Late attendance credit', exact: true })
    .selectOption('None');
  await page
    .getByRole('combobox', { name: 'Excused absence denominator', exact: true })
    .selectOption('Exclude');
  await page
    .getByLabel('Reporting policy reason')
    .fill('Reviewed school attendance reporting definition');
  await page.getByRole('button', { name: 'Approve reporting policy' }).click();
  await expect(page.getByText(/Version 1.*from/)).toBeVisible();
  await page.reload();
  await expect(page.getByText(/Late credit: None/)).toBeVisible();
});

test('teacher publishes a course and quiz, learner completes the sequence after re-sign-in', async ({
  page,
  browser,
}) => {
  await login(page, 'teacher');
  await page.goto('/daymark/learning');
  await page.getByRole('button', { name: 'Create a course' }).click();
  await page.getByLabel('Course title', { exact: true }).fill('Browser Fractions');
  await page.getByLabel('Short introduction').fill('Understand fractions through equal shares.');
  await page
    .getByLabel('Description', { exact: true })
    .fill('A synthetic two-lesson learning sequence with a graded practice quiz.');
  await page.getByRole('button', { name: 'Create draft course' }).click();
  await expect(page.getByRole('heading', { name: 'Browser Fractions', exact: true })).toBeVisible();
  const coursePath = new URL(page.url()).pathname;
  await page.getByRole('button', { name: 'Add to outline' }).click();
  await page.getByLabel('Title', { exact: true }).fill('Ideas');
  await page.getByRole('button', { name: 'Save to outline' }).click();
  for (const title of ['Equal shares', 'More practice']) {
    await page.getByRole('button', { name: 'Add to outline' }).click();
    await page.getByRole('combobox', { name: 'Add', exact: true }).selectOption('Lesson');
    await page.getByLabel('Title', { exact: true }).fill(title);
    await page
      .getByLabel('Lesson text')
      .fill('One half is equivalent to two quarters of the same whole.');
    await page.getByRole('button', { name: 'Save to outline' }).click();
    await expect(page.getByRole('button', { name: title, exact: true })).toBeVisible();
  }
  await page.getByRole('link', { name: 'Build a quiz' }).click();
  await page.getByLabel('Question', { exact: true }).fill('Which choice equals one half?');
  for (const [index, value] of [
    'One quarter',
    'Two quarters',
    'Three quarters',
    'One whole',
  ].entries())
    await page.getByLabel(`Option ${index + 1}`, { exact: true }).fill(value);
  await page.getByLabel('Correct', { exact: true }).nth(1).check();
  await page.getByRole('button', { name: 'Save to question bank' }).click();
  await expect(
    page.getByText('Question saved in this course’s bank.', { exact: true }),
  ).toBeVisible();
  await page.getByLabel('Quiz title', { exact: true }).fill('Browser fractions check');
  await page
    .getByRole('combobox', { name: 'Lesson', exact: true })
    .selectOption({ label: 'Equal shares' });
  await page.getByLabel('Maximum attempts', { exact: true }).fill('1');
  await page.getByRole('button', { name: 'Save quiz draft' }).click();
  await page.getByRole('button', { name: 'Publish quiz', exact: true }).click();
  const quizPath = new URL(page.url()).pathname;
  await page.getByRole('link', { name: 'Back to course' }).click();
  await page.getByRole('button', { name: 'Publish course', exact: true }).click();
  await page.getByRole('button', { name: 'Sync class enrollment' }).click();
  await expect(page.getByText(/1 learner enrolled/)).toBeVisible();
  await page.getByRole('button', { name: 'Sync class enrollment' }).click();
  const student = await separate(browser, 'student');
  await student.page.goto(coursePath);
  await expect(
    student.page.getByRole('button', { name: 'More practice', exact: true }),
  ).toBeDisabled();
  await student.page.goto(quizPath);
  await student.page.getByRole('button', { name: 'Start attempt' }).click();
  await expect(
    student.page.getByRole('radio', { name: 'Two quarters', exact: true }),
  ).toBeVisible();
  const response = await student.page.request.get('/api/method/daymark.api.v1.quizzes.detail', {
    params: { campus: f.campus, quiz_link: quizPath.split('/').pop()! },
  });
  const quiz = (await response.json()).message.data;
  expect(quiz.questions.length).toBe(1);
  expect(quiz.questions[0]).not.toHaveProperty('correct_options');
  await student.page.getByRole('radio', { name: 'Two quarters', exact: true }).check();
  await student.page.getByRole('button', { name: 'Save answers', exact: true }).click();
  await expect(
    student.page.getByText('Answers saved. Continue when you’re ready.', { exact: true }),
  ).toBeVisible();
  await student.page.reload();
  await expect(
    student.page.getByRole('radio', { name: 'Two quarters', exact: true }),
  ).toBeChecked();
  await student.page.getByRole('button', { name: 'Submit quiz', exact: true }).click();
  await expect(student.page.getByText(/5.*\/.*5.*Passed/)).toBeVisible();
  await expect(student.page.getByRole('button', { name: 'Start attempt' })).toHaveCount(0);
  await student.page.goto(coursePath);
  // Native Learning completes the quiz's lesson when its required quiz passes.
  await expect(student.page.getByText('50% complete', { exact: true })).toBeVisible();
  await student.page.getByRole('button', { name: 'More practice', exact: true }).click();
  await student.page.getByRole('button', { name: 'Mark lesson complete' }).click();
  await expect(student.page.getByText('100% complete', { exact: true })).toBeVisible();
  await student.page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await login(student.page, 'student');
  await student.page.goto(coursePath);
  await expect(student.page.getByText('100% complete', { exact: true })).toBeVisible();
  await expect(
    student.page.getByRole('progressbar', { name: 'Course completion' }),
  ).toHaveAttribute('aria-valuenow', '100');
  await expect(student.page.locator('.progress-track span')).toHaveCSS(
    'background-color',
    'rgb(22, 118, 104)',
  );
  await student.page.screenshot({
    path: 'docs/testing/evidence/learning-sequence-browser.png',
    fullPage: true,
  });
  await student.context.close();
});

test('guardian switches children on mobile and an open page clears when access is revoked', async ({
  page,
  browser,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page, 'guardian');
  await page.goto('/daymark/portal');
  const child = page.getByRole('combobox', { name: 'Student', exact: true });
  await child.selectOption(f.students[0]);
  await expect(
    page.getByRole('heading', { name: 'Ayesha Ali’s school day.', exact: true }),
  ).toBeVisible();
  await expect(page.locator('.finance-summary')).toContainText('2,000');
  await child.selectOption(f.students[1]);
  await expect(
    page.getByRole('heading', { name: 'Hamza Ahmed’s school day.', exact: true }),
  ).toBeVisible();
  await expect(page.locator('.finance-summary')).toContainText('7,000');
  await expect(page.getByText('Payment received', { exact: false })).toHaveCount(0);
  await child.selectOption(f.students[0]);
  await expect(
    page.getByRole('heading', { name: 'Ayesha Ali’s school day.', exact: true }),
  ).toBeVisible();
  await expect(page.locator('.finance-summary')).toContainText('2,000');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
  await child.focus();
  await page.keyboard.press('Shift+Tab');
  expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe('BODY');
  await page.screenshot({
    path: 'docs/testing/evidence/guardian-mobile-browser.png',
    fullPage: true,
  });
  const owner = await separate(browser, 'owner');
  const boot = await owner.page.request.get('/api/method/daymark.api.v1.session.bootstrap');
  const csrf = (await boot.json()).message.data.csrf_token;
  const revoked = await owner.page.request.post(
    '/api/method/daymark.api.v1.identity.student_link',
    {
      headers: { 'X-Frappe-CSRF-Token': csrf },
      data: {
        payload: {
          campus: f.campus,
          idempotency_key: randomUUID(),
          student: f.students[0],
          user: f.accounts.guardian.user,
          kind: 'Guardian',
          guardian: f.guardian_record,
          verified: false,
          reason: 'Verified synthetic guardian relationship revocation',
        },
      },
    },
  );
  expect(revoked.status()).toBe(200);
  await page.bringToFront();
  await page.evaluate(() => window.dispatchEvent(new Event('focus')));
  await expect(page.getByLabel('Email or username')).toBeVisible();
  await expect(page.getByText('Ayesha Ali', { exact: false })).toHaveCount(0);
  await login(page, 'guardian');
  await page.goto('/daymark/portal');
  await expect(
    page.getByRole('combobox', { name: 'Student', exact: true }).getByRole('option'),
  ).toHaveCount(1);
  await expect(
    page.getByRole('heading', { name: 'Hamza Ahmed’s school day.', exact: true }),
  ).toBeVisible();
  const denied = await page.request.get('/api/method/daymark.api.v1.portals.dashboard', {
    params: { campus: f.campus, student: f.students[0] },
  });
  expect(denied.status()).toBe(404);
  await owner.context.close();
});
