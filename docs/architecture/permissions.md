# Role and permission matrix

All cells require an enabled account, active campus membership, valid related records and current effective dates. A role in this table does not bypass independent-approval, document-state, closed-period or private-field rules. The API catalog and module documents supply command-specific restrictions.

| Role | Permitted work | Approval/correction restrictions | Private visibility/export |
| --- | --- | --- | --- |
| Owner | Campus setup, academic/finance/commerce/people/fleet administration and reports | Independent review where required; cannot approve own contracts, leave validation, payroll or fares when separation applies | Assigned campuses; company trial balance requires every campus of that company |
| Principal | Assigned-campus operational oversight, admissions, finance, academic/people/transport review | State/revision and independent-approval checks remain mandatory | Scoped school/finance/HR reports |
| Coordinator | Academic setup, timetable, assigned learning, attendance and official assessment work | Attendance correction requires reason; official release follows exam review workflow | Academic fields/reports; no automatic salary or finance access |
| Admissions | Applications, guardian reuse, documents/follow-up, student register and existing-student dry runs | Owner/Principal approves bulk import processing | Scoped student/enrollment export; no finance/HR export |
| Teacher | Assigned classes, attendance submission, lessons/homework/quizzes and marks; own leave/payslips | Cannot correct saved registers, approve payroll, or release official results without the required role | Assigned academic rows and own employee documents only |
| Cashier | Fee collection, authorized student shop operations and finance reads | Cannot author fee policy or perform accountant-only posting/reversal | Scoped dues/customer collection reports; no payroll |
| Accountant | Native-backed finance, purchase billing/payment, approved payroll/accounting work | Independent approval and period locks still apply | Scoped financial/stock/payroll reports; company-wide TB rule applies |
| Inventory | Catalog/warehouse, physical receipt/count/transfer and shop inventory work | Adjustments/counts require their review state and reason | Scoped quantities/valuation; no HR files |
| Procurement | Requisitions/orders and purchasing workflow | Independent authorized request approval before ordering | Scoped supplier/order data; no salary or unrelated student records |
| HR | Staff profiles/contracts, validated leave, staff registers and payroll preparation | Cannot independently approve/pay a run they prepared; manager → HR leave validation is enforced | Campus personnel/salary records; teachers cannot read this workspace |
| Transport | Fleet, drivers, routes, services and rider proposals | Owner/Principal approval of fares and configured financial posting authority | Scoped fleet/transport data and charges; no general salary fields |
| Student | Assigned published learning, own submissions/progress and released results | Cannot view answer keys, other learners or staff grading controls | Own authorized portal fields only |
| Guardian | Verified linked children, published learning/results and authorized dues/receipts | Relationship verification and revocation are checked server-side | Linked children only; no staff/other-family/private assessment fields |
| Platform operator | Separate Daymark Operator identity; no routine school access | Owner grants 1–8-hour classroom reads for one campus; every read audited; expiry/revocation checked synchronously | No finance/HR/private files or school mutations; infrastructure Administrator remains a distinct privileged break-glass account |

- Consequential submit/approve/cancel/reverse/export commands check role and scope again on the server. Foreign-object failures do not expose private details. Native Daymark user permissions are constrained by supported hooks and curated-route restrictions.
- Reports have an additional requester boundary: even another campus owner cannot download someone else's generated private report. Workers recheck all included campuses immediately before publishing.
- Imports permit Owner/Principal/Admissions staging and exports; processing approval is Owner/Principal. Original requester and approver must remain authorized. Imported emails do not automatically gain portal access.
- Salary, DOB, HR files, answer keys, draft results and financial records have distinct response contracts. A shared guardian does not combine children's accounts or credits. Cross-student credit allocation is denied.
- Current executable evidence covers the native permission suite, two-site cookie isolation, foreign-child/campus IDs, native API/Desk denial, CSRF, private files and reports. The exhaustive every-role/every-endpoint matrix remains a release acceptance task; this table is not a claim that every cell was exercised over HTTP.
