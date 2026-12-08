# SOP 02 Students — test cases

- **Scope/fixture:** Lahore and Multan Grade 7 A; PKR 5,000 invoice; submitted attendance and a released promotion result.
- **Actors:** Owner/Principal/Coordinator; assigned Teacher reads restricted profile.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP02-001

- **Test ID:** SOP02-001.
- **Requirement:** Read a student profile and reconcile its attendance, subjects, documents, invoices, credits, and results against source records; restricted fields remain hidden from unauthorized roles.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal/Coordinator; assigned Teacher reads restricted profile. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Lahore and Multan Grade 7 A; PKR 5,000 invoice; submitted attendance and a released promotion result. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students; /students/:student`. Read a student profile and reconcile its attendance, subjects, documents, invoices, credits, and results against source records; restricted fields remain hidden from unauthorized roles. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP02-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_profile_and_promotion_require_current_released_approved_grade](../../daymark/tests/test_assessments.py#L149), [test_private_images_are_sanitized_and_denied_after_scope_revocation](../../daymark/tests/test_private_documents.py#L154), [test_5000_invoice_3000_receipt_2000_due_balances_ledger](../../daymark/tests/test_finance.py#L68) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP02-002

- **Test ID:** SOP02-002.
- **Requirement:** Transfer a student from Lahore to Multan on an effective date; future roster and billing change, while previous attendance, results, invoices, and receipts remain linked to Lahore.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal/Coordinator; assigned Teacher reads restricted profile. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Lahore and Multan Grade 7 A; PKR 5,000 invoice; submitted attendance and a released promotion result. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students; /students/:student`. Transfer a student from Lahore to Multan on an effective date; future roster and billing change, while previous attendance, results, invoices, and receipts remain linked to Lahore. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP02-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_transfer_keeps_origin_and_effective_rosters](../../daymark/tests/test_students.py#L52), [test_withdrawal_removes_access_without_deleting_progress](../../daymark/tests/test_courses.py#L159) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP02-003

- **Test ID:** SOP02-003.
- **Requirement:** Exit a student; future ineligible recurring charges stop, historical dues remain collectible, and past records remain available to authorized staff. Test a backdated exit with already-posted invoices through the adjustment workflow.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal/Coordinator; assigned Teacher reads restricted profile. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Lahore and Multan Grade 7 A; PKR 5,000 invoice; submitted attendance and a released promotion result. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students; /students/:student`. Exit a student; future ineligible recurring charges stop, historical dues remain collectible, and past records remain available to authorized staff. Test a backdated exit with already-posted invoices through the adjustment workflow. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP02-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_exit_then_readmission_uses_same_student_and_preserves_history](../../daymark/tests/test_students.py#L75), [test_reviewed_backdated_exit_retains_invoice_attendance_and_stops_future_billing](../../daymark/tests/test_exit_adjustments.py#L109), [test_changed_financial_snapshot_requires_new_review_and_rejection_preserves_enrollment](../../daymark/tests/test_exit_adjustments.py#L176) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP02-004

- **Test ID:** SOP02-004.
- **Requirement:** Link two children to one verified guardian, reject an unauthorized child link, and retain promotion/re-enrollment history without duplicating the student identity.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal/Coordinator; assigned Teacher reads restricted profile. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Lahore and Multan Grade 7 A; PKR 5,000 invoice; submitted attendance and a released promotion result. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students; /students/:student`. Link two children to one verified guardian, reject an unauthorized child link, and retain promotion/re-enrollment history without duplicating the student identity. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP02-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_guardian_can_be_reused_for_siblings_without_merging_payers](../../daymark/tests/test_admissions.py#L87), [test_verified_siblings_have_separate_real_balances](../../daymark/tests/test_portals.py#L61), [test_profile_and_promotion_require_current_released_approved_grade](../../daymark/tests/test_assessments.py#L149), [test_exit_then_readmission_uses_same_student_and_preserves_history](../../daymark/tests/test_students.py#L75) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
