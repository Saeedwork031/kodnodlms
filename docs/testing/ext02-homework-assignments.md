# EXT02 Homework and assignments — test cases

- **Scope/fixture:** Fractions homework, two submission versions, rubric 6+4 points, explicit late policy, private PNG/JPEG.
- **Actors:** Assigned Teacher publishes/grades; enrolled Student submits.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT02-001

- **Test ID:** EXT02-001.
- **Requirement:** Publish an assignment to one class, submit student work, and return teacher feedback; only eligible students and teachers see the correct records.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher publishes/grades; enrolled Student submits. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fractions homework, two submission versions, rubric 6+4 points, explicit late policy, private PNG/JPEG. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assignments · /homework, /homework/new, /homework/:homework`. Publish an assignment to one class, submit student work, and return teacher feedback; only eligible students and teachers see the correct records. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT02-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_submission_retry_grading_and_learning_progress](../../daymark/tests/test_assignments.py#L150), [test_unpublished_foreign_teacher_and_out_of_range_marks_are_denied](../../daymark/tests/test_assignments.py#L265) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](learning-homework-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT02-002

- **Test ID:** EXT02-002.
- **Requirement:** Submit before, at, and after the due time across timezone boundaries; apply the configured late/resubmission rule without relying on the browser clock.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher publishes/grades; enrolled Student submits. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fractions homework, two submission versions, rubric 6+4 points, explicit late policy, private PNG/JPEG. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assignments · /homework, /homework/new, /homework/:homework`. Submit before, at, and after the due time across timezone boundaries; apply the configured late/resubmission rule without relying on the browser clock. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT02-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_late_policy_uses_server_time_and_rejects_after_cutoff](../../daymark/tests/test_assignments.py#L192), [test_exact_campus_deadline_accepts_before_and_at_but_rejects_after](../../daymark/tests/test_assignments.py#L281) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](learning-homework-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Only the explicit Asia/Karachi pilot timezone is enabled; offset-bearing due-date input is rejected. Other campus timezones/DST require an adapter and fresh acceptance.

## EXT02-003

- **Test ID:** EXT02-003.
- **Requirement:** Upload an allowed attachment, reject prohibited/oversized content, and deny another student's download or submission mutation. Failed upload must not appear as a completed submission.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher publishes/grades; enrolled Student submits. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fractions homework, two submission versions, rubric 6+4 points, explicit late policy, private PNG/JPEG. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assignments · /homework, /homework/new, /homework/:homework`. Upload an allowed attachment, reject prohibited/oversized content, and deny another student's download or submission mutation. Failed upload must not appear as a completed submission. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT02-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_private_image_reencoded_and_download_permission_revoked_with_enrollment](../../daymark/tests/test_assignments.py#L212), [test_unsafe_file_and_forged_grading_are_rejected_without_saved_submission](../../daymark/tests/test_assignments.py#L242), [test_oversized_valid_image_fails_before_creating_submission](../../daymark/tests/test_assignments.py#L313) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](learning-homework-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT02-004

- **Test ID:** EXT02-004.
- **Requirement:** Resubmit and retry a lost response; preserve versions without duplicate attempts, retain feedback history, and show actionable validation/network/conflict states.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher publishes/grades; enrolled Student submits. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Fractions homework, two submission versions, rubric 6+4 points, explicit late policy, private PNG/JPEG. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assignments · /homework, /homework/new, /homework/:homework`. Resubmit and retry a lost response; preserve versions without duplicate attempts, retain feedback history, and show actionable validation/network/conflict states. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT02-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_feedback_history_survives_resubmission_and_stale_grading_is_rejected](../../daymark/tests/test_assignments.py#L172), [test_native_submission_retry_grading_and_learning_progress](../../daymark/tests/test_assignments.py#L150) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](learning-homework-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
