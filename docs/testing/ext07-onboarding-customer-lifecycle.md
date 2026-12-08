# EXT07 Onboarding and customer lifecycle — test cases

- **Scope/fixture:** Fresh independent synthetic site; explicit Trial/Active state, one owner invitation and eight sample students.
- **Actors:** Trusted local Operator provisions; invited Owner configures school.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT07-001

- **Test ID:** EXT07-001.
- **Requirement:** Resume onboarding after reload/interruption and complete campus setup → eight sample students → first attendance. Show the correct role-based next action and persist progress.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator provisions; invited Owner configures school. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fresh independent synthetic site; explicit Trial/Active state, one owner invitation and eight sample students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/setup`. Resume onboarding after reload/interruption and complete campus setup → eight sample students → first attendance. Show the correct role-based next action and persist progress. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT07-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_calendar_identity_uses_complete_campus_id](../../daymark/tests/test_onboarding.py#L13), [test_submit_persists_native_records_and_dashboard](../../daymark/tests/test_attendance.py#L46) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/provisioning-lifecycle.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT07-002

- **Test ID:** EXT07-002.
- **Requirement:** Repeat provisioning/invitation requests after a worker failure; create one school site and one intended invitation per identity, without leaking secrets or enabling self-escalation.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator provisions; invited Owner configures school. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fresh independent synthetic site; explicit Trial/Active state, one owner invitation and eight sample students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/setup`. Repeat provisioning/invitation requests after a worker failure; create one school site and one intended invitation per identity, without leaking secrets or enabling self-escalation. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT07-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_local_operator_authority_idempotency_and_owner_invitation](../../daymark/tests/test_lifecycle.py#L224), [test_one_use_invitation_sets_password_and_membership](../../daymark/tests/test_identity.py#L44), [test_recovery_one_use_expiry_replacement_and_no_secret_audit](../../daymark/tests/test_identity.py#L168), [test_expiry_cross_scope_and_self_escalation_denied](../../daymark/tests/test_identity.py#L86) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/provisioning-lifecycle.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Provisioning resumed after durable checkpoints and replayed after commit; no provisioning process was killed mid-SQL and hosted orchestration is NOT RUN.

## EXT07-003

- **Test ID:** EXT07-003.
- **Requirement:** Verify sample data cannot create production invoices, send external messages, or contaminate real school reports. Existing-student imports must not create admission charges.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator provisions; invited Owner configures school. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fresh independent synthetic site; explicit Trial/Active state, one owner invitation and eight sample students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/setup`. Verify sample data cannot create production invoices, send external messages, or contaminate real school reports. Existing-student imports must not create admission charges. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT07-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_imported_students_do_not_receive_new_admission_plan_or_document_block](../../daymark/tests/test_private_documents.py#L131), [test_existing_student_cannot_acquire_admission_fee_via_client_flag](../../daymark/tests/test_billing.py#L95) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/provisioning-lifecycle.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Sample schools are separate muted sites; demo finance remains explicitly synthetic. No production sample-data promotion workflow is enabled.

## EXT07-004

- **Test ID:** EXT07-004.
- **Requirement:** Activate modules only when their required configuration is complete. Test trial/access-state changes, authorized suspension/restoration, and the configured export policy without deleting school records or mixing SaaS charges with student fees.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator provisions; invited Owner configures school. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fresh independent synthetic site; explicit Trial/Active state, one owner invitation and eight sample students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/setup`. Activate modules only when their required configuration is complete. Test trial/access-state changes, authorized suspension/restoration, and the configured export policy without deleting school records or mixing SaaS charges with student fees. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT07-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_trial_expiry_suspension_export_policy_restore_and_audit](../../daymark/tests/test_lifecycle.py#L85), [test_real_course_activation_prerequisites_retry_disable_and_conflict](../../daymark/tests/test_lifecycle.py#L115), [test_suspended_private_file_denial_and_owner_report_worker_export](../../daymark/tests/test_lifecycle.py#L277) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/provisioning-lifecycle.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
