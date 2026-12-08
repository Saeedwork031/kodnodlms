# EXT 09 — Notifications and approvals — test cases

- **Scope/fixture:** Muted external mail, transactional outbox, in-app preferences, verified guardian link and delegated leave manager.
- **Actors:** Committed-event recipients; assigned manager/HR approval reviewers.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT09-001

- **Test ID:** EXT09-001.
- **Requirement:** Generate a B-Form reminder, absence notice, receipt notification, and approval task from committed source events; target only the correct authorized user/guardian.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Committed-event recipients; assigned manager/HR approval reviewers. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Muted external mail, transactional outbox, in-app preferences, verified guardian link and delegated leave manager. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/app/layouts/AppShell.vue · notification panel`. Generate a B-Form reminder, absence notice, receipt notification, and approval task from committed source events; target only the correct authorized user/guardian. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT09-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_pending_form_has_seven_day_followup_and_approval_enrolls_once](../../daymark/tests/test_admissions.py#L58), [test_absence_targets_verified_guardian_once_and_revocation_hides_notice](../../daymark/tests/test_outbox.py#L141), [test_delivery_retry_creates_one_notification](../../daymark/tests/test_outbox.py#L37), [test_leave_reassignment_revokes_previous_approval_and_preserves_audit](../../daymark/tests/test_people.py#L81) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT09-002

- **Test ID:** EXT09-002.
- **Requirement:** Fail a provider request and retry the job; retain the original successful business transaction, expose delivery state, and avoid duplicate provider sends where supported by provider idempotency.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Committed-event recipients; assigned manager/HR approval reviewers. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Muted external mail, transactional outbox, in-app preferences, verified guardian link and delegated leave manager. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/app/layouts/AppShell.vue · notification panel`. Fail a provider request and retry the job; retain the original successful business transaction, expose delivery state, and avoid duplicate provider sends where supported by provider idempotency. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT09-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_failure_rolls_back_notifications_and_keeps_business_event](../../daymark/tests/test_outbox.py#L53), [test_failed_notification_retry_is_scoped_and_health_does_not_claim_unseen_worker](../../daymark/tests/test_reporting.py#L216) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** BLOCKED (provider part). Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Real in-app job failure/recovery is tested. External email/SMS/WhatsApp provider delivery/idempotency is BLOCKED pending the selected adapter and sandbox credentials.

## EXT09-003

- **Test ID:** EXT09-003.
- **Requirement:** Verify verified destinations, configured preferences, role-limited approval actions, expired/reassigned approvals, and links that re-check authorization when opened.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Committed-event recipients; assigned manager/HR approval reviewers. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Muted external mail, transactional outbox, in-app preferences, verified guardian link and delegated leave manager. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/app/layouts/AppShell.vue · notification panel`. Verify verified destinations, configured preferences, role-limited approval actions, expired/reassigned approvals, and links that re-check authorization when opened. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT09-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_preferences_read_state_and_role_revocation_are_enforced](../../daymark/tests/test_outbox.py#L83), [test_revoked_recipient_is_skipped](../../daymark/tests/test_outbox.py#L70), [test_leave_reassignment_revokes_previous_approval_and_preserves_audit](../../daymark/tests/test_people.py#L81), [test_self_approval_limit_expiry_and_closed_period_are_denied](../../daymark/tests/test_accounting.py#L259) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT09-004

- **Test ID:** EXT09-004.
- **Requirement:** Run all demo/automated tests with local sinks or sandbox adapters; assert no real external messages. An unconfigured provider produces a visible unavailable state, not fabricated delivery success.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Committed-event recipients; assigned manager/HR approval reviewers. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Muted external mail, transactional outbox, in-app preferences, verified guardian link and delegated leave manager. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/app/layouts/AppShell.vue · notification panel`. Run all demo/automated tests with local sinks or sandbox adapters; assert no real external messages. An unconfigured provider produces a visible unavailable state, not fabricated delivery success. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT09-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_failure_rolls_back_notifications_and_keeps_business_event](../../daymark/tests/test_outbox.py#L53), [test_delivery_retry_creates_one_notification](../../daymark/tests/test_outbox.py#L37) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/e2e-nine.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Automated sites are muted and use in-app delivery. No configured external provider is presented as delivered.
