# EXT 10 Dashboards and reporting — test cases

- **Scope/fixture:** Submitted eight-student register, separate 5,000/3,000 native finance transactions, two campus scopes and report worker.
- **Actors:** Principal/Head Office aggregates authorized campuses; other roles receive restricted report families.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT10-001

- **Test ID:** EXT10-001.
- **Requirement:** Compare each dashboard metric to its filtered source rows, including monthly attendance, missed lectures, outstanding fees, actual cash collections, stock valuation, payroll, and transport charges.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Principal/Head Office aggregates authorized campuses; other roles receive restricted report families. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Submitted eight-student register, separate 5,000/3,000 native finance transactions, two campus scopes and report worker. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/; /reports; /reports/:job; /attendance/monthly`. Compare each dashboard metric to its filtered source rows, including monthly attendance, missed lectures, outstanding fees, actual cash collections, stock valuation, payroll, and transport charges. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT10-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_submit_persists_native_records_and_dashboard](../../daymark/tests/test_attendance.py#L46), [test_finance_metrics_reconcile_native_receipts_dues_and_balanced_company](../../daymark/tests/test_reporting.py#L68), [test_unmarked_is_distinct_and_network_attendance_reconciles](../../daymark/tests/test_reporting.py#L121), [test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday](../../daymark/tests/test_reporting.py#L187) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT10-002

- **Test ID:** EXT10-002.
- **Requirement:** Verify head-office authorized totals equal the relevant campus totals, with consistent periods/currency and no duplicate transferred-student or cross-company counting.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Principal/Head Office aggregates authorized campuses; other roles receive restricted report families. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Submitted eight-student register, separate 5,000/3,000 native finance transactions, two campus scopes and report worker. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/; /reports; /reports/:job; /attendance/monthly`. Verify head-office authorized totals equal the relevant campus totals, with consistent periods/currency and no duplicate transferred-student or cross-company counting. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT10-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_finance_metrics_reconcile_native_receipts_dues_and_balanced_company](../../daymark/tests/test_reporting.py#L68), [test_unmarked_is_distinct_and_network_attendance_reconciles](../../daymark/tests/test_reporting.py#L121), [test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday](../../daymark/tests/test_reporting.py#L187) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Network aggregation is scoped within one organization/site. Cross-site aggregation requires explicit authorized exports/read models and is not enabled.

## EXT10-003

- **Test ID:** EXT10-003.
- **Requirement:** Switch campus while a previous request is slow; old data cannot overwrite the new scope. Logout and role changes clear private cached results.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Principal/Head Office aggregates authorized campuses; other roles receive restricted report families. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Submitted eight-student register, separate 5,000/3,000 native finance transactions, two campus scopes and report worker. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/; /reports; /reports/:job; /attendance/monthly`. Switch campus while a previous request is slow; old data cannot overwrite the new scope. Logout and role changes clear private cached results. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT10-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_relationship_revocation_takes_effect_immediately](../../daymark/tests/test_portals.py#L102) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT10-004

- **Test ID:** EXT10-004.
- **Requirement:** Export with filters and reconcile row counts/totals; enforce row/field permissions and distinguish zero, unmarked, pending, and stale/unavailable data in screens and printouts.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Principal/Head Office aggregates authorized campuses; other roles receive restricted report families. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Submitted eight-student register, separate 5,000/3,000 native finance transactions, two campus scopes and report worker. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/; /reports; /reports/:job; /attendance/monthly`. Export with filters and reconcile row counts/totals; enforce row/field permissions and distinguish zero, unmarked, pending, and stale/unavailable data in screens and printouts. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT10-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_private_report_file_scope_cancellation_and_lease_recovery](../../daymark/tests/test_reporting.py#L149), [test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday](../../daymark/tests/test_reporting.py#L187), [test_revoked_requester_does_not_publish_an_export](../../daymark/tests/test_reporting.py#L243) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/role-matrix.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
