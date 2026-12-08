# EXT08 Identity and campus isolation — test cases

- **Scope/fixture:** Separate native sessions, forged IDs, CSRF checks, revoked membership and time-limited operator support grant.
- **Actors:** All 14 product roles across two campuses and two independent sites.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT08-001

- **Test ID:** EXT08-001.
- **Requirement:** Test sign-in, logout, session expiry/revocation, invitation reuse/expiry, recovery, CSRF protection, and authentication throttling; revoked sessions must fail server-side.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** All 14 product roles across two campuses and two independent sites. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native sessions, forged IDs, CSRF checks, revoked membership and time-limited operator support grant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/identity · /access, /accept, /login`. Test sign-in, logout, session expiry/revocation, invitation reuse/expiry, recovery, CSRF protection, and authentication throttling; revoked sessions must fail server-side. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT08-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_one_use_invitation_sets_password_and_membership](../../daymark/tests/test_identity.py#L44), [test_recovery_one_use_expiry_replacement_and_no_secret_audit](../../daymark/tests/test_identity.py#L168), [test_expiry_cross_scope_and_self_escalation_denied](../../daymark/tests/test_identity.py#L86), [test_recovery_one_use_expiry_replacement_and_no_secret_audit](../../daymark/tests/test_identity.py#L168), [test_trusted_owner_recovery_is_idempotent_and_audited_without_secret](../../daymark/tests/test_operator_recovery.py#L32) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Native throttling remained enabled and was observed during large fixture seeding; a dedicated rate-limit pressure test is NOT RUN.

## EXT08-002

- **Test ID:** EXT08-002.
- **Requirement:** Use two independent sites and Lahore/Multan campuses. For every role, test allowed and denied reads, mutations, search, lists, reports, exports, file downloads, realtime channels, background operations, and upstream standard routes.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** All 14 product roles across two campuses and two independent sites. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native sessions, forged IDs, CSRF checks, revoked membership and time-limited operator support grant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/identity · /access, /accept, /login`. Use two independent sites and Lahore/Multan campuses. For every role, test allowed and denied reads, mutations, search, lists, reports, exports, file downloads, realtime channels, background operations, and upstream standard routes. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT08-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_account_item_invoice_access_is_denied_outside_posting](../../daymark/tests/test_finance.py#L154), [test_personnel_files_are_available_to_hr_and_not_employee_classroom_role](../../daymark/tests/test_private_documents.py#L197), [test_support_requires_grant_and_is_readonly_scoped_and_audited](../../daymark/tests/test_lifecycle.py#L172), [test_role_purpose_foreign_selected_record_and_query_injection_are_denied](../../daymark/tests/test_lookups.py#L54) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The matrix covers 14 roles, 11 module entry points, nested finance, native routes, reports/files and copied cookies. An exhaustive field/action matrix and external realtime subscriptions are not claimed; realtime is not enabled.

## EXT08-003

- **Test ID:** EXT08-003.
- **Requirement:** Change IDs, campus parameters, filters, and nested record references directly; deny cross-scope access and mass-assigned privileges. Test revocation while a page remains open.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** All 14 product roles across two campuses and two independent sites. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native sessions, forged IDs, CSRF checks, revoked membership and time-limited operator support grant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/identity · /access, /accept, /login`. Change IDs, campus parameters, filters, and nested record references directly; deny cross-scope access and mass-assigned privileges. Test revocation while a page remains open. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT08-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_owner_can_remove_other_role_but_not_self_or_owner](../../daymark/tests/test_identity.py#L104), [test_relationship_revocation_takes_effect_immediately](../../daymark/tests/test_portals.py#L102), [test_role_purpose_foreign_selected_record_and_query_injection_are_denied](../../daymark/tests/test_lookups.py#L54) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT08-004

- **Test ID:** EXT08-004.
- **Requirement:** Prevent self-escalation and unauthorized support access. Inspect audit events and logs for the correct actor/scope without passwords, tokens, or private file contents.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** All 14 product roles across two campuses and two independent sites. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Separate native sessions, forged IDs, CSRF checks, revoked membership and time-limited operator support grant. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/identity · /access, /accept, /login`. Prevent self-escalation and unauthorized support access. Inspect audit events and logs for the correct actor/scope without passwords, tokens, or private file contents. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT08-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_expiry_cross_scope_and_self_escalation_denied](../../daymark/tests/test_identity.py#L86), [test_support_requires_grant_and_is_readonly_scoped_and_audited](../../daymark/tests/test_lifecycle.py#L172), [test_support_expiry_revocation_and_disabled_identity_are_immediate](../../daymark/tests/test_lifecycle.py#L203), [test_school_accounts_and_non_owner_targets_cannot_use_console_recovery](../../daymark/tests/test_operator_recovery.py#L51) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
