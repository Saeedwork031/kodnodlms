# SOP05 Inventory — test cases

- **Scope/fixture:** Two campus warehouses in one company; 10 Book A, 10 Book B, 20 notebooks, Nos units and moving-average valuation.
- **Actors:** Inventory officer moves/counts; Owner/Principal/Accountant approves; price authority covers the company.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP05-001

- **Test ID:** SOP05-001.
- **Requirement:** Receive, issue, transfer, and count stock in two campus warehouses; quantities and valuation reconcile to their stock ledger entries and approved adjustments.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory officer moves/counts; Owner/Principal/Accountant approves; price authority covers the company. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two campus warehouses in one company; 10 Book A, 10 Book B, 20 notebooks, Nos units and moving-average valuation. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/inventory`, `frontend/src/features/inventory`. Receive, issue, transfer, and count stock in two campus warehouses; quantities and valuation reconcile to their stock ledger entries and approved adjustments. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP05-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_receipt_issue_and_native_ledgers_reconcile](../../daymark/tests/test_inventory.py#L134), [test_transfer_preserves_company_stock_and_denies_foreign_campus](../../daymark/tests/test_inventory.py#L165), [test_monthly_count_requires_independent_approval_and_retries_once](../../daymark/tests/test_inventory.py#L216) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Monthly count UI is bounded to a complete catalog of at most 500 items; serial/batch and cross-company stock are disabled.

## SOP05-002

- **Test ID:** SOP05-002.
- **Requirement:** Invoice tuition or an activity fee; no warehouse balance or stock ledger entry changes.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory officer moves/counts; Owner/Principal/Accountant approves; price authority covers the company. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two campus warehouses in one company; 10 Book A, 10 Book B, 20 notebooks, Nos units and moving-average valuation. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/inventory`, `frontend/src/features/inventory`. Invoice tuition or an activity fee; no warehouse balance or stock ledger entry changes. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP05-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_5000_invoice_3000_receipt_2000_due_balances_ledger](../../daymark/tests/test_finance.py#L68) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP05-003

- **Test ID:** SOP05-003.
- **Requirement:** Reject duplicate item codes within their defined scope, invalid units/quantities, unauthorized price changes, and stock issues exceeding available quantity under the configured no-negative-stock policy.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory officer moves/counts; Owner/Principal/Accountant approves; price authority covers the company. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two campus warehouses in one company; 10 Book A, 10 Book B, 20 notebooks, Nos units and moving-average valuation. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/inventory`, `frontend/src/features/inventory`. Reject duplicate item codes within their defined scope, invalid units/quantities, unauthorized price changes, and stock issues exceeding available quantity under the configured no-negative-stock policy. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP05-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_negative_stock_and_unapproved_prices_are_rejected](../../daymark/tests/test_inventory.py#L192), [test_inventory_officer_can_read_but_cannot_approve_reorder_policy](../../daymark/tests/test_inventory.py#L384), [test_campus_reorder_versions_advise_without_posting_stock](../../daymark/tests/test_inventory.py#L345) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Reorder rules are versioned advice; they do not create purchase orders automatically.

## SOP05-004

- **Test ID:** SOP05-004.
- **Requirement:** Submit a monthly physical count and retry its approved reconciliation; create only one adjustment with an attributable reason and verify cross-campus access denial.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory officer moves/counts; Owner/Principal/Accountant approves; price authority covers the company. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two campus warehouses in one company; 10 Book A, 10 Book B, 20 notebooks, Nos units and moving-average valuation. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/inventory`, `frontend/src/features/inventory`. Submit a monthly physical count and retry its approved reconciliation; create only one adjustment with an attributable reason and verify cross-campus access denial. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP05-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_monthly_count_requires_independent_approval_and_retries_once](../../daymark/tests/test_inventory.py#L216), [test_stock_movement_after_count_requires_rejection_and_recount](../../daymark/tests/test_inventory.py#L254) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
