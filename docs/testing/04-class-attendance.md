# SOP 04 Class attendance — test cases

- **Scope/fixture:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy.
- **Actors:** Assigned Teacher submits; Coordinator corrects; Principal reviews.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP04-001

- **Test ID:** SOP04-001.
- **Requirement:** Open an eight-student Grade 7 A draft: all rows initially show Present, but the dashboard still says attendance is not marked. Submit seven Present and one Absent; show 7 present and 1 absent after reload and a new sign-in.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Open an eight-student Grade 7 A draft: all rows initially show Present, but the dashboard still says attendance is not marked. Submit seven Present and one Absent; show 7 present and 1 absent after reload and a new sign-in. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_submit_persists_native_records_and_dashboard](../../daymark/tests/test_attendance.py#L46) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP04-002

- **Test ID:** SOP04-002.
- **Requirement:** Exercise Late, Absent–excused, and Absent–unexcused; totals follow the configured policy. Daily, period, and exam registers cannot overwrite one another.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Exercise Late, Absent–excused, and Absent–unexcused; totals follow the configured policy. Daily, period, and exam registers cannot overwrite one another. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_exam_register_does_not_overwrite_daily_native_attendance](../../daymark/tests/test_attendance.py#L160), [test_daily_register_cannot_smuggle_a_period_reference](../../daymark/tests/test_attendance.py#L244), [test_unconfigured_percentage_then_exact_approved_credit](../../daymark/tests/test_attendance_policy.py#L44) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP04-003

- **Test ID:** SOP04-003.
- **Requirement:** Deny a teacher writing an unassigned class, another campus, an ineligible student, or an unauthorized date through both UI and direct API calls.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Deny a teacher writing an unassigned class, another campus, an ineligible student, or an unauthorized date through both UI and direct API calls. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_other_campus_and_foreign_student_are_denied](../../daymark/tests/test_attendance.py#L144), [test_assigned_teacher_can_submit_but_cannot_correct](../../daymark/tests/test_attendance.py#L130), [test_forged_exam_slot_is_rejected_before_any_write](../../daymark/tests/test_attendance.py#L211) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP04-004

- **Test ID:** SOP04-004.
- **Requirement:** Double-click, retry after a lost response, and submit concurrently from two sessions; persist one register for its unique scope, return the saved result for the same idempotency key, and reject stale conflicting edits.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Double-click, retry after a lost response, and submit concurrently from two sessions; persist one register for its unique scope, return the saved result for the same idempotency key, and reject stale conflicting edits. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_lost_response_retry_has_one_effect](../../daymark/tests/test_attendance.py#L68), [test_key_reuse_with_changed_input_is_conflict](../../daymark/tests/test_attendance.py#L82), [test_stale_revision_is_conflict](../../daymark/tests/test_attendance.py#L90) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP04-005

- **Test ID:** SOP04-005.
- **Requirement:** Correct a submitted row as coordinator with a reason; preserve before/after values, actor, timestamp, and audit linkage. Deny correction without permission/reason.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Correct a submitted row as coordinator with a reason; preserve before/after values, actor, timestamp, and audit linkage. Deny correction without permission/reason. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-005; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_correction_cancels_only_changed_upstream_row_and_audits](../../daymark/tests/test_attendance.py#L99), [test_assigned_teacher_can_submit_but_cannot_correct](../../daymark/tests/test_attendance.py#L130) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP04-006

- **Test ID:** SOP04-006.
- **Requirement:** Generate monthly reports and reconcile every total to submitted registers across weekends, holidays, transfer dates, and month boundaries. An unsubmitted draft contributes no attendance.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher submits; Coordinator corrects; Principal reviews. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight enrolled Grade 7 A students, Monday–Friday calendar, explicitly approved attendance-credit policy. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/attendance; /attendance/monthly`. Generate monthly reports and reconcile every total to submitted registers across weekends, holidays, transfer dates, and month boundaries. An unsubmitted draft contributes no attendance. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP04-006; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_monthly_report_excludes_drafts_holidays_and_preserves_unmarked](../../daymark/tests/test_attendance.py#L221), [test_unmarked_is_distinct_and_network_attendance_reconciles](../../daymark/tests/test_reporting.py#L121), [test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday](../../daymark/tests/test_reporting.py#L187), [test_new_session_retains_original_calendar_roster_and_report](../../daymark/tests/test_academic_sessions.py#L52), [test_future_version_preserves_report_and_forbids_retroactive_rewrite](../../daymark/tests/test_attendance_policy.py#L73) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
