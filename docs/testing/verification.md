# Local release verification

Verified on **2026-12-01**, using synthetic local sites, muted outbound messages and the seven pinned applications in [versions.json](../../infra/versions.json). This records actual executable checks; it does not certify every permutation of the 110 requirements or approve a real school's policy. [Release conditions](../operations/release-readiness.md) retain external dependencies and unrun production checks.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Complete native integration suite | **194 passed**, 465.045 seconds | [Test identifiers and result](evidence/native-release.log) |
| Pure Python domain tests | **17 passed**, 0.004 seconds | [Result](evidence/unit-latest.log) |
| Vue/component/state tests | **17 passed in 8 files**, 2.25 seconds | [Result](evidence/frontend-latest.log) |
| School Chrome suite | **9 passed**, 20.7 seconds | [Journeys](evidence/e2e-nine.log) |
| Academic/learning/guardian Chrome suite | **4 passed**, 13.3 seconds | [Journeys](evidence/academic-browser.log) |
| Imports/documents/reorder/exit Chrome suite | **6 passed**, 21.7 seconds | [Journeys](evidence/records-browser.log) |
| Fee-policy/recovery Chrome suite | **2 passed**, 8.0 seconds | [Journeys](evidence/policy-browser.log) |
| Role/campus/site HTTP matrix | **710 checks passed**, 14 roles, 2 campuses and 2 independent sites | [Detailed matrix](evidence/role-matrix.json) |
| Demo HTTP security smoke | **12 passed**, 1.848 seconds | [Named checks](evidence/http-security-release.log) |
| Real simultaneous HTTP commands | **4 races passed**, two requests each, exact native reconciliation | [Responses and counts](evidence/concurrency-release.json) |
| Older restored schema migration | **79 → 94 custom DocTypes**, 11.015 seconds; retained history/balances/files | [Comparison](evidence/migration-drill.json) |
| Final local attendance pilot | 4 concurrent teachers; read p95 **19.6 ms**, submit p95 **620.95 ms**; zero errors, 4 registers/160 native rows | [Measurements and reconciliation](evidence/load-release.json) |

ESLint, Python Ruff/format, dependency boundaries, Prettier, strict Vue TypeScript and the production build passed. [Frontend lint](evidence/frontend-lint.log), [Python quality](evidence/python-quality.log), [format](evidence/frontend-format-check.log), [typecheck](evidence/frontend-typecheck.log), [build](evidence/frontend-build.log). [Source checkpoint](evidence/release-source.json) records application/test/configuration file hashes and pinned dependencies; documentation/evidence generated after the run is excluded from that digest.

## What those checks establish

- **Native persistence:** accounting, stock and payroll use supported upstream submission/cancellation. Tests reconcile the 5,000 charge / 3,000 receipt / 2,000 due, a 3,500 return credit against a 4,600 fee, opening balances, independent accounting approvals, refund/reversal rules, fee security liabilities, transport effects, payroll deposits over eleven months and rollback/idempotency. They also exercise admissions, private documents, transfers/exits, historical calendars, attendance percentages, substitutes, released results, learning/homework, imports, jobs and lifecycle controls.
- **Browser persistence:** real Chrome uses compiled assets served by Frappe. Reload and re-sign-in verify saved records. Journeys include independent expense/opening approval, private reports and documents, actual worker billing, scoped support revocation, quiz-driven lesson completion, guardian child switching, future session setup and a reviewed historical exit retaining collectible dues. Tests use fresh one-shot fixtures, not mocked business success. The earlier separate [finance setup browser](evidence/finance-setup-browser.log) exercised the independently provisioned school; it is a prior checkpoint, not counted in the release browser suites above.
- **Authorization:** named allowed and denied routes cover role/campus boundaries, bounded searches, nested references, upstream resource/Desk/legacy RPC denial, CSRF, private images/reports, hidden quiz answers, personnel fields, linked-child access, copied-site cookies and logout. Permission denial clears previously rendered private data. A visible page revalidates on focus and every 30 seconds; server checks apply to each request.
- **Consistency races:** conflicting timetable writes leave one native schedule/lesson; simultaneous Learning sync leaves one enrollment/mapping; competing 3,000 allocations consume only one portion of a 3,500 credit; two paid-leave requests cannot reserve more than the configured two days. These two-request races are not a capacity benchmark.
- **Upgrade safety:** the recovery copy's stable IDs/history, financial/stock/payroll counts, balances, private-file hashes and encryption configuration matched before/after migration. Nine workspaces and restored owner sign-in succeeded through HTTP. The synthetic demo was also migrated to 94 custom DocTypes. The optional, unused upstream Flow daemon reports its socket-path setup limitation; the actual site migrations completed successfully.
- **Visual review:** desktop academic setup, completed course progress, reorder advice and reviewed exit screens were inspected, plus the fully loaded guardian screen at 390 px. The academic test checks a visible, accessible 100% progress bar. The guardian and register checks verify contained mobile overflow and keyboard focus. This is narrower than a complete accessibility/usability audit.

## Earlier durability and capacity evidence retained

- [Native database/private-file restore](evidence/restore-drill.json) passed in **70.203 seconds** into an independent site with source IDs, ledger balances, private files, encryption configuration, sign-in and cookie isolation preserved. Writes were quiescent; production RTO/RPO remain unapproved.
- [Outbox worker recovery](evidence/worker-recovery.json) killed and restarted a dedicated worker after commit, then verified one delivery despite replay. Refused Redis and a paused scheduler reported unready.
- [Billing worker recovery](evidence/billing-worker-recovery.json) used actual SIGKILL after native invoice submission but before commit. The first transaction rolled back; recovery/replay left one invoice, one charge and two GL rows in **57.959 seconds**. The isolated fixture lease timestamp was advanced rather than waiting ten minutes.
- [Independent provisioning](evidence/provisioning-lifecycle.json) installed all seven apps, resumed checkpoints, preserved one owner invitation, accepted it through HTTP and recorded the first eight-student register. Suspension/export/restoration and copied-cookie denial passed. It models checkpoint interruption; no SQL provisioning process was killed mid-statement.
- [Performance history](performance.md) retains the failed 100-concurrent-teacher budget: records reconciled, but submission p95 was **26.858 seconds**, above one second. The final four-teacher measurement on 20 campuses/20,000 students is a small local sample. It cannot establish a 100-user or mixed guardian/HR/finance SLO.
- [Query and queued-report profile](evidence/workload-profile.json) measured a 40-student submission at 420 SQL calls/0.361 seconds, and a 20-campus monthly report at 10,500 rows/286 SQL calls/0.392 seconds. The real worker waited 0.144 seconds and ran in 0.783 seconds.

## Fixes found during verification

- Concurrent fixture seeding and native suites conflicted on native naming counters; fixture writers are now run sequentially. A cloned-campus test fixture was corrected to register its academic calendar. The final complete suite is the evidence above.
- Browser checks found a real campus-switch/bootstrap cancellation race. Session refreshes now share an in-flight check, and deliberate scope cancellation cannot become a startup error. Regression tests cover that race and real connection failures.
- A scoped selector could retain a cached private label after denial. It now renders only current authorized resource data and clears old invoice choices while switching students. Paging/search, denial and student-change regressions pass.
- Visual review found undefined form color/border tokens and a course progress bar without its expected fill. Components now use the defined tokens; the progress bar exposes its numeric value to assistive technology. Screenshots wait for loaded records.
- Test-only assumptions were corrected: a passed required Learning quiz completes its lesson natively; saved answers must finish before reload; foreign student fee-plan reads intentionally return `404 NOT_FOUND` without disclosing existence. Earlier failed runs are not counted as passes.

## Reproduce

From the Daymark repository, with its pinned bench and local services available:

```sh
pnpm lint
pnpm lint:python
pnpm format:check
pnpm typecheck
pnpm test:unit
pnpm test:frontend
pnpm build
pnpm test:integration
```

`DAYMARK_BENCH` selects a different dependency bench. The integration wrapper requires the disposable/muted test site, preserves private diagnostics and rejects zero-test runs. Do not run fixture writers/native suites concurrently. No `--skip-test-records` option is used.

Seed each one-shot browser suite from `bench/sites`, keeping its credential manifest outside the repository with mode 0600:

```sh
../env/bin/python /path/to/daymark/scripts/seed_e2e.py /private/school.json
../env/bin/python /path/to/daymark/scripts/seed_academic_e2e.py /private/academic.json
../env/bin/python /path/to/daymark/scripts/seed_workflow_e2e.py /private/records.json
../env/bin/python /path/to/daymark/scripts/seed_e2e.py /private/policy.json
```

Then, from Daymark with Google Chrome, live local web, workers and scheduler:

```sh
DAYMARK_E2E_FIXTURE=/private/school.json pnpm test:e2e
DAYMARK_E2E_FIXTURE=/private/academic.json pnpm exec playwright test -c tests/e2e/academic.config.ts
DAYMARK_E2E_FIXTURE=/private/records.json pnpm exec playwright test -c tests/e2e/records.config.ts
DAYMARK_E2E_FIXTURE=/private/policy.json pnpm exec playwright test -c tests/e2e/policy_workflows.config.ts
```

Security, concurrency, migration and load scripts include their guarded command/manifest requirements in their source. Credentials are never passed as command-line values. Public evidence retains sanitized test identifiers, aggregate counts and synthetic screenshots; raw native tracebacks remain private because exception locals can contain connection details.

## Remaining release conditions

Original private SOP/Library/HTML reconciliation, SOP 10 confirmation, real-school policy approvals, external provider sandbox integration, mixed-role/staging load, five-person usability and complete assistive-technology review, fresh-machine bootstrap, remote CI, hosted TLS/supervision/monitoring/off-host backups, approved RTO/RPO and distribution/license review remain outside the verified local release. See the [27 module test documents](../modules/INDEX.md), [110-case matrix](../requirements-traceability.md) and [release conditions](../operations/release-readiness.md) for exact boundaries. No production deployment, external message or real payment occurred.
