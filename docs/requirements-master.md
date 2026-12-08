# Daymark LMS and School Management Engineering Prompt

Primary product reference: [Frappe organization — https://github.com/frappe](https://github.com/frappe).

Build Daymark: one branded school management and learning platform for a school of roughly 100 students and for school groups operating multiple campuses. Act as the lead full-stack engineer, software architect, product designer, and QA engineer. Implement working, persistent workflows with clear permissions, reliable accounting, and usable screens. Continue through implementation, verification, and documentation; a folder scaffold or UI prototype does not complete this task.

Use this entire document as one implementation prompt. The numbered modules and test bullets are requirements, not claims that an application already exists or that tests have passed.

## 1. Reference boundaries and the architecture decision

Use these sources with distinct responsibilities:

- Product requirements: the [shared Daymark conversation](https://chatgpt.com/share/6b0e17fc-3ee8-83e8-9df7-64325d12cb94), plus the original Updated Daymark engineering Markdown, SOPs, and HTML demo when actually supplied to the implementation workspace.
- Backend organization reference: `/Users/mab/Documents/wawcd-be`. Inspect it read-only when available. It is a NestJS, code-first GraphQL, TypeORM, PostgreSQL application, organized by business features, with modules, resolvers, services, DTOs, and entities. Use its separation of responsibilities as a reference for Daymark's architecture.
- Framework foundation: [Frappe Framework](https://github.com/frappe/frappe), [ERPNext](https://github.com/frappe/erpnext), [Education](https://github.com/frappe/education), [Learning](https://github.com/frappe/lms), and [HRMS](https://github.com/frappe/hrms).

**Architecture selected for this prompt:** retain the existing Daymark direction: Vue 3 + TypeScript frontend and a Python/Frappe custom backend app, with ERPNext, Education, Learning, and HRMS owning their appropriate business records. Put the custom frontend and backend in one Git repository, in separate directories. Build a modular monolith, with background workers for long-running work.

`wawcd-be` is an architecture reference; this prompt does not switch the product to NestJS or introduce a second accounting database. A later decision to use NestJS must explicitly replace this architecture and specify ownership of accounting, inventory, payroll, and learning. Do not combine two competing systems of record.

Source status: this specification was reconstructed from the accessible shared conversation and a structural inspection of `wawcd-be`. The linked Library Markdown required sign-in and was not read. The original 14 SOP documents and HTML demo were not available for direct review. SOP 01–09 and 11–15 below preserve the requirements described in the shared conversation. SOP 10 was already marked missing there; its academic-setup requirements remain provisional. Do not claim line-by-line source coverage or invent additional SOP rules. When the files become available, reconcile them in a source-to-requirement matrix.

Keep confirmed requirements, proposed technical choices, sample acceptance data, and school policy decisions distinguishable. Continue independent work when a source or policy is missing; keep the affected production rule visibly unconfigured instead of guessing it.

## 2. First inspection and engineering standards

- Read the target repository's instructions and inspect its current state before making changes. Keep unrelated work intact. Create the new application in the intended target workspace; do not alter the reference backend.
- Record the stack decision, module boundaries, upstream ownership, and deployment topology in architecture decision records.
- Verify a mutually compatible set of Frappe, ERPNext, Education, Learning, HRMS, Python, Node, and frontend package versions from their official repositories and documentation. Pin the tested combination and lockfiles. Record installation, migration, and integration evidence; do not assume all latest releases work together.
- Keep custom behavior in the Daymark app through supported extension points. Avoid edits to installed upstream source. Review the licenses of the exact versions selected and record notices and distribution obligations; do not infer licensing from a marketplace label.
- Use thin API handlers, focused use-case services, explicit permission policies, and named integrations. Business calculations must not live in UI components or API handlers.
- Use strict TypeScript for application code, validated configuration, typed API contracts, linting, formatting, and automated dependency-boundary checks.
- Improve on the reference's observed weaknesses: avoid giant services and repeated cross-module provider wiring. Require server-side validation, explicit origin configuration when cross-origin access is needed, secure session handling, and validated database TLS in hosted environments. Do not copy disabled validation or lax compiler settings.
- Add abstractions when there is an actual responsibility to separate. Do not create empty repositories, services, and factories for every trivial operation.
- Use upstream supported document operations for accounting, stock, and payroll. Never bypass their posting and cancellation rules with direct ledger-table writes.

## 3. Repository architecture

Keep one Daymark Git repository. Upstream Frappe applications are separately pinned dependencies installed by the environment, not copied into this repository. Preserve Frappe's app/package conventions and register actual DocType modules in `modules.txt`; the directories below are Daymark's proposed organization. See the [Frappe app structure](https://docs.frappe.io/framework/user/en/basics/apps).

```text
daymark/                              # Git repository / Frappe app root
├── README.md
├── pyproject.toml
├── package.json                      # documented root quality/build scripts
├── pnpm-workspace.yaml
├── pnpm-lock.yaml
├── .env.example                      # placeholders only
├── .github/workflows/
├── daymark/                          # Python package
│   ├── __init__.py
│   ├── hooks.py
│   ├── modules.txt
│   ├── patches.txt
│   ├── api/v1/                       # thin, validated endpoints by domain
│   ├── core/
│   │   ├── context.py                # authenticated site/company/campus scope
│   │   ├── permissions.py
│   │   ├── errors.py
│   │   ├── money.py
│   │   ├── idempotency.py
│   │   └── audit.py
│   ├── integrations/
│   │   ├── education/
│   │   ├── erpnext/
│   │   ├── learning/
│   │   ├── hrms/
│   │   └── messaging/
│   ├── admissions/
│   ├── students/
│   ├── scheduling/
│   ├── attendance/                  # representative business module
│   │   ├── __init__.py
│   │   ├── doctype/                 # Daymark-owned DocTypes only
│   │   ├── schemas.py
│   │   ├── services/
│   │   │   ├── submit_register.py
│   │   │   └── correct_register.py
│   │   ├── policies.py
│   │   ├── repositories.py          # scoped reads / persistence boundary
│   │   ├── report/
│   │   └── tests/
│   ├── inventory/
│   ├── study_packs/
│   ├── purchasing/
│   ├── sales/
│   ├── fees/
│   ├── academics/
│   ├── employees/
│   ├── leave/
│   ├── payroll/
│   ├── fleet/
│   ├── transport/
│   ├── courses/
│   ├── assignments/
│   ├── assessments/
│   ├── portals/
│   ├── staff_attendance/
│   ├── accounting/
│   ├── onboarding/
│   ├── identity/
│   ├── notifications/
│   ├── reporting/
│   ├── imports/
│   ├── operations/
│   ├── jobs/                        # retryable workers and transactional outbox
│   ├── fixtures/                    # versioned roles, fields, approved defaults
│   ├── patches/                     # additive schema/data migration code
│   ├── public/                      # built frontend assets
│   ├── templates/
│   └── www/                         # Daymark app entry / same-origin serving
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── src/
│   │   ├── main.ts
│   │   ├── app/
│   │   │   ├── App.vue
│   │   │   ├── router/               # route composition, auth/campus UX guards
│   │   │   ├── providers/
│   │   │   └── layouts/              # staff, student, guardian, onboarding
│   │   ├── features/                # one feature per business module
│   │   │   ├── attendance/
│   │   │   │   ├── pages/
│   │   │   │   ├── components/
│   │   │   │   ├── composables/
│   │   │   │   ├── api/
│   │   │   │   ├── schemas/
│   │   │   │   ├── types/
│   │   │   │   ├── tests/
│   │   │   │   ├── routes.ts
│   │   │   │   └── index.ts          # deliberately small public API
│   │   │   └── ...                  # same domain names as Python modules
│   │   ├── shared/
│   │   │   ├── ui/                   # accessible primitives, no school rules
│   │   │   ├── api/                  # typed client, errors, request cancellation
│   │   │   ├── contracts/            # checked/generated API types
│   │   │   ├── auth/
│   │   │   ├── context/              # user, site, campus, academic session
│   │   │   ├── composables/
│   │   │   ├── validation/
│   │   │   ├── formatters/
│   │   │   ├── motion/
│   │   │   ├── i18n/
│   │   │   └── styles/               # design tokens and global styles
│   │   └── assets/
│   └── tests/                       # shared UI test setup and fixtures
├── tests/
│   ├── integration/
│   ├── contracts/
│   ├── e2e/
│   ├── security/
│   ├── performance/
│   └── fixtures/                    # synthetic school data only
├── docs/
│   ├── architecture/
│   ├── decisions/
│   ├── api/
│   ├── modules/
│   ├── testing/
│   ├── operations/
│   ├── onboarding/
│   └── requirements-traceability.md
├── scripts/
└── infra/                           # reproducible dev/staging setup
```

Backend dependency direction: API → use-case service → policy/domain calculations → upstream adapter or repository. Policies and calculations must be testable without HTTP. A module accesses another module through an explicit public service or event, not arbitrary internal writes. Use normal dependency injection/composition appropriate to Python; do not recreate Nest decorators in Frappe.

Translate the reference architecture deliberately: Nest module → registered business module; resolver/controller → `api/v1`; DTO → validated input/output schema; service → use-case service; entity → owned or upstream DocType; guard → server permission policy. Financial effects remain in ERPNext and HRMS operations.

Frontend dependency direction: `app` composes `features`; features use `shared`; `shared` never imports features. A feature may use another feature's exported public contract when justified, never its internal components or stores. Enforce this with lint rules. Keep routes thin and feature logic in composables and typed APIs. Add a feature's files as it is implemented rather than populating the repository with empty folders.

Use Vue Router, the compatible Frappe UI component layer, and Pinia for session and UI state. Pinia is the [Vue-recommended state store](https://vuejs.org/guide/scaling-up/state-management.html). Use one server-data approach, defaulting to the compatible Frappe UI resource layer behind typed feature APIs. Do not duplicate server records in a second global cache. Test the chosen cache behavior explicitly.

## 4. Data ownership and tenant model

Create an ownership matrix listing every entity, its owning upstream/custom DocType, stable ID, company/campus scope, lifecycle, unique constraints, and migration rules before implementing it.

| Domain | Intended owner and Daymark responsibility |
| --- | --- |
| Identity | Frappe users/sessions; Daymark campus and role assignments |
| Student and academic records | Education where supported; Daymark campus, workflow, and missing SOP extensions |
| Finance, fees, purchases, sales, stock | ERPNext documents and ledgers; Daymark school rules and simplified screens |
| Employees, leave, payroll | HRMS where supported; Daymark school policies and approval orchestration |
| Courses, learning progress, submissions | Learning where supported; Daymark enrollment mapping and unified interface |
| Official exams and released results | Education assessments where supported; Daymark moderation and release controls |
| Fleet and transport | Verified upstream capabilities plus Daymark routes, riders, fares, and effective dates |
| Onboarding, audit extensions, integration jobs | Daymark-owned records |

Verify actual DocTypes, fields, and APIs against the pinned versions. Where a capability is absent, implement a named Daymark extension and test it. A table entry is not proof of automatic integration.

- Independent school customers and independently controlled franchises receive separate Frappe sites/databases. Frappe documents a database per site in its [site model](https://docs.frappe.io/framework/user/en/basics/sites).
- Campuses under one management organization may share a site. Distinguish organization, legal company, campus, warehouse, and cost center. A campus cost center supports reporting; it does not enforce student access by itself.
- Derive the site from trusted routing and the authenticated session. Verify every selected company/campus against the user's assignments. Never trust a client-supplied campus ID as authorization.
- Historical enrollment, attendance, invoices, receipts, results, and payroll retain their original campus and effective dates. A transfer creates new effective records instead of rewriting history.
- Enforce uniqueness for scoped identifiers: student admission number, class/section/session, submitted register, invoice generation period, employee payroll period, and integration event ID. Distinguish a permitted repeated name from a duplicate record.
- Prevent cross-campus or cross-company links wherever the relationship is invalid. Include the scope in database constraints where feasible and validate the complete relationship server-side.
- Define the ERPNext customer/payer mapping explicitly. Whether a guardian pays for one child or several, each school charge and allocation must retain its student reference. Sharing a guardian must not silently share credits or expose another child's records; cross-child credit transfer needs an explicit authorized rule.
- Cross-site network reporting uses explicitly authorized, minimal read models or exports, with source IDs and refresh timestamps. Do not grant one school's users direct database access to another school.

## 5. Security, API, and consistency rules

- Roles include platform operator, school owner/head office, principal, academic coordinator, receptionist/admissions officer, teacher, cashier, accountant, inventory officer, procurement officer, HR, transport manager, student, and guardian. Document permitted view/create/edit/submit/approve/cancel/export actions, campus scope, and field restrictions for each module.
- Teachers access assigned classes; principals access authorized campuses; guardians access verified linked children; students access their own learning and published records. Finance, salary, identity documents, and personnel files have separate permissions. Platform operators have no routine access to school records; any support access is explicit, time-limited, and audited.
- Enforce object, list, report, search, attachment, export, realtime, and background-job authorization. Protect upstream standard APIs and Desk routes as well as Daymark endpoints. Navigation visibility is only presentation.
- Apply compatible permission hooks and explicit document checks. Frappe's [permission extension hooks](https://docs.frappe.io/framework/user/en/python-api/hooks) include query and document checks; test their coverage for the pinned version. Do not assume `get_doc`, raw SQL, or a privileged list helper automatically applies the required campus policy.
- Validate payload types, allowed fields, enums, date ranges, file sizes, and pagination limits on the server. Reject mass assignment and invalid foreign-record references. Enforce authorization before revealing whether a private record exists.
- Prefer same-origin secure Frappe sessions with HTTPS, HttpOnly cookies, appropriate SameSite configuration, CSRF protection for mutations, logout invalidation, and tested expiration. Do not put credentials in localStorage or expose integration secrets to the browser.
- Rate-limit authentication and costly operations. Keep logs free of credentials, complete identity documents, and unnecessary student/HR details. Use correlation IDs and audited privileged actions.
- Use private attachments with permission-checked downloads. Validate actual file content, restrict executable formats, sanitize rich content, and quarantine unsafe uploads. Do not accept arbitrary remote URLs for server fetches without an explicit safe-fetch policy.
- Define versioned Daymark request/response contracts. Use a client adapter for Frappe transport details. Stable application errors include validation, forbidden, not found, conflict, rate limited, and temporarily unavailable, with field errors and request IDs. Do not show raw stack traces.
- Every consequential command has a server-enforced idempotency key scoped to site, actor, operation, and resource. Store the request fingerprint and result atomically; reuse with different input is a conflict. Disabling a UI button is not idempotency.
- Use optimistic revision checks for editable records and database uniqueness/locking for concurrent posting. Return an actionable conflict rather than silently overwriting another user's work.
- Keep each synchronous business command atomic. Persist an outbox record in the same transaction for deferred work; publish after commit, retry with backoff, and deduplicate consumers. A crash between saving and enqueueing must not lose the event. Avoid claims of exactly-once external delivery unless the provider guarantees it.
- Notification failure must not undo an already committed receipt or attendance register. Show delivery status separately and provide a controlled retry.
- Use decimal money, explicit currency and rounding rules, and no floating-point ledger calculations. Store business dates separately from timestamps. Default pilot settings are PKR and Asia/Karachi; make school settings configurable.
- Financial, payroll, inventory, and academic finalization require explicit state transitions and audited amendments. Posted records are corrected through supported cancellation/reversal/amendment flows, with reasons and references, never silent edits or hard deletion.

## 6. Frontend behavior and onboarding

The product must feel like one simple school workspace. Use plain labels such as Students, Take attendance, Collect fee, Homework, and Reports. Keep ERP jargon out of routine screens; provide accounting details to authorized finance users where needed.

Use a consistent desktop sidebar, compact mobile navigation, clear campus/session selectors, breadcrumbs where useful, and one primary action per screen. Show only relevant navigation for each role. Tables need search, filters, stable sorting, pagination, actionable empty states, and sensible bulk actions. Support keyboard use, visible focus, readable contrast, labelled controls, and screen-reader status messages.

Use the Daymark HTML demo if supplied. Otherwise record a proposed visual direction: warm neutral surfaces, navy text, teal primary actions, restrained borders, consistent spacing, readable typography, and dense but legible registers. No claims of matching an unseen demo.

Use GSAP for restrained navigation, onboarding progress, and confirmed-result transitions, normally around 150–250 ms. Respect `prefers-reduced-motion`, clean up animations on unmount, and never delay a save or obscure an error. Attendance entry and fee collection must work without animation.

Implement this first-use journey:

1. **Set up my campus:** enter school/campus name and confirm academic session, timezone, and currency. Save each completed step so onboarding can resume.
2. **Try 8 sample students** in an isolated demo site, or **Import my class list** with field mapping, validation preview, duplicate detection, and row-level errors. Existing-student import must not generate admission fees again.
3. **Take today's attendance:** open Grade 7 A; initialize the unsaved draft to Present; change one student to Absent; submit. Before submission, the dashboard says “Attendance not marked.” After server confirmation, show “Grade 7 A saved · 7 present, 1 absent.”
4. Offer a role-specific next action: teacher → Set homework; cashier → Collect fee; receptionist → Enroll a student; principal → Registers still due. An owner testing several roles can open a guided demo; ordinary users do not gain extra permissions.

Onboarding must not require configuring fleet, inventory, payroll, and every accounting policy before first attendance. Activate those modules progressively with explicit prerequisites. Demo data must remain isolated from production billing, communications, and financial ledgers.

For every page implement loading, empty, validation, permission-denied, stale/conflict, failed-request, retry, and success states. Preserve in-memory unsaved changes on recoverable errors. Show a warning before leaving a dirty form or changing campus. Avoid persistent browser storage of student/HR data by default.

Key cached server data by authenticated identity/site/company/campus/session and relevant filters. Cancel or disregard stale requests when context changes; clear private caches on logout or permission changes. Test that a slow Lahore response cannot replace the newly selected Multan screen.

Use server-confirmed values for financial posting, attendance totals, inventory movements, and result release. Refresh the affected views after successful commands. Treat offline entry as an unsaved draft; do not claim offline posting succeeded. Route splitting and pagination must keep large campuses usable on ordinary school computers and mobile connections.

Usability acceptance target: at least four of five first-time representative users complete their assigned first task within five minutes without coaching; all five can tell whether it is saved, pending, or failed. Record observed results rather than claiming this target from a design review.

## 7. School modules and required workflows

Keep these original SOP indexes even when implementation order differs. Each module needs working screens, server workflows, permissions, persistent data, meaningful tests, and its module documentation.

**SOP 01 — Admissions.** Maintain session-based applications/admission register, application dates, DOB, class/section, guardian search and reuse, document status, approved sibling/staff discounts, and optional transport. Admission approval creates linked student/enrollment records once. A pending B-Form creates a seven-day follow-up with an owner and due date; other admission-blocking documents depend on approved school policy. Separate new admission, imported existing student, readmission, and transfer.

**SOP 02 — Students.** Provide one student profile showing guardians/family, subjects, documents, attendance, fee plan, invoices, receipts, credits/advances, results, promotion, transfer, and exit history. Model guardian relationships explicitly. Record effective enrollment and exit dates. Leaving stops future applicable billing without erasing previous charges, attendance, or results. Preserve balances and history through promotion and campus transfer.

**SOP 03 — Timetable.** Configure periods, teacher assignments, rooms, holidays, and class schedules. Detect teacher, room, and class conflicts. Record whether each scheduled lecture was delivered, missed, or substituted. Offer only teachers available for that timeslot and campus assignment. Coordinators manage substitutions; vice principals/principals see missed-lecture and class-engagement reports with drill-down.

**SOP 04 — Class attendance.** Keep daily, period, and exam attendance distinct. Begin a draft with Present selected, allow Late, Absent–excused, and Absent–unexcused, and count only submitted registers. Define the reporting mapping for Late and excused absence in school policy. Enforce assigned-teacher access, eligible rosters, school dates, unique register keys, stale-write detection, and retry-safe submission. Coordinator corrections require a reason and preserve the original values and actor. Monthly totals must reconcile to submitted daily records.

**SOP 05 — Inventory.** Maintain campus warehouses, item codes, stock/service classification, approved selling prices, opening balances, reorder information, and monthly physical counts with approved reconciliation. Keep stock quantity and valuation traceable. Tuition and activity fees are service items and cannot move stock. Restrict stock adjustments and backdated movements according to policy.

**SOP 06 — Study packs.** Sell a defined pack while tracking each book, notebook, and stationery component. Version pack composition and freeze it on transactions. Expand purchase receiving and returns into component quantities and costs. ERPNext documents Product Bundle primarily for sales transactions; verify and implement the required purchase-side component handling separately. See [Product Bundle](https://docs.frappe.io/erpnext/product-bundle).

**SOP 07 — Purchasing.** Connect request/approval, purchase order, actual receipt, remaining quantity, supplier invoice, payment, and returns. Match received and billed quantities and prevent duplicate vendor invoices within the applicable supplier/company scope. Ten sets received and one returned before invoicing must produce a bill for nine eligible sets. Urgent local purchase follows a configurable approved exception workflow with an audit trail.

**SOP 08 — Sales.** Sell individual items or study packs to a student account, with linked delivery, stock movement, invoice, payment/credit, and return. A partial pack return changes only the returned components and creates the appropriate credit. Applying PKR 3,500 valid credit to a PKR 4,600 fee leaves PKR 1,100 due; it is not a new cash collection. Prevent double stock movement across delivery and invoice.

**SOP 09 — Fee configuration.** Configure class/session tariffs, one-time and recurring charges, billable months, invoice dates, due dates, item-level waivers, approved discounts, sibling/staff eligibility, and transport charges. Version policies by effective date. Provide a student-by-student preview and exception list before posting a batch. Retrying a batch cannot duplicate invoices. Store how each amount was derived. Use one approved billing calendar and explicit treatment of security charges; do not guess contradictory SOP examples.

**SOP 10 — Academic setup, provisional.** Implement school sessions, terms, grades/classes, sections, subjects, classrooms, capacities, holidays, grading scales, and teacher allocations needed by other modules. Use scoped stable identifiers so Lahore and Multan can each have Grade 7 A. Preserve this module's source status as provisional until the missing SOP is reviewed; do not present inferred rules as verified requirements.

**SOP 11 — Employees and contracts.** Manage joining date, campus, manager, private documents, working schedule, probation, confirmation, contract terms, salary changes, and exit with effective dates. Restrict HR and salary visibility. Feed approved contract events into payroll for midmonth joining/leaving and salary changes without rewriting prior payslips.

**SOP 12 — Time off.** Implement employee request → manager approval → HR validation → payroll consumption, with reject, withdraw, and authorized cancellation states. Handle paid, unpaid, hourly, and half-day leave, schedule/holiday overlap, available balances, and effective dates. Configure the leave-year boundary explicitly: Jan–Dec or March–February remains a school decision. Approved retroactive changes after payroll close require an adjustment workflow.

**SOP 13 — Payroll.** Calculate payroll from effective contracts, finalized staff attendance, validated leave, salary advances, staff transport, and security-deposit deductions. Require principal approval before disbursement and segregate preparation/approval permissions according to school policy. Support previews, exceptions, payslips, reversals, and reconciliation. Acceptance fixture: PKR 30,000 confirmation basic with a PKR 30,000 deposit cap produces ten monthly PKR 3,000 deductions and zero in month eleven. Treat deposits as liabilities, not income; apply a versioned approved school policy.

**SOP 14 — Fleet.** Maintain vehicles, seating capacity, registration/insurance/permit expiry fields, driver assignment history, odometer readings, fuel quantity/cost, service bills, and off-road periods. Show who had a vehicle on a given date and its running cost. Prevent conflicting active assignments, invalid odometer regressions without correction approval, and assigning an unavailable vehicle.

**SOP 15 — Transport.** Connect route, stop, pickup time, vehicle, driver, rider, capacity, and approved fares with effective dates. Students generate applicable fee charges; employees generate approved payroll deductions. Preserve historical rates and assignment snapshots. A November fare change must not alter October's posted invoice or payslip. Handle joins, exits, transfers, and midmonth changes using explicit prorating policy.

## 8. Additional modules required for a complete product

**EXT 01 — Courses and learning.** Create/publish courses, sections, lessons, resources, progress rules, and completion status. Link academic subject/class enrollments to Learning accounts and course enrollments through a tested adapter with stable source IDs. Deny access to unpublished or unassigned content. Handle transfer, withdrawal, and resynchronization without duplicate enrollments or lost history. Use one user-facing sign-in where supported; verify the integration rather than assuming it.

**EXT 02 — Homework and assignments.** Teachers publish class-scoped assignments, due dates, attachments, and rubrics. Students submit versions, see late status, and receive feedback. Teachers grade only assigned groups. Keep submission and feedback history, enforce file access and size limits, and apply configured late/resubmission rules.

**EXT 03 — Quizzes, exams, grading, and report cards.** Implement question banks, attempts, time limits, scoring, exam attendance links, manual marking, moderation, approval, release, and corrections. Keep answer keys hidden from student APIs. Distinguish formative Learning scores from official results. Transfer marks only through an explicit mapped and moderated workflow. Guardian/student portals see released results only. Promotion/completion uses approved grade policies and retains history.

**EXT 04 — Student and guardian portals.** Give students their assigned courses, timetable, homework, attendance, and released results. Guardians see only verified linked children, including multiple children/campuses when authorized, with fees, receipts, announcements, and reports. Relationship changes and access removal take effect server-side and clear stale client state.

**EXT 05 — Staff attendance.** Maintain a separate employee register or validated import, schedules, shift/day rules, approved corrections, and monthly finalization. Name the owner and cutoff. Payroll consumes only finalized staff records; student attendance must never drive salary deductions. Reopening a closed period creates audited adjustments.

**EXT 06 — Payments, accounting, and reconciliation.** Implement fee challans, invoices, partial payments, allocations, advances, credits, refunds, expenses, cash/bank records, journals, receivables, payables, trial balance, and campus/company financial reporting through ERPNext. Include period locks, posting dates, reversals, and approval thresholds. Collecting PKR 3,000 against PKR 5,000 leaves PKR 2,000 outstanding in the receipt, student profile, receivables, and ledger. Payment links/providers are adapters enabled only after their actual availability, credentials, signature verification, and reconciliation are tested.

**EXT 07 — Onboarding and customer lifecycle.** Implement resumable setup, invitations, role/campus assignment, demo isolation, module activation prerequisites, and an onboarding checklist. Model independent-school provisioning as a privileged resumable job. Track service plan/trial/access state separately from the school's student-fee ledger. Keep external SaaS payment processing disabled until a provider is configured; do not display simulated payment success as real. Suspension and restoration must preserve records and follow an explicit access/export policy.

Run site provisioning through a restricted operator worker or CLI with fixed validated operations. School users must not receive Bench/database administration credentials or access to a generic command-execution endpoint.

**EXT 08 — Identity, roles, and campus isolation.** Implement the access model in Sections 4–5, including login/logout, invitations, recovery, session revocation, role changes, audit, and verified guardian links. Provide permission administration with protection against self-escalation. Include direct API and upstream endpoint tests across two sites and two campuses.

**EXT 09 — Notifications and approvals.** Provide in-app notifications and a common approval inbox with actionable links. Email/WhatsApp/SMS use configured adapters, verified destinations, preferences/consent where relevant, and deduplicated jobs. Track queued, sent, failed, and retried states. Include B-Form reminders, absence notices, receipts, homework, leave, procurement, payroll, and transport-change events. No external messages are sent by demo/test fixtures.

**EXT 10 — Dashboards and reporting.** Create role-specific dashboards and drill-down reports for registers due, attendance, fee dues/collections, stock, purchases, missed lectures, learning progress, results, payroll, and transport. Reconcile displayed totals to authoritative records and distinguish unmarked, zero, pending, and unavailable data. Show the chosen site/company/campus/session/date scope and export only authorized rows and fields.

**EXT 11 — Imports, exports, and migration.** Support field mapping, dry run, row errors, duplicate handling, resumable imports, stable external IDs, and reconciliation counts. Preserve imported admission/enrollment dates and opening balances with source references; existing students must not be treated as new billable admissions. Treat financial opening balances as controlled accounting entries. Secure exports and protect spreadsheet outputs from formula injection.

**EXT 12 — Operations and reliability.** Implement health/readiness checks, structured redacted logs, job monitoring, per-site backups/restores, migration reporting, deployment runbooks, and failed-job recovery. Document environments, configuration, secret management, scheduled jobs, data retention, and rollback limitations. Test restoring a school to an isolated environment, including private files and required encryption configuration. Implement real infrastructure/configuration needed for supported integrations; label anything blocked or unconfigured honestly.

## 9. Cross-module invariants and pending policy decisions

Preserve these complete workflows:

- Admission → approval → student/enrollment → approved fee plan → invoice → receipt → balanced ledger → guardian view.
- Academic timetable → class register/lecture outcome → monthly attendance/missed-lecture report → principal dashboard.
- Class enrollment → course enrollment → lesson/homework → submission → feedback → moderated official result → released report card.
- Pack definition → purchase receipt of components → supplier return/invoice → sale/delivery → component return → student credit allocation.
- Employee contract → staff attendance → validated leave → transport/advance/deposit deductions → payroll preview → principal approval → disbursement → reconciliation.
- Transport assignment/rate → effective student invoice charge or employee deduction; no duplicate charge and no rewriting posted history.
- Campus transfer → new effective enrollment/assignments → correct future access and billing, with old-campus history retained.

Financial invariants: debits equal credits for every posted accounting transaction; all monetary effects are traceable to source documents; no duplicate payment, invoice, payroll posting, or stock movement after retries. A credit allocation is not cash income. A salary deposit is not fee revenue. Refunds and reversals remain visible.

Record these policy decisions with owner, configured value, effective date, approval, and affected tests: missing SOP 10; urgent purchase approval; eligible fee items for staff/sibling waivers including security charges; billing-generation calendar and due date; leave-year boundary; late/excused attendance reporting; transport prorating and capacity exceptions; payroll proration, advance recovery, deposit changes/refunds; grade/late-submission/promotion rules; closed-period corrections; retention and customer suspension/export behavior.

For local tests, use explicit fixture policies. Production activation must require the affected policy to be set by an authorized school administrator. Missing policies must not block unrelated attendance or learning work.

## 10. Bullet-based module test specifications

All tests below are **planned / not run** until implemented and executed against the actual application. Expand each bullet into executable tests and readable manual cases with IDs, setup, role, steps, exact expected result, and evidence. Include positive, negative, permission, boundary, retry/concurrency, and relevant cross-module cases for every module.

### SOP 01 — Admissions tests

- **[SOP01-001]** Approve one valid application with an existing guardian; create one student, one effective enrollment, and the approved fee-plan assignment. Repeating the same command creates no duplicates.
- **[SOP01-002]** Leave B-Form pending; create one follow-up due seven calendar days after the recorded trigger date, assigned to the responsible person. Completing the document resolves the task; scheduler retries do not duplicate it.
- **[SOP01-003]** Reject invalid DOB/date combinations, unavailable sections, unauthorized discounts, and links to another site's guardian. Unapproved discounts must not change invoice amounts.
- **[SOP01-004]** Import an existing student and process a genuine new admission separately; only the eligible new-admission workflow produces the configured one-time charge. Test denied admission and retry after partial failure.

### SOP 02 — Students tests

- **[SOP02-001]** Read a student profile and reconcile its attendance, subjects, documents, invoices, credits, and results against source records; restricted fields remain hidden from unauthorized roles.
- **[SOP02-002]** Transfer a student from Lahore to Multan on an effective date; future roster and billing change, while previous attendance, results, invoices, and receipts remain linked to Lahore.
- **[SOP02-003]** Exit a student; future ineligible recurring charges stop, historical dues remain collectible, and past records remain available to authorized staff. Test a backdated exit with already-posted invoices through the adjustment workflow.
- **[SOP02-004]** Link two children to one verified guardian, reject an unauthorized child link, and retain promotion/re-enrollment history without duplicating the student identity.

### SOP 03 — Timetable tests

- **[SOP03-001]** Create a valid week and reject overlapping teacher, room, or section assignments, including edits that introduce a collision and simultaneous conflicting saves.
- **[SOP03-002]** Request a substitute for a period; offer only available, eligible teachers and reject a manually forged conflicting assignment.
- **[SOP03-003]** Record delivered, missed, and substituted lectures; the coordinator and VP reports must match the exact underlying period outcomes, including days with no scheduled teaching.
- **[SOP03-004]** Apply holidays and timetable changes by effective date; preserve completed lecture history and restrict changes to authorized coordinators/campuses.

### SOP 04 — Class attendance tests

- **[SOP04-001]** Open an eight-student Grade 7 A draft: all rows initially show Present, but the dashboard still says attendance is not marked. Submit seven Present and one Absent; show 7 present and 1 absent after reload and a new sign-in.
- **[SOP04-002]** Exercise Late, Absent–excused, and Absent–unexcused; totals follow the configured policy. Daily, period, and exam registers cannot overwrite one another.
- **[SOP04-003]** Deny a teacher writing an unassigned class, another campus, an ineligible student, or an unauthorized date through both UI and direct API calls.
- **[SOP04-004]** Double-click, retry after a lost response, and submit concurrently from two sessions; persist one register for its unique scope, return the saved result for the same idempotency key, and reject stale conflicting edits.
- **[SOP04-005]** Correct a submitted row as coordinator with a reason; preserve before/after values, actor, timestamp, and audit linkage. Deny correction without permission/reason.
- **[SOP04-006]** Generate monthly reports and reconcile every total to submitted registers across weekends, holidays, transfer dates, and month boundaries. An unsubmitted draft contributes no attendance.

### SOP 05 — Inventory tests

- **[SOP05-001]** Receive, issue, transfer, and count stock in two campus warehouses; quantities and valuation reconcile to their stock ledger entries and approved adjustments.
- **[SOP05-002]** Invoice tuition or an activity fee; no warehouse balance or stock ledger entry changes.
- **[SOP05-003]** Reject duplicate item codes within their defined scope, invalid units/quantities, unauthorized price changes, and stock issues exceeding available quantity under the configured no-negative-stock policy.
- **[SOP05-004]** Submit a monthly physical count and retry its approved reconciliation; create only one adjustment with an attributable reason and verify cross-campus access denial.

### SOP 06 — Study packs tests

- **[SOP06-001]** Use a fixture pack containing one Book A, one Book B, and two notebooks. Receive ten sets: add 10 A, 10 B, and 20 notebooks; return one complete set: retain 9 A, 9 B, and 18 notebooks.
- **[SOP06-002]** Sell one pack; deduct the correct components once and reconcile selling price, component costs, and valuation without also maintaining a second contradictory pack-stock balance.
- **[SOP06-003]** Return one Book A from a sold pack; only Book A returns to stock and only its approved allocated value becomes credit. Reject an excess return or wrong transaction reference.
- **[SOP06-004]** Change pack composition for future transactions; older receipts, deliveries, and returns retain their original component snapshot. Test insufficient component stock and retry safety.

### SOP 07 — Purchasing tests

- **[SOP07-001]** Run request → approval → order → partial receipt → vendor invoice → payment. Show the correct ordered, received, returned, invoiced, and remaining quantities at each stage.
- **[SOP07-002]** Receive ten sets and return one before invoicing; invoice nine net eligible sets at the fixture price and reconcile the component stock and supplier payable.
- **[SOP07-003]** Reject over-receipt/over-billing outside approved tolerances, duplicate supplier invoice numbers in scope, unauthorized approval, and invalid company/warehouse links.
- **[SOP07-004]** Execute the configured urgent-purchase exception and record its approver/reason. Retry receipt/payment commands, simulate a failed posting, and verify atomicity and traceable reversals.

### SOP 08 — Sales tests

- **[SOP08-001]** Sell a book and a pack with linked delivery and invoice; each stock movement occurs once, including when delivery and invoicing happen separately.
- **[SOP08-002]** Return one component; reconcile stock, credit note, student balance, and accounting without reversing unrelated items.
- **[SOP08-003]** Allocate PKR 3,500 available credit against a PKR 4,600 fee: exactly PKR 1,100 remains due, and the cash-collection report does not increase by PKR 3,500.
- **[SOP08-004]** Reject duplicate/over-applied credits, unauthorized refunds, excess returns, and cross-student allocations. Retry the same sale/return and test concurrent use of one credit balance.

### SOP 09 — Fee configuration tests

- **[SOP09-001]** Preview a mixed class batch with one-time, monthly, waived, sibling, staff, and transport lines. Compare each amount to the effective approved rule and display unresolved policy exceptions before posting.
- **[SOP09-002]** Generate and retry the same monthly batch, including after a worker crash; each eligible student/charge/period produces one invoice obligation and no duplicate one-time admission charge.
- **[SOP09-003]** Change a tariff or waiver with a future effective date; future previews change while posted historical invoices remain unchanged. Reject conflicting active policies.
- **[SOP09-004]** Test month-end, short months, entry/exit dates, payment due dates, discounts, and rounding. Block the affected production charge when the billing calendar or security-charge waiver rule is unconfigured.

### SOP 10 — Academic setup tests — provisional

- **[SOP10-001]** Create Lahore Grade 7 A and Multan Grade 7 A in the same session; allow both while preventing a duplicate within the same defined scope.
- **[SOP10-002]** Assign subjects, classrooms, capacities, and teachers; reject invalid links, overlapping session dates, and over-capacity assignment according to the explicitly configured policy.
- **[SOP10-003]** Start a new academic session and promote enrollments without rewriting prior session classes, attendance, or results. Prevent deleting referenced academic records.
- **[SOP10-004]** Verify access controls and dependent admission/timetable/attendance workflows. Keep original-SOP coverage marked provisional until SOP 10 is supplied and reconciled.

### SOP 11 — Employees and contracts tests

- **[SOP11-001]** Create a contract, probation period, confirmation, and salary revision with effective dates; retain the prior contract/salary history and reject incompatible overlaps.
- **[SOP11-002]** Run fixture midmonth joining/leaving and a salary revision through payroll preview; expected prorated amounts follow the approved policy and are explained line by line.
- **[SOP11-003]** Deny teachers, guardians, students, and unauthorized campus users access to private HR files and salary fields, including direct document and download requests.
- **[SOP11-004]** End employment and revoke applicable access/assignments while preserving payslips and history. Test invalid dates, unauthorized approvals, and repeated contract commands.

### SOP 12 — Time-off tests

- **[SOP12-001]** Submit paid and unpaid leave through manager approval and HR validation; payroll sees only the validated state. Reject self-approval where separation of duties is required.
- **[SOP12-002]** Test half-day/hourly leave, working schedules, holidays, overlapping requests, insufficient balances, and a request spanning the configured leave-year boundary.
- **[SOP12-003]** Withdraw/reject/cancel a request and reconcile entitlement and payroll effects exactly once; concurrent requests cannot overspend one balance.
- **[SOP12-004]** Attempt a retroactive change after payroll closes; route it to an audited adjustment instead of silently altering a posted payslip. Verify employee and campus visibility.

### SOP 13 — Payroll tests

- **[SOP13-001]** Reconcile a preview to approved contracts, finalized staff attendance, validated leave, advance recovery, and staff transport. Show exceptions for missing prerequisites.
- **[SOP13-002]** With the explicit fixture policy, deduct PKR 3,000 for each of ten months against a PKR 30,000 deposit cap; deduct zero in month eleven, and reconcile the PKR 30,000 liability.
- **[SOP13-003]** Require principal approval before disbursement; reject unauthorized approval and duplicate payroll for one employee/period. A retry cannot produce a second payslip, payment, or journal effect.
- **[SOP13-004]** Test joins, exits, unpaid leave, salary revisions, capped deductions, negative-net-pay handling, and rounding. Verify an approved reversal/adjustment preserves the original payroll history and balanced accounts.

### SOP 14 — Fleet tests

- **[SOP14-001]** Assign drivers to a vehicle across dated intervals; the historical lookup returns the correct driver and rejects prohibited overlapping assignments.
- **[SOP14-002]** Record fuel quantities/costs, odometer readings, and service bills; compute running-cost reports from the exact source entries and handle missing/zero-distance data without misleading ratios.
- **[SOP14-003]** Mark a vehicle off-road or unavailable and reject conflicting transport assignment; surface upcoming document expirations without fabricating regulatory rules.
- **[SOP14-004]** Reject unauthorized changes, impossible negative readings, and unexplained odometer regression. Permit an approved correction with history and ensure campus access restrictions apply to exports.

### SOP 15 — Transport tests

- **[SOP15-001]** Assign a student and an employee to approved stops; the student's fare appears once in eligible fee billing and the employee's fare once in payroll deductions.
- **[SOP15-002]** Change the fare effective November 1; November uses the new rate, and October's posted invoice/payslip retains the old rate.
- **[SOP15-003]** Test vehicle capacity, duplicate rider assignment, unavailable vehicle/driver, route/stop eligibility, campus transfer, and start/end-date boundaries. Explicitly apply the approved prorating rule.
- **[SOP15-004]** Retry assignment/rate synchronization and verify no duplicate charge or deduction. Deny unauthorized fare approval and preserve the rate/assignment snapshot behind each billed amount.

### EXT 01 — Courses and learning tests

- **[EXT01-001]** Enroll a class and synchronize it to course enrollment; repeated synchronization creates one mapping per eligible learner/course and preserves progress.
- **[EXT01-002]** Publish lessons and complete the configured learning sequence; progress persists after sign-out and reconciles with the underlying Learning records.
- **[EXT01-003]** Deny unpublished/unassigned course access through pages, direct APIs, resource downloads, and guessed IDs. Verify teacher edit rights are limited to assigned content.
- **[EXT01-004]** Transfer/withdraw a learner and retry a failed integration job; future access follows effective enrollment policy while completed history remains traceable.

### EXT 02 — Homework and assignments tests

- **[EXT02-001]** Publish an assignment to one class, submit student work, and return teacher feedback; only eligible students and teachers see the correct records.
- **[EXT02-002]** Submit before, at, and after the due time across timezone boundaries; apply the configured late/resubmission rule without relying on the browser clock.
- **[EXT02-003]** Upload an allowed attachment, reject prohibited/oversized content, and deny another student's download or submission mutation. Failed upload must not appear as a completed submission.
- **[EXT02-004]** Resubmit and retry a lost response; preserve versions without duplicate attempts, retain feedback history, and show actionable validation/network/conflict states.

### EXT 03 — Assessments and report-card tests

- **[EXT03-001]** Create quizzes/exams with scoring and attempt rules; verify automatic scoring, manual marking, absent status, weighted totals, boundaries, and rounding against fixture calculations.
- **[EXT03-002]** Reject extra attempts, expired submissions, unauthorized grading, and answer-key leakage in student responses, page data, and exports.
- **[EXT03-003]** Moderate and approve official marks before release; students/guardians cannot see unreleased results. After release, report cards match the approved source marks and grading policy.
- **[EXT03-004]** Synchronize a Learning score twice; create no duplicate official mark and require the defined moderation step. Correct a released result through an audited revision and retain prior versions.

### EXT 04 — Student and guardian portal tests

- **[EXT04-001]** Sign in as a guardian with two verified children; switching children shows each child's authorized courses, attendance, dues, receipts, and released results.
- **[EXT04-002]** Guess another child/student's IDs in every relevant API, attachment, print, and export route; return no private data, including from cached responses.
- **[EXT04-003]** Remove a guardian relationship or withdraw a student; access changes take effect in the server and active frontend session according to the effective policy.
- **[EXT04-004]** Verify mobile navigation, keyboard access, loading/empty states, failed requests, and session expiry. No unpublished grades or staff-only finance/HR fields appear.

### EXT 05 — Staff-attendance tests

- **[EXT05-001]** Enter/import employee attendance and reconcile it to schedules, validated leave, and approved corrections; duplicate imports do not duplicate workdays or hours.
- **[EXT05-002]** Finalize a month and verify payroll consumes the exact approved staff records. Student attendance changes have no payroll effect.
- **[EXT05-003]** Reject unauthorized edits and edits to a closed period; an approved reopening or adjustment has an actor, reason, changed values, and downstream reconciliation.
- **[EXT05-004]** Test joining/leaving boundaries, overnight schedules if enabled, half days, missing days, and imports containing invalid employees or campus assignments.

### EXT 06 — Payments and accounting tests

- **[EXT06-001]** Post a PKR 5,000 fee invoice, collect PKR 3,000, and verify one receipt and PKR 2,000 due in every view. For the no-tax fixture, invoice posting debits receivables 5,000 and credits fee income 5,000; payment debits cash/bank 3,000 and credits receivables 3,000.
- **[EXT06-002]** Retry payment after a lost response, double-submit it, and replay a provider webhook; produce one financial effect. Reject an invalid signature, changed-payload reuse of an idempotency key, and cross-student allocation.
- **[EXT06-003]** Exercise advance payment, partial allocation, credit, refund, cancellation, expense, and reversal. Reconcile subledgers, cash/bank, trial balance, and campus/company totals; debits must equal credits.
- **[EXT06-004]** Enforce closed-period and approval rules; reject unauthorized postings and invalid company/cost-center combinations. A receipt must not be issued as successful when posting failed.

### EXT 07 — Onboarding and customer-lifecycle tests

- **[EXT07-001]** Resume onboarding after reload/interruption and complete campus setup → eight sample students → first attendance. Show the correct role-based next action and persist progress.
- **[EXT07-002]** Repeat provisioning/invitation requests after a worker failure; create one school site and one intended invitation per identity, without leaking secrets or enabling self-escalation.
- **[EXT07-003]** Verify sample data cannot create production invoices, send external messages, or contaminate real school reports. Existing-student imports must not create admission charges.
- **[EXT07-004]** Activate modules only when their required configuration is complete. Test trial/access-state changes, authorized suspension/restoration, and the configured export policy without deleting school records or mixing SaaS charges with student fees.

### EXT 08 — Identity and isolation tests

- **[EXT08-001]** Test sign-in, logout, session expiry/revocation, invitation reuse/expiry, recovery, CSRF protection, and authentication throttling; revoked sessions must fail server-side.
- **[EXT08-002]** Use two independent sites and Lahore/Multan campuses. For every role, test allowed and denied reads, mutations, search, lists, reports, exports, file downloads, realtime channels, background operations, and upstream standard routes.
- **[EXT08-003]** Change IDs, campus parameters, filters, and nested record references directly; deny cross-scope access and mass-assigned privileges. Test revocation while a page remains open.
- **[EXT08-004]** Prevent self-escalation and unauthorized support access. Inspect audit events and logs for the correct actor/scope without passwords, tokens, or private file contents.

### EXT 09 — Notifications and approvals tests

- **[EXT09-001]** Generate a B-Form reminder, absence notice, receipt notification, and approval task from committed source events; target only the correct authorized user/guardian.
- **[EXT09-002]** Fail a provider request and retry the job; retain the original successful business transaction, expose delivery state, and avoid duplicate provider sends where supported by provider idempotency.
- **[EXT09-003]** Verify verified destinations, configured preferences, role-limited approval actions, expired/reassigned approvals, and links that re-check authorization when opened.
- **[EXT09-004]** Run all demo/automated tests with local sinks or sandbox adapters; assert no real external messages. An unconfigured provider produces a visible unavailable state, not fabricated delivery success.

### EXT 10 — Dashboard and reporting tests

- **[EXT10-001]** Compare each dashboard metric to its filtered source rows, including monthly attendance, missed lectures, outstanding fees, actual cash collections, stock valuation, payroll, and transport charges.
- **[EXT10-002]** Verify head-office authorized totals equal the relevant campus totals, with consistent periods/currency and no duplicate transferred-student or cross-company counting.
- **[EXT10-003]** Switch campus while a previous request is slow; old data cannot overwrite the new scope. Logout and role changes clear private cached results.
- **[EXT10-004]** Export with filters and reconcile row counts/totals; enforce row/field permissions and distinguish zero, unmarked, pending, and stale/unavailable data in screens and printouts.

### EXT 11 — Import, export, and migration tests

- **[EXT11-001]** Dry-run a class list with valid rows, duplicate external IDs, missing columns, invalid DOBs, and mixed-campus records; show row-level errors before changes are committed.
- **[EXT11-002]** Interrupt and resume an import; retries neither duplicate students/guardians nor lose accepted-row provenance. Reconcile input, accepted, rejected, and skipped counts.
- **[EXT11-003]** Import existing enrollments and approved opening balances; do not recreate admission fees or use direct unbalanced ledger writes. Check original dates and historical links.
- **[EXT11-004]** Export authorized records only, protect spreadsheet formula-leading cells, and test file-size/row limits. Migrate a representative prior schema and verify IDs, private-file links, history, and financial totals survive.

### EXT 12 — Operations and reliability tests

- **[EXT12-001]** Restore one site's database and private files into an isolated environment; verify sign-in, student history, balances, attachments, and tenant separation. Record measured recovery time and data-loss window against agreed targets.
- **[EXT12-002]** Test worker restart, outbox recovery, failed-job retry, scheduler outage, and dependency unavailability. Committed commands remain durable and retries do not duplicate business effects.
- **[EXT12-003]** Apply the release to a representative existing database; verify migrations, application startup, health/readiness, and the documented recovery procedure. Do not treat a code rollback as automatically reversing a data migration.
- **[EXT12-004]** Run declared small-school and multi-campus load profiles; capture hardware, software versions, dataset, concurrency, errors, and latency percentiles. Inspect query counts, slow reports, and background queue lag before making capacity claims.

## 11. Documentation required for every module

Create `docs/modules/01-admissions.md` through `15-transport.md`, preserving the names/indexes above, and `docs/modules/ext01-courses.md` through `ext12-operations.md`. Use matching files under `docs/testing/`. Each module document must contain these readable bullets:

- **Purpose:** the school task and who uses it.
- **Source and status:** source requirement IDs; confirmed behavior, provisional requirement, or pending school policy.
- **Roles:** who can view, edit, submit, approve, correct, cancel, export, and see private fields; required campus/company scope.
- **Workflow:** entry point, prerequisites, main steps, state transitions, exception paths, and expected saved result.
- **Data:** authoritative entities/DocTypes, relationships, unique constraints, effective dates, retention, and historical behavior.
- **Backend:** endpoints/commands, validated fields, response/error contracts, services, adapters, transaction boundaries, idempotency, and jobs.
- **Frontend:** feature paths, routes, pages, components, forms, accessibility, loading/empty/error/conflict states, and cache invalidation.
- **Integrations:** upstream mapping, emitted/consumed events, retries, reconciliation, and failure behavior.
- **Business rules:** approved policies, calculation examples, rounding, edge cases, and unresolved decisions with owners.
- **Tests:** linked case IDs for unit, integration, API/permission, frontend, and end-to-end checks appropriate to the module.
- **Manual verification:** fixture data, account/role, exact steps, visible expected result, and persistence check after reload.
- **Operations:** configuration, monitoring, support diagnostics, audit events, recovery/rollback considerations, and known limitations.
- **Evidence:** actual commands, environment/version or commit, timestamp, pass/fail/not-run status, logs/screenshots/report links, and outstanding failures. Never label a planned case as passed.

Every testing document uses this case format, written as bullets:

```text
- Test ID: SOP04-001
- Requirement: submitted daily attendance survives reload and sign-in
- Level: API integration + browser end-to-end
- Role and scope: teacher assigned to Lahore / Grade 7 A
- Preconditions: eight enrolled students; no submitted register for the school date
- Steps: open register; mark one absent; submit; reload; sign out/in; open dashboard
- Expected UI: "Grade 7 A saved · 7 present, 1 absent"
- Expected persistence: one submitted register; seven present rows; one absent row
- Expected side effects: one audit event; correct scoped dashboard; no draft counted
- Negative companion: another campus's teacher cannot read or change the register
- Retry companion: repeating the same command returns the original result
- Evidence: exact test command/report, version, timestamp, and observed result
- Status: NOT RUN until executed
```

Also deliver an architecture overview with diagrams, role/permission matrix, entity ownership map, API contract catalog, design tokens/component guide, migration and seed instructions, deployment and restore runbooks, and a concise school-admin onboarding guide.

Maintain `docs/requirements-traceability.md` with one row per requirement: source/index → requirement ID → backend owner/path → frontend route/path → test IDs → evidence → status. Use distinct statuses for documented, implemented, tested, blocked, and provisional. All 15 indexed areas must appear; SOP 10 must retain its source limitation until resolved.

## 12. Verification strategy and execution order

Use meaningful tests for the risks in this application:

- Pure unit tests for fee/deposit/proration/grade calculations, eligibility, state transitions, and permission policies.
- Frappe integration tests on disposable test sites with the selected upstream applications installed; use real database/document transactions for financial, stock, attendance, and payroll assertions.
- Contract tests for Daymark APIs and each upstream adapter; schema drift must fail visibly.
- Vue component tests for forms, registers, errors, accessibility behavior, and context changes; use a compatible test runner such as Vitest and Vue Test Utils.
- Playwright end-to-end tests for the complete school journeys, including reload/sign-in persistence and separate roles/sites. At least the golden workflows must run against the real test backend, not mocked success responses.
- Security tests for direct and nested object access, upstream routes, exports, attachments, CSRF, session revocation, uploads, and cache isolation.
- Targeted load tests and backup/restore tests. Synthetic fixtures and notification sinks are mandatory in automated environments.

Frappe provides a [site-based test runner](https://docs.frappe.io/framework/user/en/testing). Implement real root scripts for linting, type checks, unit/component tests, integration tests, end-to-end tests, and build. Document the exact commands and prerequisites that work in the delivered repository, including the dedicated test-site name. Do not list non-existent scripts as verified commands. CI should create disposable test environments and never execute fixtures against production sites.

Proposed capacity acceptance profiles, to be measured rather than advertised as existing capability:

- Small school: 100 active students with representative staff/guardian workflows.
- Group pilot: 20 campuses, 1,000 active students per campus, and 100 concurrent attendance users on a declared staging configuration.
- Initial performance budgets: p95 ordinary list/detail reads under 500 ms and attendance submissions under 1 second at the backend under the declared profile; zero incorrect/duplicate writes or scope leaks. Report full-request user experience separately. Process large imports and reports asynchronously with visible progress and cancellation where safe.
- If measured results miss the proposed budgets, profile and fix meaningful bottlenecks, or document a revised justified capacity target. Never invent benchmark results.

Implement in dependency order while retaining the entire scope:

1. **Inspection and foundation:** source gaps, compatible versions, ownership/role matrices, repository structure, environments, migrations, typed API client, session/campus policies, test fixtures, and initial CI.
2. **First complete school day:** onboarding, academic basics, admissions/student roster, attendance, and a persistent principal dashboard. Demonstrate the eight-student 7/1 scenario end to end.
3. **Finance and academic operations:** fee rules, invoices, receipts, accounting, timetables, exams/results, and guardian access. Demonstrate PKR 5,000 → PKR 3,000 paid → PKR 2,000 due with ledger reconciliation.
4. **Learning:** courses, enrollment mapping, lessons, homework, quiz/assessment integration, feedback, and released report cards through the unified portals.
5. **Stock and commerce:** inventory, packs, purchasing, sales, component returns, and the PKR 3,500 credit against PKR 4,600 fee example.
6. **People and transport:** employees, separate staff attendance, leave, payroll, fleet, routes, effective fares, and the ten-month deposit scenario.
7. **Release verification:** all permissions, two-site/two-campus isolation, full workflow tests, reports/imports, a11y/responsiveness, performance evidence, recovery drill, source reconciliation, and completed module docs.

A milestone is a working vertical slice through frontend, API, permissions, persistence, and tests. Do not stop after the first milestone while reporting the full product complete. Keep progress and unresolved dependencies explicit; if the environment prevents a required check, mark that check NOT RUN with the concrete blocker and continue unaffected work.

## 13. Completion criteria and handoff

The product is ready for the agreed pilot only when the applicable modules operate end to end, financial and stock invariants reconcile, cross-site/campus access tests pass, critical flows survive retries and reloads, and the school policies needed by the enabled modules are approved/configured.

Require all of the following:

- Functional frontend and backend for every in-scope requirement, with persisted records and real role enforcement.
- Passing meaningful unit, integration, contract, component, security, and end-to-end checks for the implemented scope; recorded evidence for the required load and recovery tests.
- No fake dashboard totals, unconnected primary actions, placeholder success handlers, simulated real payments, or swallowed errors in production flows.
- A reviewed migration path, repeatable environment setup, synthetic seed/demo workflow, operational runbooks, and complete bullet-based module/test documents.
- Source and policy gaps remain visible. A provisional SOP 10 or an unreviewed original document cannot become “fully verified” merely because implementation tests pass.
- No production publication, customer communication, or use of real payment/messaging credentials without the relevant task authorization and configured environment. Local/sandbox verification should proceed normally.

Finish with a concise handoff containing: what works; the architecture selected; how to start the application; how to sign into the synthetic demo; exact verified test commands/results; links to each module's documentation and evidence; unresolved requirements/policies/integrations; and the next concrete action for any blocker. Report actual completion, not aspirational coverage.

Begin by inspecting the target workspace and available references, recording the architecture/version/source decisions, and implementing the first complete vertical slice. Continue through the remaining scope with the same standard of evidence.

