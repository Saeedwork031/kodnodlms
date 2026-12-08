# SOP12 Time off — test cases

- **Scope/fixture:** Two paid days per configured leave year; eight-hour working days; explicit unpaid/half-day/hourly requests.
- **Actors:** Employee requests; assigned independent manager approves; separate HR validates.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP12-001

- **Test ID:** SOP12-001.
- **Requirement:** Submit paid and unpaid leave through manager approval and HR validation; payroll sees only the validated state. Reject self-approval where separation of duties is required.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Employee requests; assigned independent manager approves; separate HR validates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two paid days per configured leave year; eight-hour working days; explicit unpaid/half-day/hourly requests. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/leave · /leave`. Submit paid and unpaid leave through manager approval and HR validation; payroll sees only the validated state. Reject self-approval where separation of duties is required. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP12-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_two_stage_leave_posts_only_after_hr_validation_and_cancels_once](../../daymark/tests/test_people.py#L268), [test_unpaid_leave_closed_payroll_and_atomic_native_failure](../../daymark/tests/test_people.py#L481) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP12-002

- **Test ID:** SOP12-002.
- **Requirement:** Test half-day/hourly leave, working schedules, holidays, overlapping requests, insufficient balances, and a request spanning the configured leave-year boundary.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Employee requests; assigned independent manager approves; separate HR validates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two paid days per configured leave year; eight-hour working days; explicit unpaid/half-day/hourly requests. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/leave · /leave`. Test half-day/hourly leave, working schedules, holidays, overlapping requests, insufficient balances, and a request spanning the configured leave-year boundary. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP12-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pending_balance_overlap_holidays_and_withdrawal](../../daymark/tests/test_people.py#L292), [test_hourly_leave_native_fraction_and_remaining_attendance](../../daymark/tests/test_people.py#L320) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Overnight work schedules are not enabled. Leave crossing a configured policy/year boundary must be split.

## SOP12-003

- **Test ID:** SOP12-003.
- **Requirement:** Withdraw/reject/cancel a request and reconcile entitlement and payroll effects exactly once; concurrent requests cannot overspend one balance.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Employee requests; assigned independent manager approves; separate HR validates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two paid days per configured leave year; eight-hour working days; explicit unpaid/half-day/hourly requests. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/leave · /leave`. Withdraw/reject/cancel a request and reconcile entitlement and payroll effects exactly once; concurrent requests cannot overspend one balance. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP12-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pending_balance_overlap_holidays_and_withdrawal](../../daymark/tests/test_people.py#L292), [test_two_stage_leave_posts_only_after_hr_validation_and_cancels_once](../../daymark/tests/test_people.py#L268) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Parallel reservation evidence is recorded separately in concurrency.json.

## SOP12-004

- **Test ID:** SOP12-004.
- **Requirement:** Attempt a retroactive change after payroll closes; route it to an audited adjustment instead of silently altering a posted payslip. Verify employee and campus visibility.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Employee requests; assigned independent manager approves; separate HR validates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two paid days per configured leave year; eight-hour working days; explicit unpaid/half-day/hourly requests. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/leave · /leave`. Attempt a retroactive change after payroll closes; route it to an audited adjustment instead of silently altering a posted payslip. Verify employee and campus visibility. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP12-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_unpaid_leave_closed_payroll_and_atomic_native_failure](../../daymark/tests/test_people.py#L481), [test_staff_month_revisions_finalization_reopening_and_student_separation](../../daymark/tests/test_people.py#L365) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
