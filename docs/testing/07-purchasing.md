# SOP07 Purchasing — test cases

- **Scope/fixture:** Ten synthetic packs and one scoped supplier, approved urgent-purchase policy and no tax.
- **Actors:** Procurement requests; independent Owner/Principal approves; Accountant pays.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP07-001

- **Test ID:** SOP07-001.
- **Requirement:** Run request → approval → order → partial receipt → vendor invoice → payment. Show the correct ordered, received, returned, invoiced, and remaining quantities at each stage.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Procurement requests; independent Owner/Principal approves; Accountant pays. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Ten synthetic packs and one scoped supplier, approved urgent-purchase policy and no tax. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/purchasing`, `frontend/src/features/purchasing`. Run request → approval → order → partial receipt → vendor invoice → payment. Show the correct ordered, received, returned, invoiced, and remaining quantities at each stage. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP07-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_partial_receipt_over_receipt_billing_and_duplicate_supplier_number](../../daymark/tests/test_commerce.py#L215), [test_purchase_ten_sets_return_one_bill_nine_and_pay_once](../../daymark/tests/test_commerce.py#L148) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP07-002

- **Test ID:** SOP07-002.
- **Requirement:** Receive ten sets and return one before invoicing; invoice nine net eligible sets at the fixture price and reconcile the component stock and supplier payable.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Procurement requests; independent Owner/Principal approves; Accountant pays. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Ten synthetic packs and one scoped supplier, approved urgent-purchase policy and no tax. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/purchasing`, `frontend/src/features/purchasing`. Receive ten sets and return one before invoicing; invoice nine net eligible sets at the fixture price and reconcile the component stock and supplier payable. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP07-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_purchase_ten_sets_return_one_bill_nine_and_pay_once](../../daymark/tests/test_commerce.py#L148) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP07-003

- **Test ID:** SOP07-003.
- **Requirement:** Reject over-receipt/over-billing outside approved tolerances, duplicate supplier invoice numbers in scope, unauthorized approval, and invalid company/warehouse links.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Procurement requests; independent Owner/Principal approves; Accountant pays. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Ten synthetic packs and one scoped supplier, approved urgent-purchase policy and no tax. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/purchasing`, `frontend/src/features/purchasing`. Reject over-receipt/over-billing outside approved tolerances, duplicate supplier invoice numbers in scope, unauthorized approval, and invalid company/warehouse links. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP07-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_partial_receipt_over_receipt_billing_and_duplicate_supplier_number](../../daymark/tests/test_commerce.py#L215), [test_request_permissions_urgent_policy_and_failed_post_are_atomic](../../daymark/tests/test_commerce.py#L261) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP07-004

- **Test ID:** SOP07-004.
- **Requirement:** Execute the configured urgent-purchase exception and record its approver/reason. Retry receipt/payment commands, simulate a failed posting, and verify atomicity and traceable reversals.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Procurement requests; independent Owner/Principal approves; Accountant pays. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Ten synthetic packs and one scoped supplier, approved urgent-purchase policy and no tax. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/purchasing`, `frontend/src/features/purchasing`. Execute the configured urgent-purchase exception and record its approver/reason. Retry receipt/payment commands, simulate a failed posting, and verify atomicity and traceable reversals. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP07-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_request_permissions_urgent_policy_and_failed_post_are_atomic](../../daymark/tests/test_commerce.py#L261), [test_urgent_policy_limit_independent_approval_and_native_order_retry](../../daymark/tests/test_commerce.py#L502), [test_changed_urgent_policy_invalidates_pending_review](../../daymark/tests/test_commerce.py#L556), [test_changed_urgent_policy_invalidates_pending_review](../../daymark/tests/test_commerce.py#L556), [test_request_permissions_urgent_policy_and_failed_post_are_atomic](../../daymark/tests/test_commerce.py#L261) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](commerce-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
