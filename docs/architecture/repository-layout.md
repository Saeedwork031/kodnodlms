# Repository layout and dependency rules

Daymark is a modular Frappe application and Vue frontend in one repository. The read-only `wawcd-be` reference informed feature boundaries, thin entry points, validated inputs and separation of persistence. Its NestJS runtime, GraphQL layer and TypeORM database were not copied. Upstream applications stay outside this repository at their pinned commits.

## Actual backend layout

```text
daymark/
├── api/
│   ├── response.py              # transport/error envelope
│   └── v1/                      # scoped queries and validated command entry points
├── core/                        # context, permissions, transactions, audit, lookups
├── integrations/
│   ├── education/               # native student/attendance/assessment operations
│   ├── erpnext/                 # native accounting and inventory operations
│   ├── hrms/                    # employee/leave/payroll/calendar operations
│   └── learning/                # course/progress/quiz operations
├── attendance/
│   ├── domain.py                # calculations and register rules
│   ├── schemas.py               # strict command validation
│   ├── policies.py              # effective percentage policies
│   ├── services.py              # authorized register use cases
│   └── reports.py               # scoped reporting
├── fees/
│   ├── calculations.py
│   ├── policies.py
│   ├── billing.py
│   ├── transactions.py
│   ├── jobs.py
│   ├── queries.py
│   ├── configuration.py
│   └── schemas.py
├── <other business features>/   # substantive files for their actual responsibilities
├── daymark_school/doctype/      # 94 registered custom Frappe DocTypes
├── jobs/                        # durable outbox delivery and retries
├── setup/                       # app installation, schema and native extensions
├── tests/                       # native integration cases
├── www/                         # Frappe app entry
└── public/                      # generated frontend output
```

The other business packages cover academics, accounting, admissions, assessments, assignments, courses, documents, employees, fleet, identity, imports, inventory, leave, notifications, onboarding, operations, payroll, portals, purchasing, reporting, sales, scheduling, staff attendance, students, study packs and transport. Their public services own workflow transitions; named adapters own calls into upstream documents.

Frappe's `Daymark School` module owns custom DocType definitions under its conventional registered path. Domain use cases remain in the feature packages. Native records retain their upstream ownership and submit/cancel behavior. The [entity matrix](entity-ownership.md) lists exact custom relationships and constraints; [API catalog](../api/catalog.md) is generated from actual endpoint decorators/signatures.

## Actual frontend layout

```text
frontend/src/
├── main.ts
├── app/
│   ├── App.vue                  # shell composition and scoped page remounting
│   ├── router/                  # route composition and session/campus UX guards
│   └── layouts/                 # navigation and shared application shell
├── features/
│   ├── academics/
│   ├── accounting/
│   ├── admissions/
│   ├── assessments/
│   ├── assignments/
│   ├── attendance/
│   │   ├── api/                 # typed register request boundary
│   │   ├── components/          # reusable attendance controls and their tests
│   │   └── pages/               # register and monthly views
│   ├── courses/
│   ├── documents/               # private document component, public index export
│   ├── employees/
│   ├── fees/
│   ├── fleet/
│   ├── identity/
│   ├── imports/
│   ├── inventory/
│   ├── leave/
│   ├── notifications/
│   ├── onboarding/
│   ├── operations/
│   ├── payroll/
│   ├── portals/
│   ├── purchasing/
│   ├── reporting/
│   ├── sales/
│   ├── scheduling/
│   ├── staff_attendance/
│   ├── students/
│   ├── study_packs/
│   └── transport/
└── shared/
    ├── api/                     # typed RPC, Frappe resources, command retry identity
    ├── auth/                    # Pinia session, access refresh, regression tests
    ├── contracts/               # shared TypeScript contracts
    ├── formatters/              # school dates, currency and presentation
    ├── styles/                  # tokens, layouts, forms and responsive rules
    ├── ui/                      # accessible generic controls and resource states
    └── validation/
```

Features have `components/`, `types/` and API files where their actual size/responsibility needs them. A small feature is not padded with empty repositories, stores or factories. Component/state tests are colocated; real browser, security and performance tests live under the repository's `tests/` directory. The extra `documents` feature is shared through its deliberate public export; the requirement index remains 27 business modules.

## Enforced directions and state ownership

- `app` composes `features`; features use `shared`. Shared code cannot import app/features. Features cannot import app composition. Cross-feature imports use a public feature root/index rather than internal paths.
- [Architecture checks](../../scripts/check_architecture.py), run by `pnpm lint`, inspect both alias and relative imports and reject document/database writes inside API handlers. ESLint also restricts shared imports. These static rules enforce the named boundaries; they are not a complete semantic proof of every dependency.
- Pinia holds identity, campus and UI context. One typed Frappe resource adapter owns each server request/view; server records are not duplicated in a global store. New requests supersede stale responses; unmount/logout/scope changes abort old work, and permission denial clears private records.
- Session refreshes share an in-flight request. Scope changes remount routed pages and clear old resource data; deliberate request cancellation does not become a failed sign-in screen. Server permissions are rechecked independently of navigation visibility.
- Form commands retain retry keys after uncertain responses. Server-side fingerprints, revisions, constraints and locks determine whether posting is allowed. Financial calculations and approval policy remain in Python/native operations.
- Scoped student, item, supplier and invoice selectors use server pagination/search. A selected label survives a page change only through authorized response data. Changing the invoice student clears old choices before loading the new scope.
- Business rules and privacy do not depend on frontend route guards. Native APIs/Desk, exports, private files, jobs and direct RPC are independently restricted and tested.

See [verification](../testing/verification.md) for executed boundary/type/component/browser checks and their limits. The [27 module documents](../modules/INDEX.md) link each business workflow to its actual backend, frontend and bullet test cases.
