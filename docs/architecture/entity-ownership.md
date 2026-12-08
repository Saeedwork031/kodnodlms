# Entity ownership and scope

Independent schools have separate Frappe databases. Shared-site campuses use explicit current membership and effective enrollments; a cost center does not authorize access. All custom records have a stable name primary key; transaction identity includes site, actor, campus, command and idempotency key.

| Native domain | Authoritative records and current adapter |
| --- | --- |
| Academic identity | Education Student, Guardian, Student Applicant, Program Enrollment and Student Group. Permanent identity/origin campus remains unchanged; Daymark Enrollment owns effective placement. |
| Attendance and timetable | Education Student Attendance for daily/period; Course Schedule, Instructor, Course and Room for timetable. Exam registers are custom, linked to official exam identity. |
| Financial | ERPNext Company, Account, Customer, service Item, Sales Invoice, Payment Entry and native ledgers. Each payer mapping and allocation retains campus and student. |
| Learning | Learning LMS Course, Course Chapter, Course Lesson, LMS Enrollment, LMS Course Progress, LMS Assignment and LMS Assignment Submission. Daymark owns scope, policy and version history. |
| Official results | Education Grading Scale, Assessment Plan and Assessment Result; correction uses cancel/amend/submit. Daymark owns review state and immutable released snapshots. |
| Stock and commerce | ERPNext stock Items, Warehouse, Bin, Stock Entry, Stock Reconciliation, Purchase Order/Receipt/Invoice, Delivery Note, Sales Invoice, Payment Entry and Credit Note Journal Entry. Native SLE/GL/PLE remain authoritative. Daymark owns approvals and immutable component snapshots. |
| People and leave | HRMS Employee, Holiday List Assignment, Attendance, Leave Type, Leave Allocation, Leave Application and Leave Ledger Entry. Daymark owns contract/policy approval, exact hourly fractions, effective access, reservations and staff-month snapshots. |
| Payroll | HRMS Salary Structure, Salary Structure Assignment, Additional Salary and Salary Slip; ERPNext Journal Entry and GL. Daymark Payroll Run owns frozen school inputs, independent approval and native reference orchestration. No parallel payroll ledger. |
| Fleet and transport | ERPNext Vehicle and HRMS Vehicle Log; Daymark dated driver/route/service/rider/fare records and frozen transport invoices. Native Sales Invoice and Salary Slip/GL own financial effects. |

| Daymark entity | Scope | Unique constraints | Relationships |
| --- | --- | --- | --- |
| Daymark Academic Session | campus | campus, academic_year | campus → Daymark Campus, academic_year → Academic Year, holiday_list → Holiday List, approved_by → User |
| Daymark Account Recovery | campus | token_hash | campus → Daymark Campus, user → User, issued_by → User |
| Daymark Accounting Policy | campus | campus, version | campus → Daymark Campus, opening_account → Account, approved_by → User |
| Daymark Admission | campus | source_id | campus → Daymark Campus, applicant → Student Applicant, school_class → Daymark Class, guardian → Guardian, student → Student, approved_by → User, admission_policy → Daymark Admission Policy, fee_plan → Daymark Fee Plan |
| Daymark Admission Policy | campus | campus, version | campus → Daymark Campus, approved_by → User |
| Daymark Attendance Policy | campus | campus, effective_from; campus, version | campus → Daymark Campus, approved_by → User |
| Daymark Audit Event | campus | name primary key; service invariants | campus → Daymark Campus, actor → User |
| Daymark Billing Charge | campus | charge_key | campus → Daymark Campus, student → Student, invoice → Sales Invoice, policy → Daymark Fee Policy |
| Daymark Billing Job | campus | name primary key; service invariants | campus → Daymark Campus, requested_by → User |
| Daymark Billing Run | campus | campus, period, preview_fingerprint | campus → Daymark Campus, posted_by → User |
| Daymark Calendar Event | campus | name primary key; service invariants | campus → Daymark Campus, academic_year → Academic Year, holiday_list → Holiday List, approved_by → User |
| Daymark Campus | Site | name primary key; service invariants | academic_year → Academic Year, company → Company, cost_center → Cost Center, warehouse → Warehouse, holiday_list → Holiday List, currency → Currency |
| Daymark Campus Membership | campus | campus, user, school_role | campus → Daymark Campus, user → User |
| Daymark Catalog Item | Company catalog; originating campus retained | company, sku; item | campus → Daymark Campus, company → Company, item → Item, approved_by → User |
| Daymark Class | campus | campus, class_name, academic_year | campus → Daymark Campus, academic_year → Academic Year, program → Program, student_group → Student Group |
| Daymark Command | campus | name primary key; service invariants | campus → Daymark Campus, actor → User |
| Daymark Contract | campus | name primary key; service invariants | campus → Daymark Campus, employee → Employee, proposed_by → User, approved_by → User |
| Daymark Course Enrollment | campus | course_link, student | campus → Daymark Campus, course_link → Daymark Course Link, student → Student, member → User, enrollment → LMS Enrollment |
| Daymark Course Link | campus | course | campus → Daymark Campus, school_class → Daymark Class, course → LMS Course, teacher → User |
| Daymark Credit Allocation | campus | journal_entry | campus → Daymark Campus, student → Student, credit_note → Sales Invoice, invoice → Sales Invoice, journal_entry → Journal Entry, posted_by → User |
| Daymark Deposit Return | campus | name primary key; service invariants | campus → Daymark Campus, employee → Employee, requested_by → User, approved_by → User, journal_entry → Journal Entry |
| Daymark Driver Assignment | campus | name primary key; service invariants | campus → Daymark Campus, vehicle → Vehicle, employee → Employee, assigned_by → User |
| Daymark Employee Profile | campus | employee; user; campus, user | campus → Daymark Campus, employee → Employee, user → User, manager → User |
| Daymark Enrollment | campus | school_class, student, start_date | campus → Daymark Campus, school_class → Daymark Class, student → Student, program_enrollment → Program Enrollment |
| Daymark Exam | campus | assessment_plan | campus → Daymark Campus, school_class → Daymark Class, assessment_plan → Assessment Plan, policy → Daymark Grade Policy, teacher → User, marked_by → User, released_by → User |
| Daymark Exam Mark | campus | exam, student | campus → Daymark Campus, exam → Daymark Exam, student → Student, marked_by → User |
| Daymark External Identity | campus | campus, source_system, kind, external_id | campus → Daymark Campus, first_batch → Daymark Import Batch |
| Daymark Fee Plan | campus | campus, student, effective_from | campus → Daymark Campus, student → Student, policy → Daymark Fee Policy, sibling → Student, staff_parent → Employee, supersedes → Daymark Fee Plan, approved_by → User |
| Daymark Fee Policy | campus | campus, school_class, version | campus → Daymark Campus, school_class → Daymark Class, supersedes → Daymark Fee Policy, approved_by → User |
| Daymark Fee Policy Line | Parent | name primary key; service invariants | item → Item |
| Daymark Feedback | campus | submission, revision | campus → Daymark Campus, submission → Daymark Submission, graded_by → User |
| Daymark Finance Request | campus | source_key | campus → Daymark Campus, policy → Daymark Accounting Policy, requested_by → User, approved_by → User, student → Student |
| Daymark Finance Settings | campus | campus | campus → Daymark Campus, company → Company, cost_center → Cost Center, receivable_account → Account, income_account → Account, cash_account → Account, bank_account → Account, deposit_account → Account, approved_by → User |
| Daymark Followup | campus | name primary key; service invariants | campus → Daymark Campus, assigned_to → User |
| Daymark Grade Policy | campus | grading_scale | campus → Daymark Campus, grading_scale → Grading Scale, approved_by → User |
| Daymark Guardian Link | campus | campus, guardian_user, student | campus → Daymark Campus, guardian_user → User, student → Student, verified_by → User |
| Daymark Homework | campus | assignment | campus → Daymark Campus, course_link → Daymark Course Link, lesson → Course Lesson, assignment → LMS Assignment, attachment → File, published_by → User |
| Daymark Import Batch | campus | name primary key; service invariants | campus → Daymark Campus, school_class → Daymark Class, policy_reference → Daymark Accounting Policy, requested_by → User, approved_by → User |
| Daymark Import Row | campus | batch, row_number | campus → Daymark Campus, batch → Daymark Import Batch, student → Student, application → Daymark Admission |
| Daymark Inventory Settings | campus | campus; warehouse | campus → Daymark Campus, company → Company, warehouse → Warehouse, adjustment_account → Account, approved_by → User |
| Daymark Invitation | campus | token_hash | campus → Daymark Campus, invited_user → User, invited_by → User |
| Daymark Leave Entitlement | campus | employee, year_start | campus → Daymark Campus, employee → Employee, policy → Daymark Staff Policy, allocation → Leave Allocation |
| Daymark Leave Request | campus | name primary key; service invariants | campus → Daymark Campus, employee → Employee, policy → Daymark Staff Policy, requested_by → User, manager → User, manager_approved_by → User, validated_by → User, leave_application → Leave Application |
| Daymark Lesson | campus | schedule | campus → Daymark Campus, school_class → Daymark Class, schedule → Course Schedule, teacher → User, substitute → User, course → Course, room → Room, updated_by → User |
| Daymark Mark Import | campus | mapping, student, source_fingerprint | campus → Daymark Campus, mapping → Daymark Mark Mapping, student → Student, prepared_by → User |
| Daymark Mark Mapping | campus | exam, criterion_index | campus → Daymark Campus, exam → Daymark Exam, course_link → Daymark Course Link, approved_by → User |
| Daymark Module Activation | campus | campus, module_key | campus → Daymark Campus, approved_by → User |
| Daymark Notification | campus | event_key | campus → Daymark Campus, recipient → User, student → Student |
| Daymark Notification Preference | campus | campus, user | campus → Daymark Campus, user → User |
| Daymark Odometer Correction | campus | name primary key; service invariants | campus → Daymark Campus, vehicle → Vehicle, requested_by → User, approved_by → User |
| Daymark Outbox | campus | event_key | campus → Daymark Campus |
| Daymark Payroll Adjustment | campus | name primary key; service invariants | campus → Daymark Campus, employee → Employee, source_run → Daymark Payroll Run, requested_by → User, approved_by → User |
| Daymark Payroll Run | campus | campus, period, version | campus → Daymark Campus, company → Company, prepared_by → User, approved_by → User, paid_by → User, accrual_entry → Journal Entry, payment_entry → Journal Entry |
| Daymark Payroll Settings | campus | campus | campus → Daymark Campus, company → Company, cost_center → Cost Center, expense_account → Account, payable_account → Account, deposit_account → Account, advance_account → Account, transport_account → Account, tax_account → Account, cash_account → Account, salary_structure → Salary Structure, approved_by → User |
| Daymark Private Document | campus | name primary key; service invariants | campus → Daymark Campus, file → File, uploaded_by → User |
| Daymark Purchase Event | campus | document_type, document_name | campus → Daymark Campus, request → Daymark Purchase Request, posted_by → User |
| Daymark Purchase Request | campus | name primary key; service invariants | campus → Daymark Campus, company → Company, supplier → Supplier, pack → Daymark Study Pack, requested_by → User, approved_by → User, purchase_order → Purchase Order, urgent_policy → Daymark Purchasing Policy |
| Daymark Purchasing Policy | campus | campus, version | campus → Daymark Campus, approved_by → User |
| Daymark Question | campus | question | campus → Daymark Campus, course_link → Daymark Course Link, question → LMS Question, created_by → User |
| Daymark Quiz | campus | quiz | campus → Daymark Campus, course_link → Daymark Course Link, lesson → Course Lesson, quiz → LMS Quiz |
| Daymark Quiz Attempt | campus | quiz_link, student, attempt_number | campus → Daymark Campus, quiz_link → Daymark Quiz, student → Student, member → User, native_submission → LMS Quiz Submission |
| Daymark Register | campus | campus, school_class, school_date, register_kind, slot | campus → Daymark Campus, school_class → Daymark Class, academic_year → Academic Year, course_schedule → Course Schedule, submitted_by → User |
| Daymark Register Entry | Parent | name primary key; service invariants | student → Student, upstream_attendance → Student Attendance |
| Daymark Reorder Policy | campus | campus, item, version | campus → Daymark Campus, item → Item, approved_by → User |
| Daymark Report Card | campus | exam, student, release_version | campus → Daymark Campus, exam → Daymark Exam, student → Student, assessment_result → Assessment Result, released_by → User |
| Daymark Report Job | campus | name primary key; service invariants | campus → Daymark Campus, requested_by → User, result_file → File |
| Daymark Rider Assignment | campus | name primary key; service invariants | campus → Daymark Campus, route → Daymark Transport Route, student → Student, employee → Employee, assigned_by → User |
| Daymark Route Service | campus | name primary key; service invariants | campus → Daymark Campus, route → Daymark Transport Route, vehicle → Vehicle, driver_assignment → Daymark Driver Assignment, assigned_by → User |
| Daymark Salary Advance | campus | name primary key; service invariants | campus → Daymark Campus, employee → Employee, requested_by → User, approved_by → User, journal_entry → Journal Entry |
| Daymark Sale | campus | delivery_note; invoice | campus → Daymark Campus, company → Company, student → Student, delivery_note → Delivery Note, invoice → Sales Invoice, sold_by → User |
| Daymark Sale Return | campus | credit_note | campus → Daymark Campus, sale → Daymark Sale, delivery_return → Delivery Note, credit_note → Sales Invoice, posted_by → User |
| Daymark Service Account | campus | name primary key; service invariants |  |
| Daymark Service Event | campus | name primary key; service invariants |  |
| Daymark Staff Period | campus | campus, period | campus → Daymark Campus, finalized_by → User |
| Daymark Staff Policy | campus | campus, effective_from | campus → Daymark Campus, company → Company, holiday_list → Holiday List, approved_by → User |
| Daymark Stock Count | campus | campus, warehouse, period | campus → Daymark Campus, warehouse → Warehouse, counted_by → User, approved_by → User, reconciliation → Stock Reconciliation |
| Daymark Stock Movement | campus | stock_entry | campus → Daymark Campus, target_campus → Daymark Campus, stock_entry → Stock Entry, posted_by → User |
| Daymark Student Account | campus | campus, student | campus → Daymark Campus, student → Student, customer → Customer |
| Daymark Student Event | campus | name primary key; service invariants | campus → Daymark Campus, student → Student, target_campus → Daymark Campus, target_class → Daymark Class, actor → User, promotion_report_card → Daymark Report Card |
| Daymark Student Exit Request | campus | name primary key; service invariants | campus → Daymark Campus, student → Student, enrollment → Daymark Enrollment, requested_by → User, reviewed_by → User |
| Daymark Student User | campus | campus, student; campus, user | campus → Daymark Campus, student → Student, user → User, verified_by → User |
| Daymark Study Pack | Company catalog; originating campus retained | company, pack_code, version | campus → Daymark Campus, company → Company, approved_by → User |
| Daymark Submission | campus | homework, student | campus → Daymark Campus, homework → Daymark Homework, student → Student, member → User, native_submission → LMS Assignment Submission |
| Daymark Submission Version | campus | submission, version | campus → Daymark Campus, submission → Daymark Submission, attachment → File, submitted_by → User |
| Daymark Supplier Bill | campus | company, supplier, bill_number | campus → Daymark Campus, company → Company, supplier → Supplier, invoice → Purchase Invoice |
| Daymark Support Grant | campus | name primary key; service invariants | campus → Daymark Campus, operator → User, granted_by → User, revoked_by → User |
| Daymark Teaching Assignment | campus | school_class, teacher, start_date | campus → Daymark Campus, school_class → Daymark Class, teacher → User |
| Daymark Transport Bill | campus | campus, student, period, version | campus → Daymark Campus, student → Student, invoice → Sales Invoice, posted_by → User |
| Daymark Transport Fare | campus | route, stop_code, rider_kind, effective_from | campus → Daymark Campus, route → Daymark Transport Route, requested_by → User, approved_by → User |
| Daymark Transport Route | campus | campus, route_code | campus → Daymark Campus |
| Daymark Transport Settings | campus | campus | campus → Daymark Campus, company → Company, income_account → Account, item → Item, approved_by → User |
| Daymark Vehicle Event | campus | vehicle_log | campus → Daymark Campus, vehicle → Vehicle, vehicle_log → Vehicle Log, recorded_by → User |
| Daymark Vehicle Outage | campus | name primary key; service invariants | campus → Daymark Campus, vehicle → Vehicle, recorded_by → User |
| Daymark Vehicle Profile | campus | vehicle | campus → Daymark Campus, vehicle → Vehicle |

- Schema definitions: `scripts/generate_schema.py`; actual registered module: Daymark School. Migration hooks create native extension fields and composite indexes; no upstream source is edited.
- Billing batches may repeat a month for supplemental charges; unique charge keys prevent duplicate business charges. Admission source IDs are hashed with campus/session and database-unique when supplied.
- Invitation secrets are encrypted Password fields; raw invitation tokens are excluded from version logs and command results.
- Audit events, submission versions, feedback and released report snapshots are immutable. Transfer, leave and correction preserve original history.
- Private images are canonicalized and stored as native private Files linked to homework/submission. Every download rechecks current relationship and scope.
