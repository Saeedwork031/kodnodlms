# SOP 13 — Payroll — test cases

- **Scope/fixture:** 30,000 monthly basic; 10% deposit capped at 30,000; finalized attendance, validated leave, advance and transport rows.
- **Actors:** HR previews; independent Principal/Owner approves; authorized finance posts payment.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP13-001

- **Test ID:** SOP13-001.
- **Requirement:** Reconcile a preview to approved contracts, finalized staff attendance, validated leave, advance recovery, and staff transport. Show exceptions for missing prerequisites.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR previews; independent Principal/Owner approves; authorized finance posts payment. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** 30,000 monthly basic; 10% deposit capped at 30,000; finalized attendance, validated leave, advance and transport rows. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/payroll · /payroll, /payroll/:run, /payslips`. Reconcile a preview to approved contracts, finalized staff attendance, validated leave, advance recovery, and staff transport. Show exceptions for missing prerequisites. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP13-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_missing_finalization_negative_net_and_scope](../../daymark/tests/test_payroll.py#L542), [test_advance_recovery_adjustment_and_ledger_reconciliation](../../daymark/tests/test_payroll.py#L287), [test_effective_fares_preserve_invoice_and_native_payroll_history](../../daymark/tests/test_transport.py#L344) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](payroll-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP13-002

- **Test ID:** SOP13-002.
- **Requirement:** With the explicit fixture policy, deduct PKR 3,000 for each of ten months against a PKR 30,000 deposit cap; deduct zero in month eleven, and reconcile the PKR 30,000 liability.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR previews; independent Principal/Owner approves; authorized finance posts payment. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** 30,000 monthly basic; 10% deposit capped at 30,000; finalized attendance, validated leave, advance and transport rows. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/payroll · /payroll, /payroll/:run, /payslips`. With the explicit fixture policy, deduct PKR 3,000 for each of ten months against a PKR 30,000 deposit cap; deduct zero in month eleven, and reconcile the PKR 30,000 liability. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP13-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_deposit_ten_native_payrolls_then_zero_and_liability](../../daymark/tests/test_payroll.py#L208) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](payroll-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP13-003

- **Test ID:** SOP13-003.
- **Requirement:** Require principal approval before disbursement; reject unauthorized approval and duplicate payroll for one employee/period. A retry cannot produce a second payslip, payment, or journal effect.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR previews; independent Principal/Owner approves; authorized finance posts payment. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** 30,000 monthly basic; 10% deposit capped at 30,000; finalized attendance, validated leave, advance and transport rows. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/payroll · /payroll, /payroll/:run, /payslips`. Require principal approval before disbursement; reject unauthorized approval and duplicate payroll for one employee/period. A retry cannot produce a second payslip, payment, or journal effect. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP13-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_approval_payment_retry_reversal_and_scoped_payslip](../../daymark/tests/test_payroll.py#L232), [test_native_failure_rolls_back_slips_journals_and_period_close](../../daymark/tests/test_payroll.py#L348) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](payroll-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP13-004

- **Test ID:** SOP13-004.
- **Requirement:** Test joins, exits, unpaid leave, salary revisions, capped deductions, negative-net-pay handling, and rounding. Verify an approved reversal/adjustment preserves the original payroll history and balanced accounts.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** HR previews; independent Principal/Owner approves; authorized finance posts payment. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** 30,000 monthly basic; 10% deposit capped at 30,000; finalized attendance, validated leave, advance and transport rows. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/payroll · /payroll, /payroll/:run, /payslips`. Test joins, exits, unpaid leave, salary revisions, capped deductions, negative-net-pay handling, and rounding. Verify an approved reversal/adjustment preserves the original payroll history and balanced accounts. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP13-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_hourly_unpaid_and_midmonth_contract_proration](../../daymark/tests/test_payroll.py#L369), [test_join_exit_proration_uses_native_employee_boundaries](../../daymark/tests/test_payroll.py#L416), [test_advance_recovery_adjustment_and_ledger_reconciliation](../../daymark/tests/test_payroll.py#L287), [test_missing_finalization_negative_net_and_scope](../../daymark/tests/test_payroll.py#L542), [test_exited_employee_deposit_return_is_independent_bounded_balanced_and_reversible](../../daymark/tests/test_payroll.py#L576) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](payroll-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
