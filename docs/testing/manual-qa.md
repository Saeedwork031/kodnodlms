# Daymark manual QA walkthrough

Review date: **3 December 2026**. This is an unexecuted manual acceptance checklist. No new school data was added when writing it. The earlier automated evidence is dated 1 December; it does not pre-check any of your manual steps.

## How to mark Done and Undone

- An empty checkbox means **UNDONE**. Check it only after you perform the action, observe the expected result and record evidence. In the sign-off file, also change that case’s text status to DONE; module sign-off is a separate review, not an automatic total.
- **Done** means tested and passed for the named build, role, campus and input. **Undone** means Not run, Failed, or Blocked; write that reason. Failed is not the same as not implemented, and untested is not the same as passed.
- A visible page, a saved form, an automated test count or a module labelled Implemented does not make the complete module QA Done.
- A module is Done only when its walkthrough, common checks, every linked acceptance case and required dependencies pass, with no unresolved acceptance defect. A blocked required feature keeps full-module sign-off Undone. Any explicit scope waiver is recorded separately; it is not a passed test.
- Use the separate [110-case sign-off tracker](manual-qa-signoff.md). It starts with **0 of 110 manual cases Done** and **0 of 27 modules signed off**. Do not replace the historical engineering test results.
- For each completed case record: tester, actual date, build, role, site/campus, approved input reference, actual result, native/source record IDs and a redacted screenshot/report. Never put passwords or full identity documents in the tracker.

## Before the first module

- [ ] **Environment:** have the operator start the existing local database/cache/web/frontend/workers and verify the intended QA site. On 3 December both `127.0.0.1:5177/daymark/` and `127.0.0.1:8017/daymark/` were not reachable. No new live module pass is claimed. Follow [local environment](../operations/local-development.md); do not mark a connection failure as a business-rule failure.
- [ ] **QA target:** use an approved isolated school/site and confirm its campus banner. Existing demo/test sites already contain synthetic fixtures, including load-test data. They are not real school records. Do not run seed scripts or the Add sample students action for this manual review.
- [ ] **Data:** choose an approved anonymized input sheet with expected outcomes and source IDs. Do not invent student names, salaries, tax rates, fee rules, dates or balances. If an input or policy is missing, leave the case Undone — Blocked.
- [ ] **Accounts:** use distinct approved Owner, Principal/reviewer, staff and learner/guardian accounts. Independent approval requires different eligible identities; shared Administrator sessions cannot prove it.
- [ ] **Safety:** record baseline balances/counts and use open eligible periods. Financial/stock/payroll actions are real postings inside the QA site; keep real school data and actual bank/provider actions out of these tests. Preserve history; use approved reversal/recovery, not raw table deletion.
- [ ] **Evidence:** record the build, site/campus, test date and expected input reference before testing. The reviewed source digest is available in [the completion review](manual-qa-review.md).
- [ ] **Dependencies:** work in the order below. If a step needs results from a later module, leave it Undone — Blocked by that dependency and return to it. Do not tick an empty profile or report as correct merely because its source records do not exist yet.

## Common checks required for every module

- **C1 Correctness:** compare the saved fields, IDs, quantities/amounts and state against the approved input and source records. For reports/read-only views, compare displayed data to the authoritative records.
- **C2 Persistence:** reload, sign out and sign in again under the intended role. Expect the same authorized saved result; a draft must remain distinguishable from submitted data.
- **C3 Permissions:** use an allowed role and a denied role/foreign scope. Test direct record links as well as menu visibility. Expect denial without private data disclosure.
- **C4 Invalid/stale input:** exercise the relevant missing/invalid field, wrong relationship or stale revision. Expect a useful error, no partial posting and no fabricated success. For read-only modules, test invalid/unauthorized filters and unavailable records.
- **C5 Retry/history:** use the workflow’s permitted retry for the same action and verify native counts/references; preserve audit/reversal history for consequential commands. The technical tester handles same-idempotency-key network replay. Re-entering a payment with a new key is a new payment, not a retry test. For read-only workflows, check repeat reads/exports preserve scope and source totals.

## Testing order

- 01. [EXT07 — Onboarding and school lifecycle](#ext07)
- 02. [EXT08 — Identity and campus isolation](#ext08)
- 03. [SOP10 — Academic setup](#sop10)
- 04. [SOP01 — Admissions](#sop01)
- 05. [SOP02 — Student records and lifecycle](#sop02)
- 06. [SOP03 — Timetable and substitutes](#sop03)
- 07. [SOP04 — Class attendance](#sop04)
- 08. [SOP09 — Fee rules and billing](#sop09)
- 09. [EXT06 — Payments and accounting](#ext06)
- 10. [SOP05 — Inventory](#sop05)
- 11. [SOP06 — Study packs](#sop06)
- 12. [SOP07 — Purchasing](#sop07)
- 13. [SOP08 — Sales and returns](#sop08)
- 14. [SOP11 — Employees and contracts](#sop11)
- 15. [SOP12 — Time off](#sop12)
- 16. [EXT05 — Staff attendance](#ext05)
- 17. [SOP13 — Payroll](#sop13)
- 18. [SOP14 — Fleet](#sop14)
- 19. [SOP15 — Transport](#sop15)
- 20. [EXT01 — Courses and learning](#ext01)
- 21. [EXT02 — Homework and assignments](#ext02)
- 22. [EXT03 — Quizzes, exams and report cards](#ext03)
- 23. [EXT04 — Student and guardian portals](#ext04)
- 24. [EXT09 — Notifications and approvals](#ext09)
- 25. [EXT10 — Dashboards and reports](#ext10)
- 26. [EXT11 — Imports, exports and migration](#ext11)
- 27. [EXT12 — Operations and reliability](#ext12)

<a id="ext07"></a>

## 01 EXT07 Onboarding and school lifecycle

- **Manual module status: UNDONE — Not run.**
- **Open:** `/setup; /service; /support` under the Daymark app.
- **Test as:** Trusted operator, then Owner; separate Operator account.
- **Prerequisites:** An isolated school/site approved for QA; operator access for provisioning and service changes.
- **Acceptance details:** [EXT07 cases](ext07-onboarding-customer-lifecycle.md) · [record your results](manual-qa-signoff.md#ext07).

- [ ] **Step 1.** Have the operator provision the approved QA school using the provisioning runbook. Record its site and campus IDs. Expect its own database and one intended Owner invitation; no student invoice or SaaS payment.
- [ ] **Step 2.** Accept the Owner invitation once. Sign out and in. Expect the intended school and campus; using the link again must not create another membership.
- [ ] **Step 3.** Check the configured service state, expiry and export policy in School service. These must match the approved setup sheet.
- [ ] **Step 4.** Try enabling an optional module without its prerequisites, then complete the approved prerequisites and activate it. Expect a useful rejection first and saved activation afterward.
- [ ] **Step 5.** Disable and reactivate an optional module. Expect new commands to be denied while disabled, with historical records preserved.
- [ ] **Step 6.** On the isolated QA site, have the operator exercise trial expiry, suspension and restoration. Expect normal work to be denied when restricted; exports follow the chosen export policy.
- [ ] **Step 7.** Grant a separate Operator classroom-only support, then revoke it. Expect classroom reads while granted, no financial/personnel/private-file access, and denial after revocation.
- [ ] **Step 8.** Have the operator demonstrate provisioning checkpoint retry on a disposable target. Expect the same school and invitation, not duplicated records. Do not interrupt the school you are testing.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Production hosting, arbitrary installation-stage interruption and real SaaS charging are not verified. Operator-only steps remain Undone until witnessed.

<a id="ext08"></a>

## 02 EXT08 Identity and campus isolation

- **Manual module status: UNDONE — Not run.**
- **Open:** `/login; /access; /service; /support` under the Daymark app.
- **Test as:** Owner, Teacher, Student, Guardian, Operator; independently scoped campus accounts.
- **Prerequisites:** Distinct approved accounts, two authorized campus fixtures, and a separate site for isolation checks.
- **Acceptance details:** [EXT08 cases](ext08-identity-campus-isolation.md) · [record your results](manual-qa-signoff.md#ext08).

- [ ] **Step 1.** Sign in using each assigned role in separate browser profiles. Verify the correct campus choices and navigation; a single shared Owner account cannot test role restrictions.
- [ ] **Step 2.** Invite an approved non-owner user to the intended campus and role. Accept once; check the role after a new sign-in. A reused or revoked invitation must fail.
- [ ] **Step 3.** As a Teacher, open a known unauthorized campus record URL and financial/personnel routes. Expect denial without private record contents, even when bypassing the navigation.
- [ ] **Step 4.** As Student and Guardian, verify access only to the intended student/children. A known unlinked child must be inaccessible.
- [ ] **Step 5.** Remove an allowed non-owner membership or verified child relationship as Owner. Retry from the already-open affected session. The next server request must deny access; refresh/focus must clear the old data.
- [ ] **Step 6.** Exercise approved account recovery with a separate test account. Confirm the old session stops working, the recovery link works once, and the new password signs in.
- [ ] **Step 7.** Have the technical tester check copied-site cookies, direct native API/Desk routes and a mutation without CSRF using the security runbook. Expected denials must be recorded, not inferred from hidden buttons.
- [ ] **Step 8.** Attempt prohibited self-escalation and owner removal; verify rejection. Test throttling and expiry boundaries in isolation; leave these checks Undone if not actually exercised.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Full throttle-boundary and realtime-channel testing are not certified. Owner recovery requires the trusted console procedure.

<a id="sop10"></a>

## 03 SOP10 Academic setup

- **Manual module status: UNDONE — Not run.**
- **Open:** `/academics; /students` under the Daymark app.
- **Test as:** Owner, Principal, Coordinator.
- **Prerequisites:** School-approved academic dates, weekdays, terms, rooms, subjects and class capacities.
- **Acceptance details:** [SOP10 cases](10-academic-setup-provisional.md) · [record your results](manual-qa-signoff.md#sop10).

- [ ] **Step 1.** Open Academics and record the current session/calendar. Compare dates and working weekdays with the approved school calendar.
- [ ] **Step 2.** Use New academic session to save an approved future session. Expect its own dates/calendar; the current session and prior attendance must remain unchanged.
- [ ] **Step 3.** Try an overlapping session and a term outside its session. Expect rejection without partial records; save a valid term afterward.
- [ ] **Step 4.** Add approved subjects and rooms with capacities. Add a class through Students → Add class, choosing the intended session and program.
- [ ] **Step 5.** Connect an eligible teacher to that class with approved effective dates. Verify the class is available only during the assignment.
- [ ] **Step 6.** Use Change a future school day for an approved holiday. Verify the calendar and timetable constraints; a change conflicting with an existing commitment must be blocked until separately resolved.
- [ ] **Step 7.** Reload and revisit an older class/session. Expect historical dates and IDs to remain intact.
- [ ] **Step 8.** Confirm the final setup against the original SOP 10 before signing off its four requirements. If that source is still missing, leave them Undone with reason Blocked.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Original SOP 10 is missing; all four source requirements remain provisional even if these UI checks pass.

<a id="sop01"></a>

## 04 SOP01 Admissions

- **Manual module status: UNDONE — Awaiting the user's step-by-step signoff.**
- **Open:** Students → select the class → **Add student**.
- **Test as:** Owner/Principal/Coordinator for direct enrollment; Admissions for submission; Teacher for denial.
- **Prerequisites:** Approved session/class/capacity and fee policy only where automatic assignment is configured. Guardian details and documents are optional.
- **Product rule confirmed 2026-12-08:** Documents do not block new or pending admissions. Older policy document lists remain historical records, not approval requirements.
- **Acceptance details:** [SOP01 cases](01-admissions.md) · [record your results](manual-qa-signoff.md#sop01).

- [ ] **Step 1 — Choose the class.** Open Students and select your class. An empty class must say what to do next and show **Add student to this class**. If an application already exists for the student, use **Admissions & approvals** instead of adding a duplicate.
- [ ] **Step 2 — Open the small form.** Click **Add student**. Check that the class is already selected. Enter the approved first name, date of birth and joining date; last name is optional. **Save and enroll** must be visible near the top for an authorized approver.
- [ ] **Step 3 — Check optional sections.** Open and close **Guardian (optional)**, **More details & checks** and **Documents (optional)**. The form must keep your entered details. Do not upload a dummy document to get approval.
- [ ] **Step 4 — Check errors.** Submit with a required field empty, then try a date of birth on/after the joining date. Expect the incorrect field and a useful message to be visible. Correct the value. An unavailable/full class must fail without leaving a student or partial application behind.
- [ ] **Step 5 — Save and enroll.** As Owner/Principal/Coordinator, save one authorized QA student without any document. Expect the class's student list, the selected joining date and one student row. Reload and confirm the row remains. Fee rules still apply if automatic assignment is configured.
- [ ] **Step 6 — Check staff approval.** As Admissions staff, the action must read **Submit for approval**. Submit a separate authorized QA case. Expect **Awaiting approval** and no enrolled student yet. As an approver, open **Review** and use the top **Approve and enroll** button. Expect **Approved** and one student in the selected class after reload.
- [ ] **Step 7 — Check attendance.** From the class list, click **Take this class’s attendance**. On/after the joining date, the enrolled student must appear. Mark the approved test attendance, save, reload, and confirm the status and totals remain correct.
- [ ] **Step 8 — Check optional records.** If needed, upload an approved sanitized PNG/JPEG under **Documents (optional)**; approval must also work with no uploads. If B-Form is deliberately set to Pending under extra details, verify the seven-day follow-up and its Mark received action. Pending follow-ups do not block enrollment.
- [ ] **Step 9 — Check roles and repeats.** Repeating a save with the same command must not create another student. Reject a separate authorized rejection case with a reason. Verify Teacher access to applications is denied. Compare existing-student imports and new admissions after Fees/Imports are tested; only eligible new admissions receive configured new-admission charges.

- [ ] **Module gate:** Complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence. A passing save alone does not mark the whole module Done.
- **Known limit or blocker:** Automatic fee assignment still requires the applicable fee policy. Billing, private-file role checks and the rest of the product need their own module checks.

<a id="sop02"></a>

## 05 SOP02 Student records and lifecycle

- **Manual module status: UNDONE — Not run.**
- **Open:** `/students; /students/:student` under the Daymark app.
- **Test as:** Owner/Principal, Admissions, assigned Teacher; separate reviewer for historical exits.
- **Prerequisites:** An approved student, source/target classes and campuses, and downstream attendance/finance/results when available.
- **Acceptance details:** [SOP02 cases](02-students.md) · [record your results](manual-qa-signoff.md#sop02).

- [ ] **Step 1.** Find the student by name or ID and open the profile. Compare identity, guardian, class and enrollment dates against the source record.
- [ ] **Step 2.** After the related modules are tested, reconcile the profile’s attendance, subjects, private documents, fees, receipts and released results with their source records. Leave this step pending until those records exist.
- [ ] **Step 3.** Test an effective transfer with approved source and destination access. Expect the future roster to change at the effective date while historical source-campus records remain unchanged.
- [ ] **Step 4.** Test an ordinary exit. Expect future eligibility to end and prior invoices/payments/results to remain available; approved outstanding dues must remain collectible.
- [ ] **Step 5.** For a historical exit, preview its affected records, acknowledge retained dues and submit. A different Owner/Principal must review it. Changing the financial snapshot before approval must force a fresh review.
- [ ] **Step 6.** Test readmission using the original identity. Expect a new enrollment history entry, not a second student.
- [ ] **Step 7.** After Exams and the next session are ready, test promotion using the approved passing rule and current released report card. Reject promotion without the required rule/result.
- [ ] **Step 8.** Compare the Owner and assigned Teacher views. Expect private finance/guardian fields to remain restricted and an unassigned/foreign student to be denied.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Bulk promotion and historical transfer repair are not enabled. Promotion, profile reconciliation and historical exits require their linked modules to be ready.

<a id="sop03"></a>

## 06 SOP03 Timetable and substitutes

- **Manual module status: UNDONE — Not run.**
- **Open:** `/timetable` under the Daymark app.
- **Test as:** Coordinator/manager, assigned Teacher.
- **Prerequisites:** Approved class, subject, room, teacher dates, calendar and relevant leave records.
- **Acceptance details:** [SOP03 cases](03-timetable.md) · [record your results](manual-qa-signoff.md#sop03).

- [ ] **Step 1.** Create an approved lesson or weekly series. Verify class, teacher, room, start/end times and dates after reload.
- [ ] **Step 2.** Try overlaps for the same teacher, room and class separately. Each must be rejected without leaving a partially saved weekly series.
- [ ] **Step 3.** Try a holiday, unavailable teacher and room-capacity violation. Expect rejection with the existing timetable unchanged.
- [ ] **Step 4.** Request a substitute. Verify that suggested teachers are eligible and available; a known conflicting or absent teacher must not be accepted.
- [ ] **Step 5.** Reschedule an eligible future lesson. Expect the same lesson identity with an audited revision; completed lessons or lessons with submitted period attendance must not be moved.
- [ ] **Step 6.** As the assigned teacher, record Delivered/Missed/Substituted outcomes. A different unassigned teacher must be denied.
- [ ] **Step 7.** Generate the Lectures report and compare each outcome count to the saved lessons. A date with no scheduled lessons must not be reported as missed.
- [ ] **Step 8.** Have two authorized testers submit a deliberate schedule conflict together in the QA site. Expect one accepted lesson and a conflict for the other; retain both outcomes.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Two-request concurrency has prior evidence; your manual run is separate. Half-day/hourly leave without a timeslot conservatively blocks that teacher for the day.

<a id="sop04"></a>

## 07 SOP04 Class attendance

- **Manual module status: UNDONE — Not run.**
- **Open:** `/attendance; /attendance/monthly` under the Daymark app.
- **Test as:** Assigned Teacher, manager for corrections, unassigned Teacher for denial.
- **Prerequisites:** Approved roster and effective enrollments; working date; scheduled period/exam when applicable.
- **Acceptance details:** [SOP04 cases](04-class-attendance.md) · [record your results](manual-qa-signoff.md#sop04).

- [ ] **Step 1.** Open the selected class and working date. Before saving, confirm it is a draft/unmarked register, even if all rows initially show Present.
- [ ] **Step 2.** Mark the approved attendance sheet and save. Count each status independently; the summary must equal the saved roster, not a guessed example total.
- [ ] **Step 3.** Reload, sign out and sign in again. Expect the same statuses and submitted register identity.
- [ ] **Step 4.** Reopen the saved register and test the permitted retry path. Expect no duplicate submitted register or native attendance rows.
- [ ] **Step 5.** As an authorized manager, correct a row with a reason. Confirm before/after history; deny a missing reason, stale revision or unauthorized correction.
- [ ] **Step 6.** Test daily, scheduled-period and scheduled-exam registers separately. Expect separate identities; a nonexistent exam reference or released-exam edit must be denied.
- [ ] **Step 7.** Approve the school’s Late/Excused percentage policy and reconcile the monthly numerator/denominator against eligible dates. Without a covering policy, expect an unconfigured percentage, not an invented value.
- [ ] **Step 8.** Test holiday, future-date, outside-enrollment and foreign-class cases. Expect correct exclusion/denial. Check the phone layout and a keyboard-only save path.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** The 100-concurrent-user one-second submission target failed previously. Four-user local results do not complete group-capacity QA.

<a id="sop09"></a>

## 08 SOP09 Fee rules and billing

- **Manual module status: UNDONE — Not run.**
- **Open:** `/fees/setup; /fees/policies; /fees` under the Daymark app.
- **Test as:** Owner for finance setup; Owner/Principal for policies; Accountant for billing.
- **Prerequisites:** Approved accounts, class, enrolled student, discounts/relationships, security treatment, billing dates and proration.
- **Acceptance details:** [SOP09 cases](09-fee-configuration.md) · [record your results](manual-qa-signoff.md#sop09).

- [ ] **Step 1.** Open Finance setup as Owner. Map the approved company/accounts/cost center; invalid or foreign-company accounts must be rejected.
- [ ] **Step 2.** Create a policy version using the approved tuition, one-time fees, invoice/due days, proration, discount limits and security treatment. Do not use guessed school rates.
- [ ] **Step 3.** Assign a student plan. Check effective dates and evidence for manual, sibling or staff concessions; invalid relationships/unauthorized discounts must fail.
- [ ] **Step 4.** Preview the billing month. Independently calculate each charge, concession, waiver, eligible day and security-liability amount from the approved rules. Resolve exceptions before posting.
- [ ] **Step 5.** Post reviewed batch and wait for the worker to reach Completed. Verify native invoices/charge sources and that a full waiver does not create a fake cash receipt or zero invoice.
- [ ] **Step 6.** Reload and preview/post the same period again. Expect no duplicated obligation or repeated one-time admission charge.
- [ ] **Step 7.** Create an approved future policy version. Expect prior posted invoices to keep the original rate/source; changed previews must require review again.
- [ ] **Step 8.** Test admission/exit proration, transport integration and restricted Cashier/Teacher permissions after the dependent modules are ready. Future invoice posting must remain blocked until eligible.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Real school tariff/security/waiver rules and large-batch throughput still need approval/verification. External payment collection is a separate blocked capability.

<a id="ext06"></a>

## 09 EXT06 Payments and accounting

- **Manual module status: UNDONE — Not run.**
- **Open:** `/fees; /accounting; /accounting/:request` under the Daymark app.
- **Test as:** Cashier, Accountant, two independent Owner/Principal reviewers where needed.
- **Prerequisites:** Posted student invoice, approved accounts/approval limits and open accounting period.
- **Acceptance details:** [EXT06 cases](ext06-payments-accounting.md) · [record your results](manual-qa-signoff.md#ext06).

- [ ] **Step 1.** Record the invoice’s opening due. Collect an approved partial amount through Fees. Expect due = opening due − confirmed receipt; compare native invoice and receipt references.
- [ ] **Step 2.** Reload and test retry of the same submitted command. Expect one receipt. Attempt an overpayment or wrong-student allocation and verify no balance change.
- [ ] **Step 3.** Record an approved advance and allocate only part of it. Expect remaining advance to reduce by the allocation, with no new cash collection created by the allocation.
- [ ] **Step 4.** Configure the approved accounting policy. Prepare an expense or journal; self-approval must be unavailable and rejected server-side.
- [ ] **Step 5.** Use an independent authorized approver to review/post. Compare the approved accounts, amount and balanced native journal; test the principal approval limit and expiry.
- [ ] **Step 6.** Use separate approved cases for Opening, AdvanceRefund, CreditRefund and Reverse. Verify source references and original dates, remaining refundable balances, independent approval and retained original history.
- [ ] **Step 7.** Test a closed period, changed policy, revoked requester and foreign student/account. Expect rejection without partial postings.
- [ ] **Step 8.** Leave payment-provider/webhook/payment-gateway tests Undone with reason Blocked until a sandbox provider is configured and signatures, retries and reconciliation are actually verified. A manually recorded bank receipt is not a bank transfer.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Provider part of EXT06-002 is blocked. Latest request-history UI is bounded; statutory/tax/account policies and external bank/provider behavior are not certified.

<a id="sop05"></a>

## 10 SOP05 Inventory

- **Manual module status: UNDONE — Not run.**
- **Open:** `/inventory` under the Daymark app.
- **Test as:** Owner/Principal, Inventory, separate count approver.
- **Prerequisites:** Approved campus warehouse, company catalog, unit costs, stock evidence and count date.
- **Acceptance details:** [SOP05 cases](05-inventory.md) · [record your results](manual-qa-signoff.md#sop05).

- [ ] **Step 1.** Configure the campus store and approved catalog items. Check that the warehouse/company/campus mapping and selling prices match the approved sheet.
- [ ] **Step 2.** Record an approved receipt with source reference. Expect stock quantity/value to increase by the native posted quantity and cost; record its voucher ID.
- [ ] **Step 3.** Issue an approved quantity and, where authorized for both campuses, transfer stock. Reconcile source/destination quantities and unchanged company-wide transfer quantity.
- [ ] **Step 4.** Try negative stock, invalid costs and a foreign-company/unauthorized transfer. Expect no stock movement.
- [ ] **Step 5.** Start a physical count, enter observed quantities and submit for review. A different approver must approve; changed stock after the count requires a fresh count/review.
- [ ] **Step 6.** Approve a reorder threshold and target. Expect advice only at/below the threshold, calculated from current stock; advice must not create a purchase order automatically.
- [ ] **Step 7.** Search and page the catalog and transaction selectors. Verify a known later item is discoverable and no unauthorized item appears.
- [ ] **Step 8.** Reload and reconcile the stock history/report to native vouchers. Do not mark a full-catalog count above the supported limit Done.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Only whole-number, unbatched/unserialized stock is enabled. Full-catalog UI counts are limited to 500 items.

<a id="sop06"></a>

## 11 SOP06 Study packs

- **Manual module status: UNDONE — Not run.**
- **Open:** `/study-packs; /purchasing; /sales` under the Daymark app.
- **Test as:** Owner/Principal/Accountant; stock, purchase and sales actors.
- **Prerequisites:** Approved catalog items, component quantities, selling allocations and separate supplier costs.
- **Acceptance details:** [SOP06 cases](06-study-packs.md) · [record your results](manual-qa-signoff.md#sop06).

- [ ] **Step 1.** Build one approved pack version from its exact component sheet. Verify quantity and allocated selling price for every component.
- [ ] **Step 2.** Confirm pack total equals the sum of component quantity × allocated unit price. Supplier costs must remain separate from selling allocations.
- [ ] **Step 3.** Create a purchase request using that version. Verify its expanded quantities and costs before approval and receipt.
- [ ] **Step 4.** Receive the approved number of packs. Expect each native component quantity to increase once; no second contradictory pack-stock balance.
- [ ] **Step 5.** Sell one approved pack through Sales. Verify component deductions and invoice total from the original version.
- [ ] **Step 6.** Return one selected original component. Expect only its eligible quantity and original allocated value to be restored/credited.
- [ ] **Step 7.** Approve a new pack version and compare it with the old sale/return. Historical quantities, allocations and source version must not change.
- [ ] **Step 8.** Try invalid component quantities, unapproved prices and excess returns. Expect rejection with stock/value unchanged; finish the related purchase/sales reconciliation before signing off.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** The version overview is capped at 500 versions. Purchase/sale/return steps require their related modules.

<a id="sop07"></a>

## 12 SOP07 Purchasing

- **Manual module status: UNDONE — Not run.**
- **Open:** `/purchasing; /purchasing/:request` under the Daymark app.
- **Test as:** Procurement/Inventory, different Owner/Principal approver, Accountant.
- **Prerequisites:** Approved supplier, catalog/pack, costs, warehouse, accounting period and urgent policy if used.
- **Acceptance details:** [SOP07 cases](07-purchasing.md) · [record your results](manual-qa-signoff.md#sop07).

- [ ] **Step 1.** Create a supplier/request from the approved purchase sheet. Verify items, quantities, costs, campus and source reference.
- [ ] **Step 2.** Try approving your own request. Expect rejection. Use a different authorized approver; expect exactly one native purchase order.
- [ ] **Step 3.** Receive an approved partial quantity, then the remainder as appropriate. Compare received/outstanding quantities and warehouse stock after each receipt.
- [ ] **Step 4.** Before invoicing, return an eligible unbilled quantity. Expect stock and unbilled quantities to reduce while original receipts remain in history.
- [ ] **Step 5.** Invoice only net eligible received quantities. Independently calculate the supplier invoice from approved costs; reject over-receipt and over-billing.
- [ ] **Step 6.** Record an approved partial/full supplier payment and reconcile unpaid balance. Supplier payments must not appear as student cash collections.
- [ ] **Step 7.** Test rejection and an urgent request under the approved limit. Urgent status must not bypass independent approval; changed/disabled urgent policy must block stale approval.
- [ ] **Step 8.** Check retries and simultaneous receipt/payment cases with technical assistance. Mark post-invoice supplier return/refund and full cancellation-chain requirements Undone where needed; their full school UI workflow is not delivered.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Post-invoice supplier returns/refunds and complete cancellation/reversal UI are incomplete; tax/multi-currency and simultaneous receipt/payment coverage remain outside verified acceptance.

<a id="sop08"></a>

## 13 SOP08 Sales and returns

- **Manual module status: UNDONE — Not run.**
- **Open:** `/sales; /sales/:sale; /fees` under the Daymark app.
- **Test as:** Cashier/Accountant, Inventory for delivery-only, authorized return/credit approver.
- **Prerequisites:** Approved student, available stock/pack, selling price and posted invoice where credit allocation is tested.
- **Acceptance details:** [SOP08 cases](08-sales.md) · [record your results](manual-qa-signoff.md#sop08).

- [ ] **Step 1.** Select the approved student and item/pack, verify quantities and approved prices, and post delivery with the intended invoice choice.
- [ ] **Step 2.** Compare stock reduction and native delivery/invoice IDs. If delivery-only was selected, invoice it later and ensure quantities are not billed twice.
- [ ] **Step 3.** Return an eligible component from the original sale. Verify returned stock and credit note are linked and use the original price allocation.
- [ ] **Step 4.** Attempt a return above the remaining original quantity and a wrong-student/campus reference. Expect no stock/credit change.
- [ ] **Step 5.** Allocate an approved portion of credit to an unpaid invoice for the same student. Expect due to reduce by that allocation and unused credit to remain accurate.
- [ ] **Step 6.** Check Collections before/after the allocation. Credit allocation must not increase cash receipts.
- [ ] **Step 7.** Test same-command retry and, with technical help, simultaneous attempts to consume the same credit. Expect no overspending or duplicate effect.
- [ ] **Step 8.** Use Accounting for an independently approved eligible credit refund. Preserve the sale, return, credit and reversal references; do not assume a general sale-cancellation button exists.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** General sale cancellation, broader print variants and production provider refunds are not enabled.

<a id="sop11"></a>

## 14 SOP11 Employees and contracts

- **Manual module status: UNDONE — Not run.**
- **Open:** `/employees; /employees/:employee` under the Daymark app.
- **Test as:** HR, independent Owner/Principal, linked employee/Teacher for restricted views.
- **Prerequisites:** Approved staff policy, employment dates, manager, salary/contract and private document requirements.
- **Acceptance details:** [SOP11 cases](11-employees-contracts.md) · [record your results](manual-qa-signoff.md#sop11).

- [ ] **Step 1.** Approve the dated staff policy against the school’s actual rule. Verify calendar, leave year, daily hours and deposit settings before creating dependent records.
- [ ] **Step 2.** Create the approved employee with employment dates and manager. Verify its native Employee ID and effective holiday-list assignment.
- [ ] **Step 3.** Propose the initial contract/probation. Compare the exact amounts and dates with the approved input; the proposer and affected employee must not approve it.
- [ ] **Step 4.** Approve using a different authorized reviewer. Reload and confirm active contract terms and retained proposal/review history.
- [ ] **Step 5.** Test confirmation or a later approved revision. Expect a new dated history record; finalized historical periods must not be silently rewritten.
- [ ] **Step 6.** Upload an approved personnel image. Verify authorized HR access, denied Teacher/Student/Guardian access and continued denial via a copied private link.
- [ ] **Step 7.** Use an approved exit case. Verify effective teaching/employment permissions end on the required date, with historical employee/payroll data retained.
- [ ] **Step 8.** After future academic/staff setup, inspect the next holiday-list assignment and an older employment date. Expect the future calendar and historical calendar to remain distinct.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Inter-company employee transfer is not enabled. Employment and salary rules require real school approval.

<a id="sop12"></a>

## 15 SOP12 Time off

- **Manual module status: UNDONE — Not run.**
- **Open:** `/leave` under the Daymark app.
- **Test as:** Employee, assigned manager, separate HR/Owner/Principal validator.
- **Prerequisites:** Employee policy/calendar/entitlement, open period, independent reviewers and approved leave scenario.
- **Acceptance details:** [SOP12 cases](12-time-off.md) · [record your results](manual-qa-signoff.md#sop12).

- [ ] **Step 1.** Open the employee balance. Reconcile allocated, validated, reserved and available days with approved policy and existing requests.
- [ ] **Step 2.** Request approved paid/unpaid full-day leave. Check eligible dates and holiday exclusion; Pending should reserve paid entitlement where applicable.
- [ ] **Step 3.** Approve as the assigned manager. Expect Manager Approved only; it must not yet be treated as validated payroll leave.
- [ ] **Step 4.** Validate as a different eligible HR/Owner/Principal actor. Verify the native leave record and linked staff attendance effects.
- [ ] **Step 5.** Test half-day and hourly cases separately. Verify exact consumed time and remaining attendance hours; an hourly request must not fabricate a full-day absence.
- [ ] **Step 6.** Test overlap, insufficient balance, cross-leave-year dates and outside-employment dates. Expect rejection or an instruction to split the request without consuming excess entitlement.
- [ ] **Step 7.** Withdraw or reject an eligible pending request, and separately cancel a validated request through the permitted flow. Verify reserved/consumed entitlement and only linked attendance are restored correctly.
- [ ] **Step 8.** After payroll, try changing a closed source period. Expect denial. Use two independent requests to verify concurrent balance reservation with technical assistance.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Independent manager and validator are required; one shared administrator account cannot prove this workflow. Closed payroll changes need the separate correction flow.

<a id="ext05"></a>

## 16 EXT05 Staff attendance

- **Manual module status: UNDONE — Not run.**
- **Open:** `/staff-attendance` under the Daymark app.
- **Test as:** HR, Owner/Principal for finalization.
- **Prerequisites:** Approved employee calendar, contracts, actual attendance sheet, validated leave and a completed month for finalization.
- **Acceptance details:** [EXT05 cases](ext05-staff-attendance.md) · [record your results](manual-qa-signoff.md#ext05).

- [ ] **Step 1.** Choose the working date and click Open register. Confirm the staff roster excludes ineligible employment dates and is separate from student attendance.
- [ ] **Step 2.** Enter the approved Present/Absent/Half Day statuses and hours. Save staff register, reload and reconcile native staff attendance IDs.
- [ ] **Step 3.** Change the date selector without opening it. Verify save remains disabled until the new date is loaded; an old revision must not be applied to a different date.
- [ ] **Step 4.** Correct an eligible row with the required reason. Check amendment history; leave-owned rows must follow the leave correction rules.
- [ ] **Step 5.** Use Review month for a completed period. Compare all working dates, validated leave, contracts and missing-entry warnings with the approved attendance sheet.
- [ ] **Step 6.** Try finalizing with missing/unreviewed inputs, then resolve them and finalize as Owner/Principal. Expect a retained monthly snapshot; an incomplete/future month must not finalize.
- [ ] **Step 7.** Reopen an eligible unpaid finalized month with a reason and verify the retained prior snapshot. After payroll closes it, reopening must be denied.
- [ ] **Step 8.** Test Teacher/Student/Guardian access and the staff CSV import. Expect role denial and no duplicate workdays on import retry.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Overnight shifts and broad simultaneous staff-edit permutations are not enabled/verified. Do not fake completed months or attendance to force payroll.

<a id="sop13"></a>

## 17 SOP13 Payroll

- **Manual module status: UNDONE — Not run.**
- **Open:** `/payroll; /payroll/:run; /payslips` under the Daymark app.
- **Test as:** HR preparer, independent Owner/Principal approver, authorized payer, linked employee.
- **Prerequisites:** Approved contracts/accounts/deposit/tax/proration, finalized staff month, validated leave and transport/advance inputs.
- **Acceptance details:** [SOP13 cases](13-payroll.md) · [record your results](manual-qa-signoff.md#sop13).

- [ ] **Step 1.** Check payroll configuration against approved accounts, payment/deposit timing and school rules. If any real tax/withholding decision is missing, leave payroll acceptance Undone.
- [ ] **Step 2.** Choose a completed finalized month and Load approved staff. Review contracts, joining/exit dates, attendance, validated leave, transport and advances.
- [ ] **Step 3.** Prepare payroll preview. Independently calculate gross, each deduction, withholding and net per employee; resolve any difference before approval.
- [ ] **Step 4.** Try self-approval and approval after a changed source preview. Expect rejection. An independent eligible reviewer must approve and post matching native slips/accrual.
- [ ] **Step 5.** Post the approved payroll payment as the authorized payer. Reconcile paid totals, liabilities and native journal balance. This records payment; it does not send a real bank transfer.
- [ ] **Step 6.** As the linked employee, open/print the own payslip, including on a phone. Another employee, Student or Guardian must not access it.
- [ ] **Step 7.** Test approved advances, later corrections, joining/exit and deposit-cap cases using authorized period data. Verify lifetime deposit stops at the configured cap and does not restart after a return.
- [ ] **Step 8.** Use an independently reviewed eligible deposit return and dependency-ordered reversal case. Verify source payroll, employee liability and retained history; closed or dependent source changes must be blocked.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Real tax/statutory review, bank integration, account-remapping amendments and full concurrent payroll/recovery permutations remain unverified. Historical multi-month cases need an approved dataset, not fabricated dates.

<a id="sop14"></a>

## 18 SOP14 Fleet

- **Manual module status: UNDONE — Not run.**
- **Open:** `/fleet; /fleet/:vehicle` under the Daymark app.
- **Test as:** Transport manager, Owner/Principal reviewer.
- **Prerequisites:** Approved vehicle identity, capacity, document dates, driver employment and source fuel/service bills.
- **Acceptance details:** [SOP14 cases](14-fleet.md) · [record your results](manual-qa-signoff.md#sop14).

- [ ] **Step 1.** Add the approved vehicle. Verify capacity, availability and document-expiry dates after reload.
- [ ] **Step 2.** Assign an employed driver for the approved interval. Reject overlapping drivers, dates outside employment and missing document coverage.
- [ ] **Step 3.** Record a valid Vehicle Log from the approved bill/odometer sheet. Compare fuel/service quantities and amounts with the source.
- [ ] **Step 4.** Verify the native latest odometer and cost totals. Attempt a regressing or negative reading and confirm rejection.
- [ ] **Step 5.** Request an approved odometer correction and review it independently. Expect retained old/new values and cost-per-distance to be unavailable until reconciliation where required.
- [ ] **Step 6.** Try placing a booked vehicle off road. Expect the existing service to be resolved/replaced first; an unavailable vehicle must not serve an overlapping route.
- [ ] **Step 7.** Check Transport/Accountant read permissions and absence of unrelated salary/personnel fields.
- [ ] **Step 8.** Reconcile vehicle log costs separately from cash/accounting payments. A logged bill alone must not be treated as a paid expense.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Unexpected same-vehicle driver handover needs a dedicated atomic flow; planned dated succession is supported. Fleet-cost reporting/export coverage is limited.

<a id="sop15"></a>

## 19 SOP15 Transport

- **Manual module status: UNDONE — Not run.**
- **Open:** `/transport; /fleet; /payroll; /portal` under the Daymark app.
- **Test as:** Transport, independent fare approver, Accountant, Guardian/employee.
- **Prerequisites:** Available vehicle/driver, approved route/stops/capacity/fares, rider eligibility and billing policy.
- **Acceptance details:** [SOP15 cases](15-transport.md) · [record your results](manual-qa-signoff.md#sop15).

- [ ] **Step 1.** Create the approved route and stops with pickup times. Assign an available vehicle and covered driver interval.
- [ ] **Step 2.** Propose a fare with its effective date and approved proration. Have an independent eligible actor approve it; self/stale approval must fail.
- [ ] **Step 3.** Assign eligible students/employees to the correct stop and dates. Reject excess seats, duplicate assignments and uncovered enrollment/employment dates.
- [ ] **Step 4.** Preview the student billing month. Independently calculate fare × eligible days/approved denominator where prorated, and verify billable months and due dates.
- [ ] **Step 5.** Post the reviewed charges. Confirm one native obligation per eligible source; repeated transport or combined Fees posting must not create a second charge.
- [ ] **Step 6.** For an employee rider, check the same approved fare source in payroll preview. Do not enter a second arbitrary fare in payroll.
- [ ] **Step 7.** Change an approved future fare or replace a service. Verify future eligibility changes and historical bills retain their original route/rate/driver/vehicle snapshots.
- [ ] **Step 8.** Check the linked Guardian’s route/stop/time and scoped notification. Try a permitted invoice reversal and an invalid retroactive change; reconcile all affected sources.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Production delivery of transport messages is unconfigured. Broad replacement/financial edge cases require manual evidence before sign-off.

<a id="ext01"></a>

## 20 EXT01 Courses and learning

- **Manual module status: UNDONE — Not run.**
- **Open:** `/learning; /learning/:course` under the Daymark app.
- **Test as:** Assigned Teacher, enrolled Student, unassigned Student.
- **Prerequisites:** Approved class/teacher and verified student accounts; approved course content.
- **Acceptance details:** [EXT01 cases](ext01-courses-learning.md) · [record your results](manual-qa-signoff.md#ext01).

- [ ] **Step 1.** Create a course draft as its assigned Teacher. Add approved chapters and ordered lessons; verify the draft is hidden from learners.
- [ ] **Step 2.** Publish the course and Sync class enrollment. Expect only eligible verified learners; repeating sync must not duplicate native enrollment.
- [ ] **Step 3.** Sign in as an enrolled learner. Verify access to published lessons and that a gated later lesson is disabled until its requirements are satisfied.
- [ ] **Step 4.** Complete the required lesson/homework/quiz flow. Passing a required quiz can complete its lesson through native Learning; check progress accordingly.
- [ ] **Step 5.** Reload and sign out/in. Confirm exact lesson completion and progress, including a visible accessible completion bar.
- [ ] **Step 6.** Try an unenrolled/foreign student and an unassigned teacher. Expect denial of private course content or management.
- [ ] **Step 7.** Withdraw/revoke an eligible learner mapping in the QA scenario. Confirm new requests are denied while the historical progress record remains.
- [ ] **Step 8.** Attempt to alter a published/enrolled outline through the permitted UI. Expect preservation/versioning rather than silent rewriting; test concurrent enrollment sync with technical help.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Text lessons and private homework images are the supported resources. Broader resource types remain outside the delivered course flow; prior course browser/concurrency tests exist but do not replace your QA.

<a id="ext02"></a>

## 21 EXT02 Homework and assignments

- **Manual module status: UNDONE — Not run.**
- **Open:** `/homework; /homework/new; /homework/:homework` under the Daymark app.
- **Test as:** Course Teacher and enrolled Student.
- **Prerequisites:** Approved lesson, instructions, rubric, deadline/timezone, version and late-submission rules; approved image for upload cases.
- **Acceptance details:** [EXT02 cases](ext02-homework-assignments.md) · [record your results](manual-qa-signoff.md#ext02).

- [ ] **Step 1.** Create the homework draft with approved instructions, rubric, deadline and submission rules. Confirm learners cannot read the draft.
- [ ] **Step 2.** Publish it to the intended lesson. As an eligible learner, verify the correct instructions/deadline and submit the approved response.
- [ ] **Step 3.** Reload and verify the saved submission version. Where allowed, submit a new version and check that the prior version remains in history.
- [ ] **Step 4.** As the authorized Teacher, grade the exact version and leave feedback. Verify the learner sees the right marks/feedback and that out-of-rubric marks are rejected.
- [ ] **Step 5.** Upload a valid approved PNG/JPEG and download it under the permitted role. Try unsupported/oversized content in isolation; expect rejection and no completed upload record.
- [ ] **Step 6.** Test before, at and after the configured cutoff using a planned QA schedule or the guarded technical case. Check the exact Allow/Reject behavior; do not change the host clock.
- [ ] **Step 7.** Copy a private attachment URL to an unauthorized account, then revoke an eligible relationship and retry. Expect denial without revealing the file.
- [ ] **Step 8.** Test the permitted retry, maximum-version limit and late/resubmission rules. Retain evidence for each boundary; concurrent resubmission remains Undone unless separately executed.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Only PNG/JPEG within the configured size/pixel limits is enabled. PDF/audio and the complete concurrent/upload/browser permutation matrix are not verified.

<a id="ext03"></a>

## 22 EXT03 Quizzes, exams and report cards

- **Manual module status: UNDONE — Not run.**
- **Open:** `/quizzes/new; /quizzes/:quiz; /exams; /exams/:exam` under the Daymark app.
- **Test as:** Assigned Teacher, independent Owner/Principal releaser, Student/Guardian.
- **Prerequisites:** Approved question/answer rubric, attempt/deadline policy, grading/absence/pass rules, class and scheduled exam.
- **Acceptance details:** [EXT03 cases](ext03-assessments-report-cards.md) · [record your results](manual-qa-signoff.md#ext03).

- [ ] **Step 1.** Build and publish an approved quiz. As learner, save answers, reload and submit. Compare scoring to the approved answer key; learner responses must not disclose that key.
- [ ] **Step 2.** Test wrong answers, attempt limit and deadline expiry. Expect the documented score/denial and no unauthorized lesson completion.
- [ ] **Step 3.** Approve the actual grading/absence/promotion rules and schedule an official exam for the intended class/teacher.
- [ ] **Step 4.** Mark its real exam register and enter marks. Missing required attendance/marks or invalid scores must block review/finalization.
- [ ] **Step 5.** If using homework/quiz mapping, approve the mapping and import scores. Verify the exact source versions and weighting; import must not automatically release results.
- [ ] **Step 6.** Request independent review. A preparer must not release their own marks; use an eligible non-preparing Owner/Principal.
- [ ] **Step 7.** After release, compare student and Guardian report cards to the native result and grading scale. Draft/unreleased results and another child’s results must remain hidden.
- [ ] **Step 8.** Open a permitted correction with a reason, review and release a new version. Preserve the original report card; then test next-session promotion against the current released result.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Deferred make-up exams need a separate approved policy; production expiry scaling and all simultaneous correction permutations are unverified.

<a id="ext04"></a>

## 23 EXT04 Student and guardian portals

- **Manual module status: UNDONE — Not run.**
- **Open:** `/portal` under the Daymark app.
- **Test as:** Verified Guardian and Student, Owner to revoke a link.
- **Prerequisites:** Two approved linked children and their distinct saved attendance, fees, learning and released result records.
- **Acceptance details:** [EXT04 cases](ext04-student-guardian-portals.md) · [record your results](manual-qa-signoff.md#ext04).

- [ ] **Step 1.** Sign in as the Student. Compare own identity, timetable, learning and released records against the corresponding staff screens.
- [ ] **Step 2.** Sign in as the Guardian and select the first verified child. Reconcile only that child’s due, receipts, attendance, learning, homework and released results.
- [ ] **Step 3.** Switch to the other child. Verify names, balances and records change completely; no information from the first child may remain.
- [ ] **Step 4.** Try a known unlinked child through a direct URL/request with technical help. Expect denial, even if the Guardian knows the ID.
- [ ] **Step 5.** Revoke one approved relationship as Owner while its portal remains open. Retry/focus/refresh; expect denial/clearing and only remaining verified children after sign-in.
- [ ] **Step 6.** Check a phone-width screen and keyboard navigation. Verify tables can be read/scrolled without the entire page overflowing.
- [ ] **Step 7.** Confirm draft marks, private personnel records and unrelated financial data are absent. Do not treat an empty screen caused by a loading failure as a privacy pass.
- [ ] **Step 8.** Reload/sign in again and reconcile totals after the related Fees/Results/Transport modules have been tested. Unconfigured features must be identified rather than filled with invented data.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Complete screen-reader QA, printed exports and an approved graduated-student retention policy remain unverified.

<a id="ext09"></a>

## 24 EXT09 Notifications and approvals

- **Manual module status: UNDONE — Not run.**
- **Open:** `/inbox; /operations` under the Daymark app.
- **Test as:** Recipient, actual source approver, HR for permitted reassignment.
- **Prerequisites:** A committed source transaction and working local worker/queue; independently authorized approval actors.
- **Acceptance details:** [EXT09 cases](ext09-notifications-approvals.md) · [record your results](manual-qa-signoff.md#ext09).

- [ ] **Step 1.** Perform one approved source action that generates an in-app event. Record its source ID; wait for the worker and verify the intended recipient receives one linked notice.
- [ ] **Step 2.** Open the notice and confirm its source still rechecks current permissions. Another user must not read or mark this recipient’s notification.
- [ ] **Step 3.** Mark read and reload. Verify the saved read state without changing another user’s inbox.
- [ ] **Step 4.** Change an optional notification preference and repeat a new eligible source event. Verify suppression applies only to optional topics; approval/follow-up tasks remain governed by their rules.
- [ ] **Step 5.** Open a source approval from Inbox. Complete or reject it using the actual independent reviewer; confirm the source module and inbox agree afterward.
- [ ] **Step 6.** Where permitted, reassign a pending leave approval as HR. Verify the old manager loses authority and the new manager receives the task, with audit/revision retained.
- [ ] **Step 7.** Have the operator test a controlled delivery failure/retry on an isolated worker. Expect the committed business record to remain saved and no duplicate notification after recovery.
- [ ] **Step 8.** Leave email/SMS/WhatsApp delivery, consent and provider retry tests Undone with reason Blocked. Delivered in-app is not evidence of an external message.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Provider part of EXT09-002 is blocked. External destinations, consent, provider callbacks and provider-idempotency tests are not implemented/verified.

<a id="ext10"></a>

## 25 EXT10 Dashboards and reports

- **Manual module status: UNDONE — Not run.**
- **Open:** `/; /reports; /reports/:job; /attendance/monthly` under the Daymark app.
- **Test as:** Report-specific authorized roles; separate unauthorized account.
- **Prerequisites:** Completed source-module checks, approved date range/campus scope, working worker and private-file storage.
- **Acceptance details:** [EXT10 cases](ext10-dashboards-reporting.md) · [record your results](manual-qa-signoff.md#ext10).

- [ ] **Step 1.** Choose a report and date range, recording opening source totals. Do not use a dashboard screenshot alone as evidence of correct calculations.
- [ ] **Step 2.** Queue the report and observe Queued/Running/Completed or an explicit failure. Reload its saved history; do not mark a queued job Done.
- [ ] **Step 3.** Compare Attendance/Lectures rows and counts to submitted registers/scheduled outcomes. Unmarked dates must not silently become Present or Absent.
- [ ] **Step 4.** Compare Fees/Collections to invoices and actual student receipts. Current outstanding on invoices in the chosen range is not a historical receivables snapshot; credits and supplier payments are not cash collections.
- [ ] **Step 5.** Compare Stock, Payroll, Transport and authorized Trial Balance to their native vouchers. Check both row-level references and aggregate totals.
- [ ] **Step 6.** Download the private CSV and compare the full row count and totals. The on-screen preview is limited to the first 100 source rows; verify the export contains all generated rows.
- [ ] **Step 7.** Attempt another requester/campus download and revoke the requester’s permission before retrying. Expect current authorization checks and denial where appropriate.
- [ ] **Step 8.** Test cancel/failure/retry behavior with a technical tester and inspect mobile/print usability. Leave unsupported fleet-cost exports and cross-site aggregation requirements Undone.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Dedicated fleet-cost export and automatic cross-site network reporting are not delivered. Report semantics and export/print usability need school sign-off.

<a id="ext11"></a>

## 26 EXT11 Imports, exports and migration

- **Manual module status: UNDONE — Not run.**
- **Open:** `/imports; /imports/:batch; /reports` under the Daymark app.
- **Test as:** Admissions for Students; HR for Staff Attendance; Accountant and independent approver for Openings; operator for migration.
- **Prerequisites:** An approved anonymized CSV, documented stable source IDs, expected counts and relevant school records/policies.
- **Acceptance details:** [EXT11 cases](ext11-imports-exports-migration.md) · [record your results](manual-qa-signoff.md#ext11).

- [ ] **Step 1.** Choose the correct supported import type and map the approved CSV columns. Keep the original source sheet and expected counts as evidence.
- [ ] **Step 2.** Run the dry review first. Inspect each duplicate source ID, missing field, invalid date and foreign-campus error. No accepted business records should be created merely by reviewing.
- [ ] **Step 3.** Correct the source or exclude rejected rows explicitly. For Opening Balances, obtain independent approval for the whole batch amount before committing.
- [ ] **Step 4.** Run the import and wait for its final state. Reconcile input rows = accepted + rejected + skipped according to the displayed outcome categories; inspect source IDs for accepted rows.
- [ ] **Step 5.** Replay the same source batch and, with operator assistance, interrupt/resume an isolated import. Expect no duplicate students, guardians, workdays or opening invoices and no lost accepted-row provenance.
- [ ] **Step 6.** Check existing-student imports do not create new-admission charges; closed staff/accounting periods reject affected rows; opening invoices retain original approved dates and balanced native postings.
- [ ] **Step 7.** Export authorized data and verify access control, full record count and formula-safe CSV output. A user without the relevant role must not receive raw import rows or private exports.
- [ ] **Step 8.** Have the operator rehearse migration/restore on a separate copy and compare stable IDs, history, balances and private-file hashes before/after. Never restore over the school under QA.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Current imports support Students, Staff Attendance and Opening Balances. Unseen legacy formats and original school database migration are not certified.

<a id="ext12"></a>

## 27 EXT12 Operations and reliability

- **Manual module status: UNDONE — Not run.**
- **Open:** `/operations; operator recovery/deployment runbooks` under the Daymark app.
- **Test as:** Owner/Principal for service health; technical operator for failures, backup, restore and load.
- **Prerequisites:** Running isolated QA environment, approved failure window, backup destination and agreed recovery/performance targets.
- **Acceptance details:** [EXT12 cases](ext12-operations-reliability.md) · [record your results](manual-qa-signoff.md#ext12).

- [ ] **Step 1.** Open Service health and inspect current DB/cache/queue/worker heartbeat/scheduler state. Capture timestamped evidence; a historical green screenshot is insufficient.
- [ ] **Step 2.** Have the operator create a controlled dependency outage in isolation. Expect readiness to become unready; restore the dependency and verify current recovery.
- [ ] **Step 3.** Inspect pending/failed imports, reports and in-app delivery. Use a permitted reasoned retry and confirm the source workflow remains consistent.
- [ ] **Step 4.** Perform an isolated worker-crash/restart case after a committed business action. Verify durable recovery and no duplicate native effects; do not kill shared school workers.
- [ ] **Step 5.** Back up the database, private/public files, exact application pins and encryption configuration. Restore to a distinct isolated site with outbound delivery muted.
- [ ] **Step 6.** Compare source IDs, row counts, history, financial/stock/payroll totals and private-file hashes; test restored login and independent-site session behavior. Record measured recovery time against the agreed target.
- [ ] **Step 7.** Run the required capacity workload with technical assistance and check both latency and native reconciliation. Keep the 100-user one-second case Undone: the recorded run failed that budget.
- [ ] **Step 8.** Complete fresh-machine/CI/hosted HTTPS/database TLS/supervision/monitoring/off-host backup checks and agreed accessibility/usability review before production sign-off. Leave every unexecuted gate Undone.

- [ ] **Module gate:** complete C1–C5 and every linked requirement case, resolve dependencies and defects, then record reviewer/date/evidence.
- **Known limit or blocker:** Production deployment, clean-machine bootstrap, remote CI, mixed-role load, full accessibility/usability, off-host recovery and approved RTO/RPO remain unverified.
