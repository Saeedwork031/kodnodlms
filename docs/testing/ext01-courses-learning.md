# EXT01 Courses and learning — test cases

- **Scope/fixture:** One chapter/two sequential lessons, published course, one verified learner among the eight class students.
- **Actors:** Assigned Teacher authors; verified enrolled Student learns.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT01-001

- **Test ID:** EXT01-001.
- **Requirement:** Enroll a class and synchronize it to course enrollment; repeated synchronization creates one mapping per eligible learner/course and preserves progress.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher authors; verified enrolled Student learns. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One chapter/two sequential lessons, published course, one verified learner among the eight class students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/courses · /learning, /learning/:course`. Enroll a class and synchronize it to course enrollment; repeated synchronization creates one mapping per eligible learner/course and preserves progress. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT01-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_sync_uses_native_enrollment_and_retries_preserve_progress](../../daymark/tests/test_courses.py#L114) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT01-002

- **Test ID:** EXT01-002.
- **Requirement:** Publish lessons and complete the configured learning sequence; progress persists after sign-out and reconciles with the underlying Learning records.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher authors; verified enrolled Student learns. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One chapter/two sequential lessons, published course, one verified learner among the eight class students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/courses · /learning, /learning/:course`. Publish lessons and complete the configured learning sequence; progress persists after sign-out and reconciles with the underlying Learning records. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT01-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_sync_uses_native_enrollment_and_retries_preserve_progress](../../daymark/tests/test_courses.py#L114), [test_native_scoring_retry_and_learning_completion](../../daymark/tests/test_quizzes.py#L140) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT01-003

- **Test ID:** EXT01-003.
- **Requirement:** Deny unpublished/unassigned course access through pages, direct APIs, resource downloads, and guessed IDs. Verify teacher edit rights are limited to assigned content.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher authors; verified enrolled Student learns. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One chapter/two sequential lessons, published course, one verified learner among the eight class students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/courses · /learning, /learning/:course`. Deny unpublished/unassigned course access through pages, direct APIs, resource downloads, and guessed IDs. Verify teacher edit rights are limited to assigned content. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT01-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_unpublished_locked_and_foreign_lessons_are_denied](../../daymark/tests/test_courses.py#L142), [test_published_course_outline_is_frozen_and_teacher_is_scoped](../../daymark/tests/test_courses.py#L174) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT01-004

- **Test ID:** EXT01-004.
- **Requirement:** Transfer/withdraw a learner and retry a failed integration job; future access follows effective enrollment policy while completed history remains traceable.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher authors; verified enrolled Student learns. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One chapter/two sequential lessons, published course, one verified learner among the eight class students. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/courses · /learning, /learning/:course`. Transfer/withdraw a learner and retry a failed integration job; future access follows effective enrollment policy while completed history remains traceable. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT01-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_withdrawal_removes_access_without_deleting_progress](../../daymark/tests/test_courses.py#L159), [test_sync_uses_native_enrollment_and_retries_preserve_progress](../../daymark/tests/test_courses.py#L114) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Enrollment synchronization is an explicit idempotent command; retries use the same key. No automatic external enrollment provider is enabled.
