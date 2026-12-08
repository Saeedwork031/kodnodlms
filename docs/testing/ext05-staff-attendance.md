# EXT05 Staff attendance — test cases

- **Scope/fixture:** Separate native student/staff attendance; synthetic employee with joins/exits and half-day/hourly leave.
- **Actors:** HR records/finalizes; Principal approves reopening; Employee reads own leave.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT05-001

- **Test ID:** EXT05-001.
- **Requirement:** Enter/import employee attendance and reconcile it to schedules, validated leave, and approved corrections; duplicate imports do not duplicate workdays or hours.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR records/finalizes; Principal approves reopening; Employee reads own leave. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native student/staff attendance; synthetic employee with joins/exits and half-day/hourly leave. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/staff_attendance · /staff-attendance`. Enter/import employee attendance and reconcile it to schedules, validated leave, and approved corrections; duplicate imports do not duplicate workdays or hours. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT05-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_staff_dry_run_rejects_bad_rows_and_retries_without_duplicate_days](../../daymark/tests/test_operational_imports.py#L134), [test_hourly_leave_native_fraction_and_remaining_attendance](../../daymark/tests/test_people.py#L320) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT05-002

- **Test ID:** EXT05-002.
- **Requirement:** Finalize a month and verify payroll consumes the exact approved staff records. Student attendance changes have no payroll effect.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR records/finalizes; Principal approves reopening; Employee reads own leave. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native student/staff attendance; synthetic employee with joins/exits and half-day/hourly leave. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/staff_attendance · /staff-attendance`. Finalize a month and verify payroll consumes the exact approved staff records. Student attendance changes have no payroll effect. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT05-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_staff_month_revisions_finalization_reopening_and_student_separation](../../daymark/tests/test_people.py#L365), [test_missing_finalization_negative_net_and_scope](../../daymark/tests/test_payroll.py#L542) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT05-003

- **Test ID:** EXT05-003.
- **Requirement:** Reject unauthorized edits and edits to a closed period; an approved reopening or adjustment has an actor, reason, changed values, and downstream reconciliation.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR records/finalizes; Principal approves reopening; Employee reads own leave. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native student/staff attendance; synthetic employee with joins/exits and half-day/hourly leave. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/staff_attendance · /staff-attendance`. Reject unauthorized edits and edits to a closed period; an approved reopening or adjustment has an actor, reason, changed values, and downstream reconciliation. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT05-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_staff_month_revisions_finalization_reopening_and_student_separation](../../daymark/tests/test_people.py#L365), [test_staff_closed_month_and_duplicate_workday_cannot_be_imported](../../daymark/tests/test_operational_imports.py#L163) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT05-004

- **Test ID:** EXT05-004.
- **Requirement:** Test joining/leaving boundaries, overnight schedules if enabled, half days, missing days, and imports containing invalid employees or campus assignments.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR records/finalizes; Principal approves reopening; Employee reads own leave. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native student/staff attendance; synthetic employee with joins/exits and half-day/hourly leave. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/staff_attendance · /staff-attendance`. Test joining/leaving boundaries, overnight schedules if enabled, half days, missing days, and imports containing invalid employees or campus assignments. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT05-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_missing_days_employment_exit_and_synchronous_revocation](../../daymark/tests/test_people.py#L442), [test_hourly_leave_native_fraction_and_remaining_attendance](../../daymark/tests/test_people.py#L320), [test_staff_dry_run_rejects_bad_rows_and_retries_without_duplicate_days](../../daymark/tests/test_operational_imports.py#L134) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
