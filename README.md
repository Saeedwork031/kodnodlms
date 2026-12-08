# Daymark LMS and school management

A working local Vue 3 + TypeScript application backed by a custom Frappe app, with ERPNext, Education, Learning and HRMS as the systems of record. The backend uses feature modules, thin validated APIs, scoped policies and native posting adapters. The frontend uses feature folders, typed APIs, shared primitives and enforced dependency boundaries. Upstream source and the NestJS architecture reference were not modified.

The local application covers the 27 modules in the supplied [implementation prompt](docs/requirements-master.md). It is **not approved for production**. [Release conditions](docs/operations/release-readiness.md) distinguish missing original sources, real-school policy approvals, external integrations and unrun deployment/usability checks from the tested local workflows.

- [Manual QA walkthrough and Done / Undone tracker](docs/testing/manual-qa.md) · [current completion review](docs/testing/manual-qa-review.md)
- [All 27 module documents and bullet test cases](docs/modules/INDEX.md)
- [110 requirements, code paths, tests, evidence and individual status](docs/requirements-traceability.md)
- [Exact verification commands, results and source checkpoint](docs/testing/verification.md)
- [Backend and frontend folder architecture](docs/architecture/repository-layout.md)
- [Architecture decisions](docs/decisions/001-architecture.md), [entity ownership](docs/architecture/entity-ownership.md), [permissions](docs/architecture/permissions.md), [API catalog](docs/api/catalog.md)
- [School-admin onboarding](docs/onboarding/school-admin.md), [local environment](docs/operations/local-development.md), [deployment](docs/operations/deployment.md), [recovery](docs/operations/recovery.md)

## Open the current synthetic demo

With the workspace’s local MariaDB/Redis, Frappe and Vite processes running, open **http://127.0.0.1:5177/daymark/**. The demo site is `daymark.localhost`; the guarded native/browser test site is `daymark-test.localhost`.

Sign in as `owner@daymark.test`. Its randomly generated password is stored under that key in the workspace’s private `work/local-credentials.json`, outside this repository. Other synthetic roles include `teacher@daymark.test`, `learner@daymark.test`, `guardian@daymark.test`, `hr@daymark.test`, `inventory@daymark.test`, `procurement@daymark.test` and `transport@daymark.test`. Do not paste or commit that private file.

## Local data snapshot

The repository includes an **encrypted snapshot** of `daymark.localhost` from December 8, 2026: the complete site database, public/private uploaded files, and site configuration needed for recovery. The decryption key and login credentials remain outside Git. This is a point-in-time backup; new local changes do not automatically sync to GitHub. See [snapshot contents and recovery instructions](backups/README.md). Database import into a fresh site has not been tested for this snapshot.

## Start development

Use the exact pins in [infra/versions.json](infra/versions.json) and the [environment instructions](docs/operations/local-development.md). The current bench is at workspace `work/frappe-bench`, outside this repository.

```sh
pnpm install --frozen-lockfile
pnpm build
pnpm dev
```

In a separate terminal, from that bench’s `sites/` directory, start the same-origin backend with its Python environment:

```sh
../env/bin/python /absolute/path/to/daymark/scripts/serve_local.py
```

Start the configured database, Redis cache/queue, worker and scheduler before running asynchronous imports/reports. The existing local processes must not be duplicated on the same ports. [Production templates](infra/) are examples requiring reviewed host settings; they were not deployed.

## Verify

Run from this repository:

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

Set `DAYMARK_BENCH` when using a different dependency bench. Native tests require the explicit disposable/muted site and reject a zero-test run. Seed a new private fixture before each one-shot browser suite; see [verification](docs/testing/verification.md). Browser tests use real native records and Chrome, with no mocked posting success.

The proposed 100-concurrent-user submission budget failed locally. The measured four-teacher pilot limit and the original failure are both retained in [performance evidence](docs/testing/performance.md).
