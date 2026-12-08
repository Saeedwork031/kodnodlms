# SOP08 Sales — test cases

- **Scope/fixture:** Stocked component pack, scoped student payer, return credit 3,500 and separate tuition invoice 4,600.
- **Actors:** Cashier/Inventory sells; Owner/Principal/Accountant returns and allocates.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP08-001

- **Test ID:** SOP08-001.
- **Requirement:** Sell a book and a pack with linked delivery and invoice; each stock movement occurs once, including when delivery and invoicing happen separately.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier/Inventory sells; Owner/Principal/Accountant returns and allocates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Stocked component pack, scoped student payer, return credit 3,500 and separate tuition invoice 4,600. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/sales`, `frontend/src/features/sales`. Sell a book and a pack with linked delivery and invoice; each stock movement occurs once, including when delivery and invoicing happen separately. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP08-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_separate_delivery_and_invoice_snapshot_and_insufficient_stock](../../daymark/tests/test_commerce.py#L401), [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP08-002

- **Test ID:** SOP08-002.
- **Requirement:** Return one component; reconcile stock, credit note, student balance, and accounting without reversing unrelated items.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier/Inventory sells; Owner/Principal/Accountant returns and allocates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Stocked component pack, scoped student payer, return credit 3,500 and separate tuition invoice 4,600. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/sales`, `frontend/src/features/sales`. Return one component; reconcile stock, credit note, student balance, and accounting without reversing unrelated items. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP08-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318), [test_return_and_credit_deny_foreign_student_and_wrong_source](../../daymark/tests/test_commerce.py#L440) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP08-003

- **Test ID:** SOP08-003.
- **Requirement:** Allocate PKR 3,500 available credit against a PKR 4,600 fee: exactly PKR 1,100 remains due, and the cash-collection report does not increase by PKR 3,500.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier/Inventory sells; Owner/Principal/Accountant returns and allocates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Stocked component pack, scoped student payer, return credit 3,500 and separate tuition invoice 4,600. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/sales`, `frontend/src/features/sales`. Allocate PKR 3,500 available credit against a PKR 4,600 fee: exactly PKR 1,100 remains due, and the cash-collection report does not increase by PKR 3,500. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP08-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP08-004

- **Test ID:** SOP08-004.
- **Requirement:** Reject duplicate/over-applied credits, unauthorized refunds, excess returns, and cross-student allocations. Retry the same sale/return and test concurrent use of one credit balance.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Cashier/Inventory sells; Owner/Principal/Accountant returns and allocates. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Stocked component pack, scoped student payer, return credit 3,500 and separate tuition invoice 4,600. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/sales`, `frontend/src/features/sales`. Reject duplicate/over-applied credits, unauthorized refunds, excess returns, and cross-student allocations. Retry the same sale/return and test concurrent use of one credit balance. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP08-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_return_and_credit_deny_foreign_student_and_wrong_source](../../daymark/tests/test_commerce.py#L440), [test_credit_refund_consumes_only_available_credit_and_cannot_cross_student](../../daymark/tests/test_accounting.py#L350) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Parallel credit consumption evidence is recorded separately in concurrency.json.
