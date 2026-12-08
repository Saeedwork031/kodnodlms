# SOP 15 Transport — test cases

- **Scope/fixture:** Student and employee riders on dated approved route/service/stop, capacity 12, explicit calendar/service-day proration.
- **Actors:** Transport manager assigns; Owner/Principal approves fares; Accountant bills.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP15-001

- **Test ID:** SOP15-001.
- **Requirement:** Assign a student and an employee to approved stops; the student's fare appears once in eligible fee billing and the employee's fare once in payroll deductions.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager assigns; Owner/Principal approves fares; Accountant bills. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Student and employee riders on dated approved route/service/stop, capacity 12, explicit calendar/service-day proration. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/transport · /transport`. Assign a student and an employee to approved stops; the student's fare appears once in eligible fee billing and the employee's fare once in payroll deductions. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP15-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_effective_fares_preserve_invoice_and_native_payroll_history](../../daymark/tests/test_transport.py#L344), [test_combined_fee_batch_owns_one_transport_obligation_and_retries_once](../../daymark/tests/test_transport.py#L690) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP15-002

- **Test ID:** SOP15-002.
- **Requirement:** Change the fare effective November 1; November uses the new rate, and October's posted invoice/payslip retains the old rate.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager assigns; Owner/Principal approves fares; Accountant bills. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Student and employee riders on dated approved route/service/stop, capacity 12, explicit calendar/service-day proration. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/transport · /transport`. Change the fare effective November 1; November uses the new rate, and October's posted invoice/payslip retains the old rate. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP15-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_effective_fares_preserve_invoice_and_native_payroll_history](../../daymark/tests/test_transport.py#L344) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP15-003

- **Test ID:** SOP15-003.
- **Requirement:** Test vehicle capacity, duplicate rider assignment, unavailable vehicle/driver, route/stop eligibility, campus transfer, and start/end-date boundaries. Explicitly apply the approved prorating rule.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager assigns; Owner/Principal approves fares; Accountant bills. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Student and employee riders on dated approved route/service/stop, capacity 12, explicit calendar/service-day proration. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/transport · /transport`. Test vehicle capacity, duplicate rider assignment, unavailable vehicle/driver, route/stop eligibility, campus transfer, and start/end-date boundaries. Explicitly apply the approved prorating rule. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP15-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_capacity_duplicate_foreign_scope_and_unavailable_vehicle](../../daymark/tests/test_transport.py#L390), [test_midmonth_proration_reversal_and_history_guards](../../daymark/tests/test_transport.py#L446), [test_replacement_capacity_atomicity_expiry_and_retained_service_history](../../daymark/tests/test_transport.py#L619) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP15-004

- **Test ID:** SOP15-004.
- **Requirement:** Retry assignment/rate synchronization and verify no duplicate charge or deduction. Deny unauthorized fare approval and preserve the rate/assignment snapshot behind each billed amount.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager assigns; Owner/Principal approves fares; Accountant bills. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Student and employee riders on dated approved route/service/stop, capacity 12, explicit calendar/service-day proration. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/transport · /transport`. Retry assignment/rate synchronization and verify no duplicate charge or deduction. Deny unauthorized fare approval and preserve the rate/assignment snapshot behind each billed amount. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP15-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_service_day_fare_segments_and_frozen_source_details](../../daymark/tests/test_transport.py#L600), [test_foreign_rider_fare_approval_and_atomic_billing_failure](../../daymark/tests/test_transport.py#L553), [test_combined_fee_batch_owns_one_transport_obligation_and_retries_once](../../daymark/tests/test_transport.py#L690) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
