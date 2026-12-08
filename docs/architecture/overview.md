# Architecture overview

Daymark is one Git repository containing a custom Frappe Python app and a Vue 3/TypeScript frontend. ERPNext, Education, HRMS and Learning are separately pinned applications in the bench. The inspected NestJS reference supplies module organization; it supplies neither a runtime nor a second database.

```mermaid
flowchart LR
  Browser[Vue school workspace] -->|same-origin session + CSRF| API[Daymark versioned API]
  API --> Policy[Campus, role, object and effective-date policy]
  Policy --> Service[Domain commands and calculations]
  Service --> Docs[Native upstream documents + Daymark workflow records]
  Docs --> DB[(One database per customer site)]
  Service --> Outbox[Durable outbox and job records]
  Outbox --> Workers[Scheduled recovery + background workers]
  Workers --> Private[Private reports and in-app notices]
```

```mermaid
flowchart TD
  SiteA[Customer A: independent site/database] --> A1[Campus Lahore]
  SiteA --> A2[Campus Multan]
  SiteB[Customer B: independent site/database] --> B1[Campus]
  A1 --> Company[Legal company]
  A2 --> Company
  Company --> Ledger[Native company GL]
  A1 --> WarehouseA[Campus warehouse/cost center]
  A2 --> WarehouseB[Campus warehouse/cost center]
```

- **Ownership:** [entity map](entity-ownership.md). Education owns students/enrollment/attendance/official marks; Learning owns courses/progress/submissions; ERPNext owns financial/stock documents and ledgers; HRMS owns employee/leave/slip records. Daymark adds scope, immutable snapshots, approval/effective-date records and audit. Upstream code is unchanged.
- **Repository map:** [Actual backend/frontend folders and enforced import rules](repository-layout.md).
- **Backend boundaries:** thin `api/v1` handlers validate Pydantic inputs and delegate to feature services, policies/calculations and named upstream adapters. Custom DocTypes follow Frappe's registered `Daymark School` module conventions. A folder is added when it has an implemented responsibility.
- **Frontend boundaries:** `app` composes features; features use `shared`; shared cannot import features. Cross-feature internals are forbidden by the architecture check. Router code composes pages, business calculations stay on the server, and feature APIs use the typed Frappe resource adapter. Pinia owns session/UI context, not a second copy of server records.
- **Transactions:** consequential commands persist actor/campus/operation/idempotency key, fingerprint, result, native documents, audit and outbox in one transaction. Optimistic revisions and native row/unique locks reject stale or duplicate posting. Native submit/cancel operations own GL and stock effects.
- **Asynchronous work:** imports commit bounded chunks and provenance; reports use recoverable leases and recheck permissions before publication. Scheduled scans recover lost enqueues. Outbox consumers recheck recipients and deduplicate local notifications. External provider delivery is deliberately unconfigured.
- **Deployment:** production serves the built frontend on the Frappe origin. A trusted reverse proxy chooses the site; user-supplied site headers must be stripped and replaced. Web, workers, scheduler, cache and queue are distinct processes. The local Vite proxy is a development convenience; Playwright also tests compiled assets through Frappe.
- **Security:** [permission matrix](permissions.md). Sessions remain HttpOnly cookies with CSRF mutations; the application does not store credentials in browser storage. Daymark accounts cannot bypass curated routes through native Desk/API/legacy `cmd`. Private file access is rechecked. Administrative infrastructure credentials remain privileged; time-bound, audited classroom-only support grants are implemented. Private identity/HR/finance files remain excluded from operator support.
- **Evolution:** additive migrations and exact pins are tracked with restore evidence. A code rollback does not reverse data changes. [Decision/pins](../decisions/001-architecture.md), [API catalog](../api/catalog.md), [recovery](../operations/recovery.md).
