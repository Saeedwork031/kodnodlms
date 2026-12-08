# EXT 12 Operations and reliability — test cases

- **Scope/fixture:** Quiescent isolated restored site, private images, native ledger snapshots, muted worker queues and synthetic 20,000-student load.
- **Actors:** Trusted local Operator; role-scoped school health viewer.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## EXT12-001

- **Test ID:** EXT12-001.
- **Requirement:** Restore one site's database and private files into an isolated environment; verify sign-in, student history, balances, attachments, and tenant separation. Record measured recovery time and data-loss window against agreed targets.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator; role-scoped school health viewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Quiescent isolated restored site, private images, native ledger snapshots, muted worker queues and synthetic 20,000-student load. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/operations; guarded CLI`. Restore one site's database and private files into an isolated environment; verify sign-in, student history, balances, attachments, and tenant separation. Record measured recovery time and data-loss window against agreed targets. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT12-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_suspended_private_file_denial_and_owner_report_worker_export](../../daymark/tests/test_lifecycle.py#L277) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/migration-drill.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Restore time was measured locally with writes quiescent. Production RTO/RPO and off-host restore acceptance require owner-approved targets and hosting.

## EXT12-002

- **Test ID:** EXT12-002.
- **Requirement:** Test worker restart, outbox recovery, failed-job retry, scheduler outage, and dependency unavailability. Committed commands remain durable and retries do not duplicate business effects.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator; role-scoped school health viewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Quiescent isolated restored site, private images, native ledger snapshots, muted worker queues and synthetic 20,000-student load. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/operations; guarded CLI`. Test worker restart, outbox recovery, failed-job retry, scheduler outage, and dependency unavailability. Committed commands remain durable and retries do not duplicate business effects. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT12-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_failure_rolls_back_notifications_and_keeps_business_event](../../daymark/tests/test_outbox.py#L53), [test_failed_notification_retry_is_scoped_and_health_does_not_claim_unseen_worker](../../daymark/tests/test_reporting.py#L216), [test_interrupted_native_batch_rolls_back_then_expired_lease_recovers_once](../../daymark/tests/test_billing_jobs.py#L58), [test_rolled_back_financial_attempt_replays_once_without_duplicate_gl](../../daymark/tests/test_transaction_recovery.py#L48) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/migration-drill.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## EXT12-003

- **Test ID:** EXT12-003.
- **Requirement:** Apply the release to a representative existing database; verify migrations, application startup, health/readiness, and the documented recovery procedure. Do not treat a code rollback as automatically reversing a data migration.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator; role-scoped school health viewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Quiescent isolated restored site, private images, native ledger snapshots, muted worker queues and synthetic 20,000-student load. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/operations; guarded CLI`. Apply the release to a representative existing database; verify migrations, application startup, health/readiness, and the documented recovery procedure. Do not treat a code rollback as automatically reversing a data migration. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT12-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_document_fields_used_by_school_adapters_exist](../../daymark/tests/test_upstream_contracts.py#L8), [test_supported_extensions_and_sensitive_storage_contracts](../../daymark/tests/test_upstream_contracts.py#L54) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/migration-drill.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Local prior-schema migration and startup are exercised. Fresh-machine bootstrap, remote CI and hosted deployment remain NOT RUN.

## EXT12-004

- **Test ID:** EXT12-004.
- **Requirement:** Run declared small-school and multi-campus load profiles; capture hardware, software versions, dataset, concurrency, errors, and latency percentiles. Inspect query counts, slow reports, and background queue lag before making capacity claims.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Trusted local Operator; role-scoped school health viewer. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Quiescent isolated restored site, private images, native ledger snapshots, muted worker queues and synthetic 20,000-student load. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/operations; guarded CLI`. Run declared small-school and multi-campus load profiles; capture hardware, software versions, dataset, concurrency, errors, and latency percentiles. Inspect query counts, slow reports, and background queue lag before making capacity claims. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by EXT12-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_submit_persists_native_records_and_dashboard](../../daymark/tests/test_attendance.py#L46) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/migration-drill.json); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** 100 concurrent attendance users missed the 1-second submission target (p95 26.858 s). The justified local pilot target is four concurrent teachers; mixed guardian/staff production load remains NOT RUN.
