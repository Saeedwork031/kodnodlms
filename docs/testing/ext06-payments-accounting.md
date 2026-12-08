# EXT 06 — Payments and accounting — test cases

- **Scope/fixture:** No-tax PKR invoice 5,000, cash payment 3,000, due 2,000; approved control accounts and approval limits.
- **Actors:** Cashier collects; Accountant prepares; independent Owner/Principal reviews accounting.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT06-001

- **Test ID:** EXT06-001.
- **Requirement:** Post a PKR 5,000 fee invoice, collect PKR 3,000, and verify one receipt and PKR 2,000 due in every view. For the no-tax fixture, invoice posting debits receivables 5,000 and credits fee income 5,000; payment debits cash/bank 3,000 and credits receivables 3,000.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier collects; Accountant prepares; independent Owner/Principal reviews accounting. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** No-tax PKR invoice 5,000, cash payment 3,000, due 2,000; approved control accounts and approval limits. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees`. Post a PKR 5,000 fee invoice, collect PKR 3,000, and verify one receipt and PKR 2,000 due in every view. For the no-tax fixture, invoice posting debits receivables 5,000 and credits fee income 5,000; payment debits cash/bank 3,000 and credits receivables 3,000. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT06-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_5000_invoice_3000_receipt_2000_due_balances_ledger](../../daymark/tests/test_finance.py#L68), [test_finance_metrics_reconcile_native_receipts_dues_and_balanced_company](../../daymark/tests/test_reporting.py#L68), [test_verified_siblings_have_separate_real_balances](../../daymark/tests/test_portals.py#L61) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT06-002

- **Test ID:** EXT06-002.
- **Requirement:** Retry payment after a lost response, double-submit it, and replay a provider webhook; produce one financial effect. Reject an invalid signature, changed-payload reuse of an idempotency key, and cross-student allocation.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier collects; Accountant prepares; independent Owner/Principal reviews accounting. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** No-tax PKR invoice 5,000, cash payment 3,000, due 2,000; approved control accounts and approval limits. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees`. Retry payment after a lost response, double-submit it, and replay a provider webhook; produce one financial effect. Reject an invalid signature, changed-payload reuse of an idempotency key, and cross-student allocation. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT06-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_payment_retry_creates_one_receipt](../../daymark/tests/test_finance.py#L95), [test_overpayment_and_cross_student_allocation_are_rejected](../../daymark/tests/test_finance.py#L117), [test_key_reuse_with_changed_input_is_conflict](../../daymark/tests/test_attendance.py#L82), [test_rolled_back_financial_attempt_replays_once_without_duplicate_gl](../../daymark/tests/test_transaction_recovery.py#L48) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** BLOCKED (provider part). Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Manual cash/bank idempotency is implemented. No payment-provider adapter, credentials, signature contract or webhook route is enabled; provider-specific replay/signature tests are BLOCKED.

## EXT06-003

- **Test ID:** EXT06-003.
- **Requirement:** Exercise advance payment, partial allocation, credit, refund, cancellation, expense, and reversal. Reconcile subledgers, cash/bank, trial balance, and campus/company totals; debits must equal credits.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier collects; Accountant prepares; independent Owner/Principal reviews accounting. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** No-tax PKR invoice 5,000, cash payment 3,000, due 2,000; approved control accounts and approval limits. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees`. Exercise advance payment, partial allocation, credit, refund, cancellation, expense, and reversal. Reconcile subledgers, cash/bank, trial balance, and campus/company totals; debits must equal credits. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT06-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_advance_partial_allocation_retry_no_new_cash_and_scope](../../daymark/tests/test_accounting.py#L145), [test_advance_refund_reconciles_and_approved_reverse_restores_balance](../../daymark/tests/test_accounting.py#L165), [test_expense_journal_and_reversal_balance_and_remain_independently_approved](../../daymark/tests/test_accounting.py#L235), [test_credit_refund_consumes_only_available_credit_and_cannot_cross_student](../../daymark/tests/test_accounting.py#L350) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT06-004

- **Test ID:** EXT06-004.
- **Requirement:** Enforce closed-period and approval rules; reject unauthorized postings and invalid company/cost-center combinations. A receipt must not be issued as successful when posting failed.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier collects; Accountant prepares; independent Owner/Principal reviews accounting. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** No-tax PKR invoice 5,000, cash payment 3,000, due 2,000; approved control accounts and approval limits. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees`. Enforce closed-period and approval rules; reject unauthorized postings and invalid company/cost-center combinations. A receipt must not be issued as successful when posting failed. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT06-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_closed_period_and_teacher_posting_are_rejected](../../daymark/tests/test_finance.py#L144), [test_invalid_accounts_stale_revision_and_posted_mapping_change_are_denied](../../daymark/tests/test_finance_setup.py#L108), [test_self_approval_limit_expiry_and_closed_period_are_denied](../../daymark/tests/test_accounting.py#L259), [test_exhausted_contention_is_visible_and_leaves_no_posting](../../daymark/tests/test_transaction_recovery.py#L78) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
