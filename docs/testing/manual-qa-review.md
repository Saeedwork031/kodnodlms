# Daymark completion review

**Review date: 3 December 2026. Verdict: the local implementation is substantial, but all details are not fully fulfilled and complete QA is not signed off. It must not be described as perfect or 100 percent complete.**

## What was verified in this review

- All **773 recorded source/test/configuration files** match the 1 December tested checkpoint, with no additional files in the same source scope. Source SHA-256: `bd052d5b15d94136226cf3270881c33591bf21824e4fc2157f04531336f64fa0`.
- The recorded complete native run is **194 passed in 465.045 seconds**. Other recorded evidence includes 17 domain tests, 17 frontend tests, 21 browser journeys, 710 authorization checks and 12 security smoke tests. These are **1 December results**, not newly rerun tests on 3 December. See [verification](verification.md) and [source checkpoint](evidence/release-source.json).
- The requirement matrix has **110 rows: 94 IMPLEMENTED with narrower linked checks, 10 TESTED, 4 PROVISIONAL and 2 BLOCKED for their provider portions**. These are requirement labels, not 110 full acceptance passes and not module completion percentages. [Traceability](../requirements-traceability.md).
- All 27 modules have local implementation/documentation, but module presence and passing selected tests do not prove every workflow, permission combination, concurrency case, production dependency or original SOP requirement is complete.
- Both checked local entry points were not reachable during this review. The test environment must be started/verified before new manual UI execution. No fresh live module QA pass is claimed.
- **No application records, policies, users or demo/seed values were created or modified by this review.** The existing local demo/test databases already contain explicitly synthetic fixtures from earlier engineering tests.
- Your manual QA starts at **0/110 acceptance cases Done and 0/27 module sign-offs** because no user acceptance results have been recorded. This does not erase the existing automated QA evidence.

## Known completion gaps and boundaries

- **Original requirements:** original Library/SOP/HTML source reconciliation is incomplete; SOP 10 is provisional. Real-school policies need explicit approval.
- **Purchasing:** full cancellation/reversal UI and supplier return/refund after invoicing are not delivered. Urgent policies exist; their existence does not complete those remaining flows.
- **Sales/student lifecycle:** general sale cancellation, bulk promotion and historical transfer repair are not enabled. Confirm whether these are required scope before full sign-off; do not report an unsupported path as tested.
- **Fleet/reporting:** unexpected same-vehicle driver handover needs a dedicated flow; dedicated fleet-cost exports and automatic cross-site network reports are not delivered. Historical calendar handling does have targeted tests.
- **Resources/pilot bounds:** PNG/JPEG private images and text lessons are supported; PDF/audio resources, overnight shifts, serialized/batched stock and broader currency/timezone operation are not enabled. UI full-catalog counts and pack-version lists have declared 500-item/version limits.
- **External providers:** gateway/webhook payment processing, real bank transfer and outbound email/SMS/WhatsApp delivery are unconfigured. Native cash/bank recording and in-app notices are implemented; they do not prove external settlement/delivery.
- **Scale:** the 100-user one-second submission target failed at p95 26.858 seconds. The later four-teacher local run passed its budget, but does not satisfy the 100-user case or mixed-role staging load.
- **Remaining release QA:** full accessibility/five-person usability, fresh-machine bootstrap, remote CI, hosted routing/HTTPS/database TLS/supervision/monitoring, off-host recovery, approved RTO/RPO and distribution review remain outstanding. [Release conditions](../operations/release-readiness.md).

Some listed items are deliberate pilot limits, not proof of a bug. They still prevent an unqualified claim that every possible workflow is complete. Any narrower accepted scope must be written and approved separately from a test pass.

## Every module and your current manual status

| Order | Module | Local implementation and specific QA limit | Your manual status |
| --- | --- | --- | --- |
| 01 | [EXT07 Onboarding and school lifecycle](manual-qa.md#ext07) | Production hosting, arbitrary installation-stage interruption and real SaaS charging are not verified. Operator-only steps remain Undone until witnessed. | UNDONE — no manual sign-off |
| 02 | [EXT08 Identity and campus isolation](manual-qa.md#ext08) | Full throttle-boundary and realtime-channel testing are not certified. Owner recovery requires the trusted console procedure. | UNDONE — no manual sign-off |
| 03 | [SOP10 Academic setup](manual-qa.md#sop10) | Original SOP 10 is missing; all four source requirements remain provisional even if these UI checks pass. | UNDONE — no manual sign-off |
| 04 | [SOP01 Admissions](manual-qa.md#sop01) | Automatic fee assignment cannot be accepted until the applicable fee policy exists and the end-to-end charge is checked. Original school admission rules still need approval. | UNDONE — no manual sign-off |
| 05 | [SOP02 Student records and lifecycle](manual-qa.md#sop02) | Bulk promotion and historical transfer repair are not enabled. Promotion, profile reconciliation and historical exits require their linked modules to be ready. | UNDONE — no manual sign-off |
| 06 | [SOP03 Timetable and substitutes](manual-qa.md#sop03) | Two-request concurrency has prior evidence; your manual run is separate. Half-day/hourly leave without a timeslot conservatively blocks that teacher for the day. | UNDONE — no manual sign-off |
| 07 | [SOP04 Class attendance](manual-qa.md#sop04) | The 100-concurrent-user one-second submission target failed previously. Four-user local results do not complete group-capacity QA. | UNDONE — no manual sign-off |
| 08 | [SOP09 Fee rules and billing](manual-qa.md#sop09) | Real school tariff/security/waiver rules and large-batch throughput still need approval/verification. External payment collection is a separate blocked capability. | UNDONE — no manual sign-off |
| 09 | [EXT06 Payments and accounting](manual-qa.md#ext06) | Provider part of EXT06-002 is blocked. Latest request-history UI is bounded; statutory/tax/account policies and external bank/provider behavior are not certified. | UNDONE — no manual sign-off |
| 10 | [SOP05 Inventory](manual-qa.md#sop05) | Only whole-number, unbatched/unserialized stock is enabled. Full-catalog UI counts are limited to 500 items. | UNDONE — no manual sign-off |
| 11 | [SOP06 Study packs](manual-qa.md#sop06) | The version overview is capped at 500 versions. Purchase/sale/return steps require their related modules. | UNDONE — no manual sign-off |
| 12 | [SOP07 Purchasing](manual-qa.md#sop07) | Post-invoice supplier returns/refunds and complete cancellation/reversal UI are incomplete; tax/multi-currency and simultaneous receipt/payment coverage remain outside verified acceptance. | UNDONE — no manual sign-off |
| 13 | [SOP08 Sales and returns](manual-qa.md#sop08) | General sale cancellation, broader print variants and production provider refunds are not enabled. | UNDONE — no manual sign-off |
| 14 | [SOP11 Employees and contracts](manual-qa.md#sop11) | Inter-company employee transfer is not enabled. Employment and salary rules require real school approval. | UNDONE — no manual sign-off |
| 15 | [SOP12 Time off](manual-qa.md#sop12) | Independent manager and validator are required; one shared administrator account cannot prove this workflow. Closed payroll changes need the separate correction flow. | UNDONE — no manual sign-off |
| 16 | [EXT05 Staff attendance](manual-qa.md#ext05) | Overnight shifts and broad simultaneous staff-edit permutations are not enabled/verified. Do not fake completed months or attendance to force payroll. | UNDONE — no manual sign-off |
| 17 | [SOP13 Payroll](manual-qa.md#sop13) | Real tax/statutory review, bank integration, account-remapping amendments and full concurrent payroll/recovery permutations remain unverified. Historical multi-month cases need an approved dataset, not fabricated dates. | UNDONE — no manual sign-off |
| 18 | [SOP14 Fleet](manual-qa.md#sop14) | Unexpected same-vehicle driver handover needs a dedicated atomic flow; planned dated succession is supported. Fleet-cost reporting/export coverage is limited. | UNDONE — no manual sign-off |
| 19 | [SOP15 Transport](manual-qa.md#sop15) | Production delivery of transport messages is unconfigured. Broad replacement/financial edge cases require manual evidence before sign-off. | UNDONE — no manual sign-off |
| 20 | [EXT01 Courses and learning](manual-qa.md#ext01) | Text lessons and private homework images are the supported resources. Broader resource types remain outside the delivered course flow; prior course browser/concurrency tests exist but do not replace your QA. | UNDONE — no manual sign-off |
| 21 | [EXT02 Homework and assignments](manual-qa.md#ext02) | Only PNG/JPEG within the configured size/pixel limits is enabled. PDF/audio and the complete concurrent/upload/browser permutation matrix are not verified. | UNDONE — no manual sign-off |
| 22 | [EXT03 Quizzes, exams and report cards](manual-qa.md#ext03) | Deferred make-up exams need a separate approved policy; production expiry scaling and all simultaneous correction permutations are unverified. | UNDONE — no manual sign-off |
| 23 | [EXT04 Student and guardian portals](manual-qa.md#ext04) | Complete screen-reader QA, printed exports and an approved graduated-student retention policy remain unverified. | UNDONE — no manual sign-off |
| 24 | [EXT09 Notifications and approvals](manual-qa.md#ext09) | Provider part of EXT09-002 is blocked. External destinations, consent, provider callbacks and provider-idempotency tests are not implemented/verified. | UNDONE — no manual sign-off |
| 25 | [EXT10 Dashboards and reports](manual-qa.md#ext10) | Dedicated fleet-cost export and automatic cross-site network reporting are not delivered. Report semantics and export/print usability need school sign-off. | UNDONE — no manual sign-off |
| 26 | [EXT11 Imports, exports and migration](manual-qa.md#ext11) | Current imports support Students, Staff Attendance and Opening Balances. Unseen legacy formats and original school database migration are not certified. | UNDONE — no manual sign-off |
| 27 | [EXT12 Operations and reliability](manual-qa.md#ext12) | Production deployment, clean-machine bootstrap, remote CI, mixed-role load, full accessibility/usability, off-host recovery and approved RTO/RPO remain unverified. | UNDONE — no manual sign-off |

## Start testing

- Follow [the module-by-module walkthrough](manual-qa.md), beginning with environment/setup/access, then the dependent school workflows.
- Record each result in [the 110-case manual sign-off tracker](manual-qa-signoff.md). No checkbox has been pre-marked.
- After a case, report its ID, Done/Undone, actual result and evidence. A single successful case does not mark the entire module Done.
- Keep engineering test history and your manual acceptance status separate. Re-test a changed module and its affected downstream cases before accepting the new build.
