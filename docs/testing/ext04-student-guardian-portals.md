# EXT04 Student and guardian portals — test cases

- **Scope/fixture:** Two children with separate payers and 2,000/7,000 balances; private homework file and released/unreleased results.
- **Actors:** Verified Guardian switches linked children; Student reads own records.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT04-001

- **Test ID:** EXT04-001.
- **Requirement:** Sign in as a guardian with two verified children; switching children shows each child's authorized courses, attendance, dues, receipts, and released results.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Verified Guardian switches linked children; Student reads own records. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two children with separate payers and 2,000/7,000 balances; private homework file and released/unreleased results. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/portals · /portal`. Sign in as a guardian with two verified children; switching children shows each child's authorized courses, attendance, dues, receipts, and released results. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT04-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_verified_siblings_have_separate_real_balances](../../daymark/tests/test_portals.py#L61), [test_results_are_private_until_independent_release_and_native_records_reconcile](../../daymark/tests/test_assessments.py#L231) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT04-002

- **Test ID:** EXT04-002.
- **Requirement:** Guess another child/student's IDs in every relevant API, attachment, print, and export route; return no private data, including from cached responses.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Verified Guardian switches linked children; Student reads own records. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two children with separate payers and 2,000/7,000 balances; private homework file and released/unreleased results. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/portals · /portal`. Guess another child/student's IDs in every relevant API, attachment, print, and export route; return no private data, including from cached responses. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT04-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_guessed_child_and_foreign_campus_are_denied](../../daymark/tests/test_portals.py#L95), [test_private_image_reencoded_and_download_permission_revoked_with_enrollment](../../daymark/tests/test_assignments.py#L212), [test_private_images_are_sanitized_and_denied_after_scope_revocation](../../daymark/tests/test_private_documents.py#L154) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** 710 HTTP matrix checks and targeted native cases cover named attack paths; this is not an exhaustive proof over every possible API/field combination.

## EXT04-003

- **Test ID:** EXT04-003.
- **Requirement:** Remove a guardian relationship or withdraw a student; access changes take effect in the server and active frontend session according to the effective policy.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Verified Guardian switches linked children; Student reads own records. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two children with separate payers and 2,000/7,000 balances; private homework file and released/unreleased results. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/portals · /portal`. Remove a guardian relationship or withdraw a student; access changes take effect in the server and active frontend session according to the effective policy. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT04-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_relationship_revocation_takes_effect_immediately](../../daymark/tests/test_portals.py#L102), [test_withdrawal_removes_access_without_deleting_progress](../../daymark/tests/test_courses.py#L159) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT04-004

- **Test ID:** EXT04-004.
- **Requirement:** Verify mobile navigation, keyboard access, loading/empty states, failed requests, and session expiry. No unpublished grades or staff-only finance/HR fields appear.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Verified Guardian switches linked children; Student reads own records. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Two children with separate payers and 2,000/7,000 balances; private homework file and released/unreleased results. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/portals · /portal`. Verify mobile navigation, keyboard access, loading/empty states, failed requests, and session expiry. No unpublished grades or staff-only finance/HR fields appear. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT04-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_guessed_child_and_foreign_campus_are_denied](../../daymark/tests/test_portals.py#L95), [test_foreign_teacher_and_cross_student_portal_read_are_denied](../../daymark/tests/test_assessments.py#L351) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Mobile overflow and keyboard smoke checks exist; complete assistive-technology and five-person usability studies are NOT RUN.
