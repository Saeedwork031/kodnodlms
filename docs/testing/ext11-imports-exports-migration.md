# EXT 11 Imports, exports and migration — test cases

- **Scope/fixture:** UTF-8 CSV, stable external IDs, two accepted/four rejected roster rows, half-day staff row and 5,000 original-date opening.
- **Actors:** Admissions imports roster; HR imports staff attendance; Accountant requests independently approved openings.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT11-001

- **Test ID:** EXT11-001.
- **Requirement:** Dry-run a class list with valid rows, duplicate external IDs, missing columns, invalid DOBs, and mixed-campus records; show row-level errors before changes are committed.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions imports roster; HR imports staff attendance; Accountant requests independently approved openings. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** UTF-8 CSV, stable external IDs, two accepted/four rejected roster rows, half-day staff row and 5,000 original-date opening. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/imports · /imports, /imports/:batch`. Dry-run a class list with valid rows, duplicate external IDs, missing columns, invalid DOBs, and mixed-campus records; show row-level errors before changes are committed. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT11-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_dry_run_reports_duplicate_invalid_and_foreign_rows_before_mutations](../../daymark/tests/test_imports.py#L77), [test_capacity_change_after_preview_rejects_row_without_partial_admission](../../daymark/tests/test_imports.py#L186) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT11-002

- **Test ID:** EXT11-002.
- **Requirement:** Interrupt and resume an import; retries neither duplicate students/guardians nor lose accepted-row provenance. Reconcile input, accepted, rejected, and skipped counts.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions imports roster; HR imports staff attendance; Accountant requests independently approved openings. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** UTF-8 CSV, stable external IDs, two accepted/four rejected roster rows, half-day staff row and 5,000 original-date opening. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/imports · /imports, /imports/:batch`. Interrupt and resume an import; retries neither duplicate students/guardians nor lose accepted-row provenance. Reconcile input, accepted, rejected, and skipped counts. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT11-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_resumed_chunks_deduplicate_students_guardians_and_preserve_original_dates](../../daymark/tests/test_imports.py#L102), [test_crashed_chunk_rolls_back_only_uncommitted_work_and_access_revocation_pauses](../../daymark/tests/test_imports.py#L139), [test_opening_uncommitted_chunk_rolls_back_and_revoked_creator_pauses](../../daymark/tests/test_operational_imports.py#L246) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** TESTED. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT11-003

- **Test ID:** EXT11-003.
- **Requirement:** Import existing enrollments and approved opening balances; do not recreate admission fees or use direct unbalanced ledger writes. Check original dates and historical links.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions imports roster; HR imports staff attendance; Accountant requests independently approved openings. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** UTF-8 CSV, stable external IDs, two accepted/four rejected roster rows, half-day staff row and 5,000 original-date opening. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/imports · /imports, /imports/:batch`. Import existing enrollments and approved opening balances; do not recreate admission fees or use direct unbalanced ledger writes. Check original dates and historical links. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT11-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_opening_independent_approval_posts_once_and_balances_native_ledger](../../daymark/tests/test_operational_imports.py#L184), [test_opening_approver_is_independent_and_limit_covers_whole_batch](../../daymark/tests/test_operational_imports.py#L228), [test_imported_students_do_not_receive_new_admission_plan_or_document_block](../../daymark/tests/test_private_documents.py#L131) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT11-004

- **Test ID:** EXT11-004.
- **Requirement:** Export authorized records only, protect spreadsheet formula-leading cells, and test file-size/row limits. Migrate a representative prior schema and verify IDs, private-file links, history, and financial totals survive.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Admissions imports roster; HR imports staff attendance; Accountant requests independently approved openings. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** UTF-8 CSV, stable external IDs, two accepted/four rejected roster rows, half-day staff row and 5,000 original-date opening. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/imports · /imports, /imports/:batch`. Export authorized records only, protect spreadsheet formula-leading cells, and test file-size/row limits. Migrate a representative prior schema and verify IDs, private-file links, history, and financial totals survive. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT11-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_cancellation_preserves_accepted_rows_and_export_escapes_formulas](../../daymark/tests/test_imports.py#L170), [test_staff_and_finance_import_rows_remain_separately_authorized](../../daymark/tests/test_operational_imports.py#L283) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/records-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
