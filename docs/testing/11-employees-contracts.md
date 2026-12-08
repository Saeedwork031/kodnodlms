# SOP11 Employees and contracts — test cases

- **Scope/fixture:** Synthetic employee joined January 1, 30,000 basic salary, probation and a future contract revision.
- **Actors:** HR proposes; independent Principal/Owner approves; Teacher is denied personnel details.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP11-001

- **Test ID:** SOP11-001.
- **Requirement:** Create a contract, probation period, confirmation, and salary revision with effective dates; retain the prior contract/salary history and reject incompatible overlaps.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR proposes; independent Principal/Owner approves; Teacher is denied personnel details. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic employee joined January 1, 30,000 basic salary, probation and a future contract revision. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/employees · /employees, /employees/:employee`. Create a contract, probation period, confirmation, and salary revision with effective dates; retain the prior contract/salary history and reject incompatible overlaps. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP11-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_contract_history_approvals_and_private_fields](../../daymark/tests/test_people.py#L233) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP11-002

- **Test ID:** SOP11-002.
- **Requirement:** Run fixture midmonth joining/leaving and a salary revision through payroll preview; expected prorated amounts follow the approved policy and are explained line by line.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR proposes; independent Principal/Owner approves; Teacher is denied personnel details. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic employee joined January 1, 30,000 basic salary, probation and a future contract revision. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/employees · /employees, /employees/:employee`. Run fixture midmonth joining/leaving and a salary revision through payroll preview; expected prorated amounts follow the approved policy and are explained line by line. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP11-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_hourly_unpaid_and_midmonth_contract_proration](../../daymark/tests/test_payroll.py#L369), [test_join_exit_proration_uses_native_employee_boundaries](../../daymark/tests/test_payroll.py#L416) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP11-003

- **Test ID:** SOP11-003.
- **Requirement:** Deny teachers, guardians, students, and unauthorized campus users access to private HR files and salary fields, including direct document and download requests.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR proposes; independent Principal/Owner approves; Teacher is denied personnel details. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic employee joined January 1, 30,000 basic salary, probation and a future contract revision. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/employees · /employees, /employees/:employee`. Deny teachers, guardians, students, and unauthorized campus users access to private HR files and salary fields, including direct document and download requests. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP11-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_contract_history_approvals_and_private_fields](../../daymark/tests/test_people.py#L233), [test_personnel_files_are_available_to_hr_and_not_employee_classroom_role](../../daymark/tests/test_private_documents.py#L197) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP11-004

- **Test ID:** SOP11-004.
- **Requirement:** End employment and revoke applicable access/assignments while preserving payslips and history. Test invalid dates, unauthorized approvals, and repeated contract commands.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR proposes; independent Principal/Owner approves; Teacher is denied personnel details. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic employee joined January 1, 30,000 basic salary, probation and a future contract revision. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/employees · /employees, /employees/:employee`. End employment and revoke applicable access/assignments while preserving payslips and history. Test invalid dates, unauthorized approvals, and repeated contract commands. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP11-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_missing_days_employment_exit_and_synchronous_revocation](../../daymark/tests/test_people.py#L442), [test_future_exit_enforced_without_scheduler](../../daymark/tests/test_people.py#L522), [test_contract_history_approvals_and_private_fields](../../daymark/tests/test_people.py#L233) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
