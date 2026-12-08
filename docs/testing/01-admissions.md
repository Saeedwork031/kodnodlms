# SOP 01 Admissions — test cases

Document uploads are optional as of the product decision on 2026-12-08, including pending admissions under older policies. Use [the current manual flow](manual-qa.md#sop01) for Add student / Save and enroll and staff approval checks. Historical release reports describe the code tested at their stated date; they are not evidence for this later change.

- **Scope/fixture:** Eight-student Lahore class, existing guardian, optional-image policy and separate imported/new applicant.
- **Actors:** Admissions officer; Owner/Principal approves.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP01-001

- **Test ID:** SOP01-001.
- **Requirement:** Approve one valid application with an existing guardian; create one student, one effective enrollment, and the approved fee-plan assignment. Repeating the same command creates no duplicates.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions officer; Owner/Principal approves. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight-student Lahore class, existing guardian, optional-image policy and separate imported/new applicant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students/admissions`. Approve one valid application with an existing guardian; create one student, one effective enrollment, and the approved fee-plan assignment. Repeating the same command creates no duplicates. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP01-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pending_form_has_seven_day_followup_and_approval_enrolls_once](../../daymark/tests/test_admissions.py#L58), [test_optional_images_preserve_automatic_fee_plan_and_bform_followup](../../daymark/tests/test_private_documents.py#L83) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP01-002

- **Test ID:** SOP01-002.
- **Requirement:** Leave B-Form pending; create one follow-up due seven calendar days after the recorded trigger date, assigned to the responsible person. Completing the document resolves the task; scheduler retries do not duplicate it.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions officer; Owner/Principal approves. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight-student Lahore class, existing guardian, optional-image policy and separate imported/new applicant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students/admissions`. Leave B-Form pending; create one follow-up due seven calendar days after the recorded trigger date, assigned to the responsible person. Completing the document resolves the task; scheduler retries do not duplicate it. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP01-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pending_form_has_seven_day_followup_and_approval_enrolls_once](../../daymark/tests/test_admissions.py#L58), [test_followup_records_received_document_and_audit](../../daymark/tests/test_admissions.py#L155) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP01-003

- **Test ID:** SOP01-003.
- **Requirement:** Reject invalid DOB/date combinations, unavailable sections, unauthorized discounts, and links to another site's guardian. Unapproved discounts must not change invoice amounts.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions officer; Owner/Principal approves. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight-student Lahore class, existing guardian, optional-image policy and separate imported/new applicant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students/admissions`. Reject invalid DOB/date combinations, unavailable sections, unauthorized discounts, and links to another site's guardian. Unapproved discounts must not change invoice amounts. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP01-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_cross_campus_class_and_guardian_are_rejected](../../daymark/tests/test_admissions.py#L121), [test_optional_images_preserve_automatic_fee_plan_and_bform_followup](../../daymark/tests/test_private_documents.py#L83), [test_unconfigured_calendar_security_rule_and_forbidden_waiver_block_posting](../../daymark/tests/test_billing.py#L249) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP01-004

- **Test ID:** SOP01-004.
- **Requirement:** Import an existing student and process a genuine new admission separately; only the eligible new-admission workflow produces the configured one-time charge. Test denied admission and retry after partial failure.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions officer; Owner/Principal approves. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Eight-student Lahore class, existing guardian, optional-image policy and separate imported/new applicant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/students/admissions`. Import an existing student and process a genuine new admission separately; only the eligible new-admission workflow produces the configured one-time charge. Test denied admission and retry after partial failure. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP01-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_existing_import_and_source_id_are_explicit](../../daymark/tests/test_admissions.py#L137), [test_reject_requires_reason_and_does_not_create_student](../../daymark/tests/test_admissions.py#L109), [test_imported_students_do_not_receive_new_admission_plan_or_document_block](../../daymark/tests/test_private_documents.py#L131), [test_new_admission_is_billed_once_and_item_discount_is_respected](../../daymark/tests/test_billing.py#L106) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
