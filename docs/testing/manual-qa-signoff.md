# Daymark manual QA sign off

Started 3 December 2026. **No manual case is marked Done.** Historical automated passes remain in [verification](verification.md); the 110 entries below are your separate acceptance record. [Follow the step-by-step walkthrough](manual-qa.md).

- Mark `[x]` only after you run and verify the exact case, and change that case’s `UNDONE` label to `DONE`. Otherwise keep `[ ]` and `UNDONE`, stating Not run, Failed, or Blocked.
- Module status is separate and is not calculated automatically by this Markdown file. Change it only after every required gate passes. You can also send a case ID, result and evidence in chat to have that specific entry updated.
- Each case needs actual outcome/evidence, tested build/site/campus/role, tester and date. Blank results are intentional; they are not claimed passes.
- Fixed numerical examples quoted below come from the original supplied acceptance requirements. They are not new school data or actual measured balances. If the exact fixture is not approved/available on the isolated QA site, keep that case Undone — Blocked. A different value does not silently satisfy an exact numeric acceptance case.
- A module remains Undone until all its required cases, walkthrough, C1–C5 checks and dependencies pass. A partial/local acceptance may be recorded with its limited scope but must not be labelled full QA Done.


<a id="ext07"></a>

## EXT07 Onboarding and school lifecycle

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Onboarding and school lifecycle](manual-qa.md#ext07).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT07-001 — UNDONE.** Resume onboarding after reload/interruption and complete campus setup → eight sample students → first attendance. Show the correct role-based next action and persist progress.
  - Steps and expected assertions: [EXT07-001](ext07-onboarding-customer-lifecycle.md#ext07-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT07-002 — UNDONE.** Repeat provisioning/invitation requests after a worker failure; create one school site and one intended invitation per identity, without leaking secrets or enabling self-escalation.
  - Steps and expected assertions: [EXT07-002](ext07-onboarding-customer-lifecycle.md#ext07-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT07-003 — UNDONE.** Verify sample data cannot create production invoices, send external messages, or contaminate real school reports. Existing-student imports must not create admission charges.
  - Steps and expected assertions: [EXT07-003](ext07-onboarding-customer-lifecycle.md#ext07-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT07-004 — UNDONE.** Activate modules only when their required configuration is complete. Test trial/access-state changes, authorized suspension/restoration, and the configured export policy without deleting school records or mixing SaaS charges with student fees.
  - Steps and expected assertions: [EXT07-004](ext07-onboarding-customer-lifecycle.md#ext07-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Production hosting, arbitrary installation-stage interruption and real SaaS charging are not verified. Operator-only steps remain Undone until witnessed.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext08"></a>

## EXT08 Identity and campus isolation

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Identity and campus isolation](manual-qa.md#ext08).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT08-001 — UNDONE.** Test sign-in, logout, session expiry/revocation, invitation reuse/expiry, recovery, CSRF protection, and authentication throttling; revoked sessions must fail server-side.
  - Steps and expected assertions: [EXT08-001](ext08-identity-campus-isolation.md#ext08-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT08-002 — UNDONE.** Use two independent sites and Lahore/Multan campuses. For every role, test allowed and denied reads, mutations, search, lists, reports, exports, file downloads, realtime channels, background operations, and upstream standard routes.
  - Steps and expected assertions: [EXT08-002](ext08-identity-campus-isolation.md#ext08-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT08-003 — UNDONE.** Change IDs, campus parameters, filters, and nested record references directly; deny cross-scope access and mass-assigned privileges. Test revocation while a page remains open.
  - Steps and expected assertions: [EXT08-003](ext08-identity-campus-isolation.md#ext08-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT08-004 — UNDONE.** Prevent self-escalation and unauthorized support access. Inspect audit events and logs for the correct actor/scope without passwords, tokens, or private file contents.
  - Steps and expected assertions: [EXT08-004](ext08-identity-campus-isolation.md#ext08-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Full throttle-boundary and realtime-channel testing are not certified. Owner recovery requires the trusted console procedure.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop10"></a>

## SOP10 Academic setup

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Academic setup](manual-qa.md#sop10).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP10-001 — UNDONE.** Create Lahore Grade 7 A and Multan Grade 7 A in the same session; allow both while preventing a duplicate within the same defined scope.
  - Steps and expected assertions: [SOP10-001](10-academic-setup-provisional.md#sop10-001).
  - Reason: Blocked — original SOP 10 is missing; any technical UI pass is provisional.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP10-002 — UNDONE.** Assign subjects, classrooms, capacities, and teachers; reject invalid links, overlapping session dates, and over-capacity assignment according to the explicitly configured policy.
  - Steps and expected assertions: [SOP10-002](10-academic-setup-provisional.md#sop10-002).
  - Reason: Blocked — original SOP 10 is missing; any technical UI pass is provisional.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP10-003 — UNDONE.** Start a new academic session and promote enrollments without rewriting prior session classes, attendance, or results. Prevent deleting referenced academic records.
  - Steps and expected assertions: [SOP10-003](10-academic-setup-provisional.md#sop10-003).
  - Reason: Blocked — original SOP 10 is missing; any technical UI pass is provisional.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP10-004 — UNDONE.** Verify access controls and dependent admission/timetable/attendance workflows. Keep original-SOP coverage marked provisional until SOP 10 is supplied and reconciled.
  - Steps and expected assertions: [SOP10-004](10-academic-setup-provisional.md#sop10-004).
  - Reason: Blocked — original SOP 10 is missing; any technical UI pass is provisional.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Original SOP 10 is missing; all four source requirements remain provisional even if these UI checks pass.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop01"></a>

## SOP01 Admissions

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Admissions](manual-qa.md#sop01).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP01-001 — UNDONE.** Approve one valid application with an existing guardian; create one student, one effective enrollment, and the approved fee-plan assignment. Repeating the same command creates no duplicates.
  - Steps and expected assertions: [SOP01-001](01-admissions.md#sop01-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP01-002 — UNDONE.** Leave B-Form pending; create one follow-up due seven calendar days after the recorded trigger date, assigned to the responsible person. Completing the document resolves the task; scheduler retries do not duplicate it.
  - Steps and expected assertions: [SOP01-002](01-admissions.md#sop01-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP01-003 — UNDONE.** Reject invalid DOB/date combinations, unavailable sections, unauthorized discounts, and links to another site's guardian. Unapproved discounts must not change invoice amounts.
  - Steps and expected assertions: [SOP01-003](01-admissions.md#sop01-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP01-004 — UNDONE.** Import an existing student and process a genuine new admission separately; only the eligible new-admission workflow produces the configured one-time charge. Test denied admission and retry after partial failure.
  - Steps and expected assertions: [SOP01-004](01-admissions.md#sop01-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Automatic fee assignment cannot be accepted until the applicable fee policy exists and the end-to-end charge is checked. Original school admission rules still need approval.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop02"></a>

## SOP02 Student records and lifecycle

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Student records and lifecycle](manual-qa.md#sop02).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP02-001 — UNDONE.** Read a student profile and reconcile its attendance, subjects, documents, invoices, credits, and results against source records; restricted fields remain hidden from unauthorized roles.
  - Steps and expected assertions: [SOP02-001](02-students.md#sop02-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP02-002 — UNDONE.** Transfer a student from Lahore to Multan on an effective date; future roster and billing change, while previous attendance, results, invoices, and receipts remain linked to Lahore.
  - Steps and expected assertions: [SOP02-002](02-students.md#sop02-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP02-003 — UNDONE.** Exit a student; future ineligible recurring charges stop, historical dues remain collectible, and past records remain available to authorized staff. Test a backdated exit with already-posted invoices through the adjustment workflow.
  - Steps and expected assertions: [SOP02-003](02-students.md#sop02-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP02-004 — UNDONE.** Link two children to one verified guardian, reject an unauthorized child link, and retain promotion/re-enrollment history without duplicating the student identity.
  - Steps and expected assertions: [SOP02-004](02-students.md#sop02-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Bulk promotion and historical transfer repair are not enabled. Promotion, profile reconciliation and historical exits require their linked modules to be ready.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop03"></a>

## SOP03 Timetable and substitutes

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Timetable and substitutes](manual-qa.md#sop03).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP03-001 — UNDONE.** Create a valid week and reject overlapping teacher, room, or section assignments, including edits that introduce a collision and simultaneous conflicting saves.
  - Steps and expected assertions: [SOP03-001](03-timetable.md#sop03-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP03-002 — UNDONE.** Request a substitute for a period; offer only available, eligible teachers and reject a manually forged conflicting assignment.
  - Steps and expected assertions: [SOP03-002](03-timetable.md#sop03-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP03-003 — UNDONE.** Record delivered, missed, and substituted lectures; the coordinator and VP reports must match the exact underlying period outcomes, including days with no scheduled teaching.
  - Steps and expected assertions: [SOP03-003](03-timetable.md#sop03-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP03-004 — UNDONE.** Apply holidays and timetable changes by effective date; preserve completed lecture history and restrict changes to authorized coordinators/campuses.
  - Steps and expected assertions: [SOP03-004](03-timetable.md#sop03-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Two-request concurrency has prior evidence; your manual run is separate. Half-day/hourly leave without a timeslot conservatively blocks that teacher for the day.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop04"></a>

## SOP04 Class attendance

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Class attendance](manual-qa.md#sop04).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP04-001 — UNDONE.** Open an eight-student Grade 7 A draft: all rows initially show Present, but the dashboard still says attendance is not marked. Submit seven Present and one Absent; show 7 present and 1 absent after reload and a new sign-in.
  - Steps and expected assertions: [SOP04-001](04-class-attendance.md#sop04-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP04-002 — UNDONE.** Exercise Late, Absent–excused, and Absent–unexcused; totals follow the configured policy. Daily, period, and exam registers cannot overwrite one another.
  - Steps and expected assertions: [SOP04-002](04-class-attendance.md#sop04-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP04-003 — UNDONE.** Deny a teacher writing an unassigned class, another campus, an ineligible student, or an unauthorized date through both UI and direct API calls.
  - Steps and expected assertions: [SOP04-003](04-class-attendance.md#sop04-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP04-004 — UNDONE.** Double-click, retry after a lost response, and submit concurrently from two sessions; persist one register for its unique scope, return the saved result for the same idempotency key, and reject stale conflicting edits.
  - Steps and expected assertions: [SOP04-004](04-class-attendance.md#sop04-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP04-005 — UNDONE.** Correct a submitted row as coordinator with a reason; preserve before/after values, actor, timestamp, and audit linkage. Deny correction without permission/reason.
  - Steps and expected assertions: [SOP04-005](04-class-attendance.md#sop04-005).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP04-006 — UNDONE.** Generate monthly reports and reconcile every total to submitted registers across weekends, holidays, transfer dates, and month boundaries. An unsubmitted draft contributes no attendance.
  - Steps and expected assertions: [SOP04-006](04-class-attendance.md#sop04-006).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** The 100-concurrent-user one-second submission target failed previously. Four-user local results do not complete group-capacity QA.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop09"></a>

## SOP09 Fee rules and billing

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Fee rules and billing](manual-qa.md#sop09).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP09-001 — UNDONE.** Preview a mixed class batch with one-time, monthly, waived, sibling, staff, and transport lines. Compare each amount to the effective approved rule and display unresolved policy exceptions before posting.
  - Steps and expected assertions: [SOP09-001](09-fee-configuration.md#sop09-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP09-002 — UNDONE.** Generate and retry the same monthly batch, including after a worker crash; each eligible student/charge/period produces one invoice obligation and no duplicate one-time admission charge.
  - Steps and expected assertions: [SOP09-002](09-fee-configuration.md#sop09-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP09-003 — UNDONE.** Change a tariff or waiver with a future effective date; future previews change while posted historical invoices remain unchanged. Reject conflicting active policies.
  - Steps and expected assertions: [SOP09-003](09-fee-configuration.md#sop09-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP09-004 — UNDONE.** Test month-end, short months, entry/exit dates, payment due dates, discounts, and rounding. Block the affected production charge when the billing calendar or security-charge waiver rule is unconfigured.
  - Steps and expected assertions: [SOP09-004](09-fee-configuration.md#sop09-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Real school tariff/security/waiver rules and large-batch throughput still need approval/verification. External payment collection is a separate blocked capability.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext06"></a>

## EXT06 Payments and accounting

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Payments and accounting](manual-qa.md#ext06).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT06-001 — UNDONE.** Post a PKR 5,000 fee invoice, collect PKR 3,000, and verify one receipt and PKR 2,000 due in every view. For the no-tax fixture, invoice posting debits receivables 5,000 and credits fee income 5,000; payment debits cash/bank 3,000 and credits receivables 3,000.
  - Steps and expected assertions: [EXT06-001](ext06-payments-accounting.md#ext06-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT06-002 — UNDONE.** Retry payment after a lost response, double-submit it, and replay a provider webhook; produce one financial effect. Reject an invalid signature, changed-payload reuse of an idempotency key, and cross-student allocation.
  - Steps and expected assertions: [EXT06-002](ext06-payments-accounting.md#ext06-002).
  - Reason: Blocked — external provider portion is not configured; local portion still requires manual testing.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT06-003 — UNDONE.** Exercise advance payment, partial allocation, credit, refund, cancellation, expense, and reversal. Reconcile subledgers, cash/bank, trial balance, and campus/company totals; debits must equal credits.
  - Steps and expected assertions: [EXT06-003](ext06-payments-accounting.md#ext06-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT06-004 — UNDONE.** Enforce closed-period and approval rules; reject unauthorized postings and invalid company/cost-center combinations. A receipt must not be issued as successful when posting failed.
  - Steps and expected assertions: [EXT06-004](ext06-payments-accounting.md#ext06-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Provider part of EXT06-002 is blocked. Latest request-history UI is bounded; statutory/tax/account policies and external bank/provider behavior are not certified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop05"></a>

## SOP05 Inventory

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Inventory](manual-qa.md#sop05).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP05-001 — UNDONE.** Receive, issue, transfer, and count stock in two campus warehouses; quantities and valuation reconcile to their stock ledger entries and approved adjustments.
  - Steps and expected assertions: [SOP05-001](05-inventory.md#sop05-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP05-002 — UNDONE.** Invoice tuition or an activity fee; no warehouse balance or stock ledger entry changes.
  - Steps and expected assertions: [SOP05-002](05-inventory.md#sop05-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP05-003 — UNDONE.** Reject duplicate item codes within their defined scope, invalid units/quantities, unauthorized price changes, and stock issues exceeding available quantity under the configured no-negative-stock policy.
  - Steps and expected assertions: [SOP05-003](05-inventory.md#sop05-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP05-004 — UNDONE.** Submit a monthly physical count and retry its approved reconciliation; create only one adjustment with an attributable reason and verify cross-campus access denial.
  - Steps and expected assertions: [SOP05-004](05-inventory.md#sop05-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Only whole-number, unbatched/unserialized stock is enabled. Full-catalog UI counts are limited to 500 items.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop06"></a>

## SOP06 Study packs

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Study packs](manual-qa.md#sop06).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP06-001 — UNDONE.** Use a fixture pack containing one Book A, one Book B, and two notebooks. Receive ten sets: add 10 A, 10 B, and 20 notebooks; return one complete set: retain 9 A, 9 B, and 18 notebooks.
  - Steps and expected assertions: [SOP06-001](06-study-packs.md#sop06-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP06-002 — UNDONE.** Sell one pack; deduct the correct components once and reconcile selling price, component costs, and valuation without also maintaining a second contradictory pack-stock balance.
  - Steps and expected assertions: [SOP06-002](06-study-packs.md#sop06-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP06-003 — UNDONE.** Return one Book A from a sold pack; only Book A returns to stock and only its approved allocated value becomes credit. Reject an excess return or wrong transaction reference.
  - Steps and expected assertions: [SOP06-003](06-study-packs.md#sop06-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP06-004 — UNDONE.** Change pack composition for future transactions; older receipts, deliveries, and returns retain their original component snapshot. Test insufficient component stock and retry safety.
  - Steps and expected assertions: [SOP06-004](06-study-packs.md#sop06-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** The version overview is capped at 500 versions. Purchase/sale/return steps require their related modules.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop07"></a>

## SOP07 Purchasing

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Purchasing](manual-qa.md#sop07).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP07-001 — UNDONE.** Run request → approval → order → partial receipt → vendor invoice → payment. Show the correct ordered, received, returned, invoiced, and remaining quantities at each stage.
  - Steps and expected assertions: [SOP07-001](07-purchasing.md#sop07-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP07-002 — UNDONE.** Receive ten sets and return one before invoicing; invoice nine net eligible sets at the fixture price and reconcile the component stock and supplier payable.
  - Steps and expected assertions: [SOP07-002](07-purchasing.md#sop07-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP07-003 — UNDONE.** Reject over-receipt/over-billing outside approved tolerances, duplicate supplier invoice numbers in scope, unauthorized approval, and invalid company/warehouse links.
  - Steps and expected assertions: [SOP07-003](07-purchasing.md#sop07-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP07-004 — UNDONE.** Execute the configured urgent-purchase exception and record its approver/reason. Retry receipt/payment commands, simulate a failed posting, and verify atomicity and traceable reversals.
  - Steps and expected assertions: [SOP07-004](07-purchasing.md#sop07-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Post-invoice supplier returns/refunds and complete cancellation/reversal UI are incomplete; tax/multi-currency and simultaneous receipt/payment coverage remain outside verified acceptance.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop08"></a>

## SOP08 Sales and returns

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Sales and returns](manual-qa.md#sop08).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP08-001 — UNDONE.** Sell a book and a pack with linked delivery and invoice; each stock movement occurs once, including when delivery and invoicing happen separately.
  - Steps and expected assertions: [SOP08-001](08-sales.md#sop08-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP08-002 — UNDONE.** Return one component; reconcile stock, credit note, student balance, and accounting without reversing unrelated items.
  - Steps and expected assertions: [SOP08-002](08-sales.md#sop08-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP08-003 — UNDONE.** Allocate PKR 3,500 available credit against a PKR 4,600 fee: exactly PKR 1,100 remains due, and the cash-collection report does not increase by PKR 3,500.
  - Steps and expected assertions: [SOP08-003](08-sales.md#sop08-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP08-004 — UNDONE.** Reject duplicate/over-applied credits, unauthorized refunds, excess returns, and cross-student allocations. Retry the same sale/return and test concurrent use of one credit balance.
  - Steps and expected assertions: [SOP08-004](08-sales.md#sop08-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** General sale cancellation, broader print variants and production provider refunds are not enabled.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop11"></a>

## SOP11 Employees and contracts

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Employees and contracts](manual-qa.md#sop11).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP11-001 — UNDONE.** Create a contract, probation period, confirmation, and salary revision with effective dates; retain the prior contract/salary history and reject incompatible overlaps.
  - Steps and expected assertions: [SOP11-001](11-employees-contracts.md#sop11-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP11-002 — UNDONE.** Run fixture midmonth joining/leaving and a salary revision through payroll preview; expected prorated amounts follow the approved policy and are explained line by line.
  - Steps and expected assertions: [SOP11-002](11-employees-contracts.md#sop11-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP11-003 — UNDONE.** Deny teachers, guardians, students, and unauthorized campus users access to private HR files and salary fields, including direct document and download requests.
  - Steps and expected assertions: [SOP11-003](11-employees-contracts.md#sop11-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP11-004 — UNDONE.** End employment and revoke applicable access/assignments while preserving payslips and history. Test invalid dates, unauthorized approvals, and repeated contract commands.
  - Steps and expected assertions: [SOP11-004](11-employees-contracts.md#sop11-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Inter-company employee transfer is not enabled. Employment and salary rules require real school approval.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop12"></a>

## SOP12 Time off

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Time off](manual-qa.md#sop12).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP12-001 — UNDONE.** Submit paid and unpaid leave through manager approval and HR validation; payroll sees only the validated state. Reject self-approval where separation of duties is required.
  - Steps and expected assertions: [SOP12-001](12-time-off.md#sop12-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP12-002 — UNDONE.** Test half-day/hourly leave, working schedules, holidays, overlapping requests, insufficient balances, and a request spanning the configured leave-year boundary.
  - Steps and expected assertions: [SOP12-002](12-time-off.md#sop12-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP12-003 — UNDONE.** Withdraw/reject/cancel a request and reconcile entitlement and payroll effects exactly once; concurrent requests cannot overspend one balance.
  - Steps and expected assertions: [SOP12-003](12-time-off.md#sop12-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP12-004 — UNDONE.** Attempt a retroactive change after payroll closes; route it to an audited adjustment instead of silently altering a posted payslip. Verify employee and campus visibility.
  - Steps and expected assertions: [SOP12-004](12-time-off.md#sop12-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Independent manager and validator are required; one shared administrator account cannot prove this workflow. Closed payroll changes need the separate correction flow.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext05"></a>

## EXT05 Staff attendance

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Staff attendance](manual-qa.md#ext05).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT05-001 — UNDONE.** Enter/import employee attendance and reconcile it to schedules, validated leave, and approved corrections; duplicate imports do not duplicate workdays or hours.
  - Steps and expected assertions: [EXT05-001](ext05-staff-attendance.md#ext05-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT05-002 — UNDONE.** Finalize a month and verify payroll consumes the exact approved staff records. Student attendance changes have no payroll effect.
  - Steps and expected assertions: [EXT05-002](ext05-staff-attendance.md#ext05-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT05-003 — UNDONE.** Reject unauthorized edits and edits to a closed period; an approved reopening or adjustment has an actor, reason, changed values, and downstream reconciliation.
  - Steps and expected assertions: [EXT05-003](ext05-staff-attendance.md#ext05-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT05-004 — UNDONE.** Test joining/leaving boundaries, overnight schedules if enabled, half days, missing days, and imports containing invalid employees or campus assignments.
  - Steps and expected assertions: [EXT05-004](ext05-staff-attendance.md#ext05-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Overnight shifts and broad simultaneous staff-edit permutations are not enabled/verified. Do not fake completed months or attendance to force payroll.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop13"></a>

## SOP13 Payroll

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Payroll](manual-qa.md#sop13).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP13-001 — UNDONE.** Reconcile a preview to approved contracts, finalized staff attendance, validated leave, advance recovery, and staff transport. Show exceptions for missing prerequisites.
  - Steps and expected assertions: [SOP13-001](13-payroll.md#sop13-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP13-002 — UNDONE.** With the explicit fixture policy, deduct PKR 3,000 for each of ten months against a PKR 30,000 deposit cap; deduct zero in month eleven, and reconcile the PKR 30,000 liability.
  - Steps and expected assertions: [SOP13-002](13-payroll.md#sop13-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP13-003 — UNDONE.** Require principal approval before disbursement; reject unauthorized approval and duplicate payroll for one employee/period. A retry cannot produce a second payslip, payment, or journal effect.
  - Steps and expected assertions: [SOP13-003](13-payroll.md#sop13-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP13-004 — UNDONE.** Test joins, exits, unpaid leave, salary revisions, capped deductions, negative-net-pay handling, and rounding. Verify an approved reversal/adjustment preserves the original payroll history and balanced accounts.
  - Steps and expected assertions: [SOP13-004](13-payroll.md#sop13-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Real tax/statutory review, bank integration, account-remapping amendments and full concurrent payroll/recovery permutations remain unverified. Historical multi-month cases need an approved dataset, not fabricated dates.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop14"></a>

## SOP14 Fleet

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Fleet](manual-qa.md#sop14).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP14-001 — UNDONE.** Assign drivers to a vehicle across dated intervals; the historical lookup returns the correct driver and rejects prohibited overlapping assignments.
  - Steps and expected assertions: [SOP14-001](14-fleet.md#sop14-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP14-002 — UNDONE.** Record fuel quantities/costs, odometer readings, and service bills; compute running-cost reports from the exact source entries and handle missing/zero-distance data without misleading ratios.
  - Steps and expected assertions: [SOP14-002](14-fleet.md#sop14-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP14-003 — UNDONE.** Mark a vehicle off-road or unavailable and reject conflicting transport assignment; surface upcoming document expirations without fabricating regulatory rules.
  - Steps and expected assertions: [SOP14-003](14-fleet.md#sop14-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP14-004 — UNDONE.** Reject unauthorized changes, impossible negative readings, and unexplained odometer regression. Permit an approved correction with history and ensure campus access restrictions apply to exports.
  - Steps and expected assertions: [SOP14-004](14-fleet.md#sop14-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Unexpected same-vehicle driver handover needs a dedicated atomic flow; planned dated succession is supported. Fleet-cost reporting/export coverage is limited.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="sop15"></a>

## SOP15 Transport

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Transport](manual-qa.md#sop15).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **SOP15-001 — UNDONE.** Assign a student and an employee to approved stops; the student's fare appears once in eligible fee billing and the employee's fare once in payroll deductions.
  - Steps and expected assertions: [SOP15-001](15-transport.md#sop15-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP15-002 — UNDONE.** Change the fare effective November 1; November uses the new rate, and October's posted invoice/payslip retains the old rate.
  - Steps and expected assertions: [SOP15-002](15-transport.md#sop15-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP15-003 — UNDONE.** Test vehicle capacity, duplicate rider assignment, unavailable vehicle/driver, route/stop eligibility, campus transfer, and start/end-date boundaries. Explicitly apply the approved prorating rule.
  - Steps and expected assertions: [SOP15-003](15-transport.md#sop15-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **SOP15-004 — UNDONE.** Retry assignment/rate synchronization and verify no duplicate charge or deduction. Deny unauthorized fare approval and preserve the rate/assignment snapshot behind each billed amount.
  - Steps and expected assertions: [SOP15-004](15-transport.md#sop15-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Production delivery of transport messages is unconfigured. Broad replacement/financial edge cases require manual evidence before sign-off.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext01"></a>

## EXT01 Courses and learning

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Courses and learning](manual-qa.md#ext01).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT01-001 — UNDONE.** Enroll a class and synchronize it to course enrollment; repeated synchronization creates one mapping per eligible learner/course and preserves progress.
  - Steps and expected assertions: [EXT01-001](ext01-courses-learning.md#ext01-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT01-002 — UNDONE.** Publish lessons and complete the configured learning sequence; progress persists after sign-out and reconciles with the underlying Learning records.
  - Steps and expected assertions: [EXT01-002](ext01-courses-learning.md#ext01-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT01-003 — UNDONE.** Deny unpublished/unassigned course access through pages, direct APIs, resource downloads, and guessed IDs. Verify teacher edit rights are limited to assigned content.
  - Steps and expected assertions: [EXT01-003](ext01-courses-learning.md#ext01-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT01-004 — UNDONE.** Transfer/withdraw a learner and retry a failed integration job; future access follows effective enrollment policy while completed history remains traceable.
  - Steps and expected assertions: [EXT01-004](ext01-courses-learning.md#ext01-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Text lessons and private homework images are the supported resources. Broader resource types remain outside the delivered course flow; prior course browser/concurrency tests exist but do not replace your QA.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext02"></a>

## EXT02 Homework and assignments

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Homework and assignments](manual-qa.md#ext02).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT02-001 — UNDONE.** Publish an assignment to one class, submit student work, and return teacher feedback; only eligible students and teachers see the correct records.
  - Steps and expected assertions: [EXT02-001](ext02-homework-assignments.md#ext02-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT02-002 — UNDONE.** Submit before, at, and after the due time across timezone boundaries; apply the configured late/resubmission rule without relying on the browser clock.
  - Steps and expected assertions: [EXT02-002](ext02-homework-assignments.md#ext02-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT02-003 — UNDONE.** Upload an allowed attachment, reject prohibited/oversized content, and deny another student's download or submission mutation. Failed upload must not appear as a completed submission.
  - Steps and expected assertions: [EXT02-003](ext02-homework-assignments.md#ext02-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT02-004 — UNDONE.** Resubmit and retry a lost response; preserve versions without duplicate attempts, retain feedback history, and show actionable validation/network/conflict states.
  - Steps and expected assertions: [EXT02-004](ext02-homework-assignments.md#ext02-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Only PNG/JPEG within the configured size/pixel limits is enabled. PDF/audio and the complete concurrent/upload/browser permutation matrix are not verified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext03"></a>

## EXT03 Quizzes, exams and report cards

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Quizzes, exams and report cards](manual-qa.md#ext03).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT03-001 — UNDONE.** Create quizzes/exams with scoring and attempt rules; verify automatic scoring, manual marking, absent status, weighted totals, boundaries, and rounding against fixture calculations.
  - Steps and expected assertions: [EXT03-001](ext03-assessments-report-cards.md#ext03-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT03-002 — UNDONE.** Reject extra attempts, expired submissions, unauthorized grading, and answer-key leakage in student responses, page data, and exports.
  - Steps and expected assertions: [EXT03-002](ext03-assessments-report-cards.md#ext03-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT03-003 — UNDONE.** Moderate and approve official marks before release; students/guardians cannot see unreleased results. After release, report cards match the approved source marks and grading policy.
  - Steps and expected assertions: [EXT03-003](ext03-assessments-report-cards.md#ext03-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT03-004 — UNDONE.** Synchronize a Learning score twice; create no duplicate official mark and require the defined moderation step. Correct a released result through an audited revision and retain prior versions.
  - Steps and expected assertions: [EXT03-004](ext03-assessments-report-cards.md#ext03-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Deferred make-up exams need a separate approved policy; production expiry scaling and all simultaneous correction permutations are unverified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext04"></a>

## EXT04 Student and guardian portals

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Student and guardian portals](manual-qa.md#ext04).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT04-001 — UNDONE.** Sign in as a guardian with two verified children; switching children shows each child's authorized courses, attendance, dues, receipts, and released results.
  - Steps and expected assertions: [EXT04-001](ext04-student-guardian-portals.md#ext04-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT04-002 — UNDONE.** Guess another child/student's IDs in every relevant API, attachment, print, and export route; return no private data, including from cached responses.
  - Steps and expected assertions: [EXT04-002](ext04-student-guardian-portals.md#ext04-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT04-003 — UNDONE.** Remove a guardian relationship or withdraw a student; access changes take effect in the server and active frontend session according to the effective policy.
  - Steps and expected assertions: [EXT04-003](ext04-student-guardian-portals.md#ext04-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT04-004 — UNDONE.** Verify mobile navigation, keyboard access, loading/empty states, failed requests, and session expiry. No unpublished grades or staff-only finance/HR fields appear.
  - Steps and expected assertions: [EXT04-004](ext04-student-guardian-portals.md#ext04-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Complete screen-reader QA, printed exports and an approved graduated-student retention policy remain unverified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext09"></a>

## EXT09 Notifications and approvals

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Notifications and approvals](manual-qa.md#ext09).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT09-001 — UNDONE.** Generate a B-Form reminder, absence notice, receipt notification, and approval task from committed source events; target only the correct authorized user/guardian.
  - Steps and expected assertions: [EXT09-001](ext09-notifications-approvals.md#ext09-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT09-002 — UNDONE.** Fail a provider request and retry the job; retain the original successful business transaction, expose delivery state, and avoid duplicate provider sends where supported by provider idempotency.
  - Steps and expected assertions: [EXT09-002](ext09-notifications-approvals.md#ext09-002).
  - Reason: Blocked — external provider portion is not configured; local portion still requires manual testing.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT09-003 — UNDONE.** Verify verified destinations, configured preferences, role-limited approval actions, expired/reassigned approvals, and links that re-check authorization when opened.
  - Steps and expected assertions: [EXT09-003](ext09-notifications-approvals.md#ext09-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT09-004 — UNDONE.** Run all demo/automated tests with local sinks or sandbox adapters; assert no real external messages. An unconfigured provider produces a visible unavailable state, not fabricated delivery success.
  - Steps and expected assertions: [EXT09-004](ext09-notifications-approvals.md#ext09-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Provider part of EXT09-002 is blocked. External destinations, consent, provider callbacks and provider-idempotency tests are not implemented/verified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext10"></a>

## EXT10 Dashboards and reports

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Dashboards and reports](manual-qa.md#ext10).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT10-001 — UNDONE.** Compare each dashboard metric to its filtered source rows, including monthly attendance, missed lectures, outstanding fees, actual cash collections, stock valuation, payroll, and transport charges.
  - Steps and expected assertions: [EXT10-001](ext10-dashboards-reporting.md#ext10-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT10-002 — UNDONE.** Verify head-office authorized totals equal the relevant campus totals, with consistent periods/currency and no duplicate transferred-student or cross-company counting.
  - Steps and expected assertions: [EXT10-002](ext10-dashboards-reporting.md#ext10-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT10-003 — UNDONE.** Switch campus while a previous request is slow; old data cannot overwrite the new scope. Logout and role changes clear private cached results.
  - Steps and expected assertions: [EXT10-003](ext10-dashboards-reporting.md#ext10-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT10-004 — UNDONE.** Export with filters and reconcile row counts/totals; enforce row/field permissions and distinguish zero, unmarked, pending, and stale/unavailable data in screens and printouts.
  - Steps and expected assertions: [EXT10-004](ext10-dashboards-reporting.md#ext10-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Dedicated fleet-cost export and automatic cross-site network reporting are not delivered. Report semantics and export/print usability need school sign-off.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext11"></a>

## EXT11 Imports, exports and migration

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Imports, exports and migration](manual-qa.md#ext11).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT11-001 — UNDONE.** Dry-run a class list with valid rows, duplicate external IDs, missing columns, invalid DOBs, and mixed-campus records; show row-level errors before changes are committed.
  - Steps and expected assertions: [EXT11-001](ext11-imports-exports-migration.md#ext11-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT11-002 — UNDONE.** Interrupt and resume an import; retries neither duplicate students/guardians nor lose accepted-row provenance. Reconcile input, accepted, rejected, and skipped counts.
  - Steps and expected assertions: [EXT11-002](ext11-imports-exports-migration.md#ext11-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT11-003 — UNDONE.** Import existing enrollments and approved opening balances; do not recreate admission fees or use direct unbalanced ledger writes. Check original dates and historical links.
  - Steps and expected assertions: [EXT11-003](ext11-imports-exports-migration.md#ext11-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT11-004 — UNDONE.** Export authorized records only, protect spreadsheet formula-leading cells, and test file-size/row limits. Migrate a representative prior schema and verify IDs, private-file links, history, and financial totals survive.
  - Steps and expected assertions: [EXT11-004](ext11-imports-exports-migration.md#ext11-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Current imports support Students, Staff Attendance and Opening Balances. Unseen legacy formats and original school database migration are not certified.
- **Final reviewer / date / accepted scope:** not recorded.

<a id="ext12"></a>

## EXT12 Operations and reliability

- **Module status:** UNDONE.
- **Build / site / campus / tester / date:** not recorded.
- **Approved input reference:** not recorded.
- **Walkthrough:** [Operations and reliability](manual-qa.md#ext12).
- [ ] **C1: Correctness.** Evidence: not recorded.
- [ ] **C2: Reload and new sign-in.** Evidence: not recorded.
- [ ] **C3: Allowed and denied access.** Evidence: not recorded.
- [ ] **C4: Invalid/stale input.** Evidence: not recorded.
- [ ] **C5: Retry, native counts and history.** Evidence: not recorded.

- [ ] **EXT12-001 — UNDONE.** Restore one site's database and private files into an isolated environment; verify sign-in, student history, balances, attachments, and tenant separation. Record measured recovery time and data-loss window against agreed targets.
  - Steps and expected assertions: [EXT12-001](ext12-operations-reliability.md#ext12-001).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT12-002 — UNDONE.** Test worker restart, outbox recovery, failed-job retry, scheduler outage, and dependency unavailability. Committed commands remain durable and retries do not duplicate business effects.
  - Steps and expected assertions: [EXT12-002](ext12-operations-reliability.md#ext12-002).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT12-003 — UNDONE.** Apply the release to a representative existing database; verify migrations, application startup, health/readiness, and the documented recovery procedure. Do not treat a code rollback as automatically reversing a data migration.
  - Steps and expected assertions: [EXT12-003](ext12-operations-reliability.md#ext12-003).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- [ ] **EXT12-004 — UNDONE.** Run declared small-school and multi-campus load profiles; capture hardware, software versions, dataset, concurrency, errors, and latency percentiles. Inspect query counts, slow reports, and background queue lag before making capacity claims.
  - Steps and expected assertions: [EXT12-004](ext12-operations-reliability.md#ext12-004).
  - Reason: Not run.
  - Actual result / source IDs / evidence: not recorded.
  - Role / tester / date: not recorded.

- **Outstanding limitation:** Production deployment, clean-machine bootstrap, remote CI, mixed-role load, full accessibility/usability, off-host recovery and approved RTO/RPO remain unverified.
- **Final reviewer / date / accepted scope:** not recorded.

## Production and complete acceptance gates

- [ ] Original SOPs/Library/HTML reconciled; SOP 10 confirmed. Status: UNDONE — Blocked by missing sources.
- [ ] Real school academic/admission/fee/grade/leave/payroll/transport and retention policies approved. Status: UNDONE — Approval not recorded.
- [ ] Required incomplete purchase/sale/driver/reporting/resource workflows resolved or explicitly scoped by the product owner. Status: UNDONE — Not accepted.
- [ ] Payment provider sandbox, signed callbacks, retries and reconciliation tested. Status: UNDONE — Provider not configured.
- [ ] External email/SMS/WhatsApp destinations, consent, delivery and retries tested. Status: UNDONE — Providers not configured.
- [ ] Required 100-user submission latency and mixed-role staging capacity passed with exact native reconciliation. Status: UNDONE — Recorded 100-user one-second target failed.
- [ ] Full accessibility review and five-person usability study completed. Status: UNDONE — Not run.
- [ ] Fresh-machine setup and remote CI verified. Status: UNDONE — Not run.
- [ ] Hosted HTTPS/trusted routing/database TLS, process supervision and monitoring verified. Status: UNDONE — Not run.
- [ ] Encrypted off-host backups and restore meet approved recovery/retention targets. Status: UNDONE — Targets/hosted rehearsal not approved.
- [ ] Distribution obligations and complete dependency notices reviewed. Status: UNDONE — Release review outstanding.
- [ ] All required manual cases and release defects reviewed and signed off. Status: UNDONE — No manual sign-off received.

## Record a defect without losing the test result

- Case ID:
- Build, site/campus and role:
- Approved input/source record reference:
- Exact reproduction steps:
- Expected result:
- Actual result:
- Redacted evidence:
- Priority, owner and blocking impact:
- Fix reference:
- Retest result, tester and date:

A fix alone does not make the case Done; rerun the affected case and dependent checks before accepting it.
