# SOP06 Study packs — test cases

- **Scope/fixture:** Pack: one Book A at 3,500, one Book B at 500, two notebooks at 300 each; component costs 2,000/300/200.
- **Actors:** Inventory/Procurement and independent Owner/Principal reviewer.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP06-001

- **Test ID:** SOP06-001.
- **Requirement:** Use a fixture pack containing one Book A, one Book B, and two notebooks. Receive ten sets: add 10 A, 10 B, and 20 notebooks; return one complete set: retain 9 A, 9 B, and 18 notebooks.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory/Procurement and independent Owner/Principal reviewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Pack: one Book A at 3,500, one Book B at 500, two notebooks at 300 each; component costs 2,000/300/200. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/study-packs`, `frontend/src/features/study_packs`. Use a fixture pack containing one Book A, one Book B, and two notebooks. Receive ten sets: add 10 A, 10 B, and 20 notebooks; return one complete set: retain 9 A, 9 B, and 18 notebooks. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP06-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_purchase_ten_sets_return_one_bill_nine_and_pay_once](../../daymark/tests/test_commerce.py#L148) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP06-002

- **Test ID:** SOP06-002.
- **Requirement:** Sell one pack; deduct the correct components once and reconcile selling price, component costs, and valuation without also maintaining a second contradictory pack-stock balance.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory/Procurement and independent Owner/Principal reviewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Pack: one Book A at 3,500, one Book B at 500, two notebooks at 300 each; component costs 2,000/300/200. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/study-packs`, `frontend/src/features/study_packs`. Sell one pack; deduct the correct components once and reconcile selling price, component costs, and valuation without also maintaining a second contradictory pack-stock balance. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP06-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318), [test_pack_version_preserves_component_allocations_and_no_pack_stock](../../daymark/tests/test_inventory.py#L313) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP06-003

- **Test ID:** SOP06-003.
- **Requirement:** Return one Book A from a sold pack; only Book A returns to stock and only its approved allocated value becomes credit. Reject an excess return or wrong transaction reference.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory/Procurement and independent Owner/Principal reviewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Pack: one Book A at 3,500, one Book B at 500, two notebooks at 300 each; component costs 2,000/300/200. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/study-packs`, `frontend/src/features/study_packs`. Return one Book A from a sold pack; only Book A returns to stock and only its approved allocated value becomes credit. Reject an excess return or wrong transaction reference. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP06-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318), [test_return_and_credit_deny_foreign_student_and_wrong_source](../../daymark/tests/test_commerce.py#L440) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP06-004

- **Test ID:** SOP06-004.
- **Requirement:** Change pack composition for future transactions; older receipts, deliveries, and returns retain their original component snapshot. Test insufficient component stock and retry safety.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Inventory/Procurement and independent Owner/Principal reviewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Pack: one Book A at 3,500, one Book B at 500, two notebooks at 300 each; component costs 2,000/300/200. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/study-packs`, `frontend/src/features/study_packs`. Change pack composition for future transactions; older receipts, deliveries, and returns retain their original component snapshot. Test insufficient component stock and retry safety. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP06-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pack_version_preserves_component_allocations_and_no_pack_stock](../../daymark/tests/test_inventory.py#L313), [test_separate_delivery_and_invoice_snapshot_and_insufficient_stock](../../daymark/tests/test_commerce.py#L401) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
