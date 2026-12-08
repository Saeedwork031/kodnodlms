# EXT03 Assessments and report cards — test cases

- **Scope/fixture:** Practice quiz with one attempt, server deadline, explicit grade boundaries and approved formative-to-official mapping.
- **Actors:** Assigned Teacher marks; independent Principal releases; Student/Guardian sees released cards.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT03-001

- **Test ID:** EXT03-001.
- **Requirement:** Create quizzes/exams with scoring and attempt rules; verify automatic scoring, manual marking, absent status, weighted totals, boundaries, and rounding against fixture calculations.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher marks; independent Principal releases; Student/Guardian sees released cards. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Practice quiz with one attempt, server deadline, explicit grade boundaries and approved formative-to-official mapping. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assessments · /exams, /exams/:exam; released cards in /portal`. Create quizzes/exams with scoring and attempt rules; verify automatic scoring, manual marking, absent status, weighted totals, boundaries, and rounding against fixture calculations. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT03-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_scoring_retry_and_learning_completion](../../daymark/tests/test_quizzes.py#L140), [test_wrong_answer_is_scored_zero_and_does_not_complete_lesson](../../daymark/tests/test_quizzes.py#L221), [test_results_are_private_until_independent_release_and_native_records_reconcile](../../daymark/tests/test_assessments.py#L231) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](exam-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT03-002

- **Test ID:** EXT03-002.
- **Requirement:** Reject extra attempts, expired submissions, unauthorized grading, and answer-key leakage in student responses, page data, and exports.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher marks; independent Principal releases; Student/Guardian sees released cards. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Practice quiz with one attempt, server deadline, explicit grade boundaries and approved formative-to-official mapping. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assessments · /exams, /exams/:exam; released cards in /portal`. Reject extra attempts, expired submissions, unauthorized grading, and answer-key leakage in student responses, page data, and exports. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT03-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_answer_keys_are_absent_and_bank_is_denied_to_students](../../daymark/tests/test_quizzes.py#L163), [test_server_deadline_expires_attempt_without_accepting_late_answers](../../daymark/tests/test_quizzes.py#L182), [test_changed_revision_foreign_questions_and_forged_choices_are_rejected](../../daymark/tests/test_quizzes.py#L201) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](exam-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT03-003

- **Test ID:** EXT03-003.
- **Requirement:** Moderate and approve official marks before release; students/guardians cannot see unreleased results. After release, report cards match the approved source marks and grading policy.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher marks; independent Principal releases; Student/Guardian sees released cards. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Practice quiz with one attempt, server deadline, explicit grade boundaries and approved formative-to-official mapping. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assessments · /exams, /exams/:exam; released cards in /portal`. Moderate and approve official marks before release; students/guardians cannot see unreleased results. After release, report cards match the approved source marks and grading policy. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT03-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_results_are_private_until_independent_release_and_native_records_reconcile](../../daymark/tests/test_assessments.py#L231), [test_missing_attendance_out_of_range_marks_and_self_release_are_rejected](../../daymark/tests/test_assessments.py#L302) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](exam-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT03-004

- **Test ID:** EXT03-004.
- **Requirement:** Synchronize a Learning score twice; create no duplicate official mark and require the defined moderation step. Correct a released result through an audited revision and retain prior versions.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Assigned Teacher marks; independent Principal releases; Student/Guardian sees released cards. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Practice quiz with one attempt, server deadline, explicit grade boundaries and approved formative-to-official mapping. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/assessments · /exams, /exams/:exam; released cards in /portal`. Synchronize a Learning score twice; create no duplicate official mark and require the defined moderation step. Correct a released result through an audited revision and retain prior versions. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT03-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_mapped_learning_score_retains_provenance_and_requires_independent_release](../../daymark/tests/test_assessments.py#L489), [test_correction_amends_native_result_and_preserves_released_snapshot](../../daymark/tests/test_assessments.py#L248), [test_changed_formative_score_blocks_review_and_manual_override_needs_reason](../../daymark/tests/test_assessments.py#L545) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](exam-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
