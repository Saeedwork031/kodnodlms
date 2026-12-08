# SOP 09 — Fee configuration — test cases

- **Scope/fixture:** Explicit monthly billing and due-day rules, calendar-day proration, sibling/staff relationships and security-liability account.
- **Actors:** Owner/Principal approves policy/waivers; Accountant generates reviewed billing.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP09-001

- **Test ID:** SOP09-001.
- **Requirement:** Preview a mixed class batch with one-time, monthly, waived, sibling, staff, and transport lines. Compare each amount to the effective approved rule and display unresolved policy exceptions before posting.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves policy/waivers; Accountant generates reviewed billing. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Explicit monthly billing and due-day rules, calendar-day proration, sibling/staff relationships and security-liability account. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees/policies`. Preview a mixed class batch with one-time, monthly, waived, sibling, staff, and transport lines. Compare each amount to the effective approved rule and display unresolved policy exceptions before posting. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP09-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_security_liability_and_zero_waiver_reconcile_without_revenue_inflation](../../daymark/tests/test_billing.py#L180), [test_sibling_eligibility_rechecks_active_enrollment_and_shared_guardian](../../daymark/tests/test_billing.py#L272), [test_staff_parent_uses_scoped_employment_dates_and_approved_rate](../../daymark/tests/test_billing.py#L312), [test_combined_fee_batch_owns_one_transport_obligation_and_retries_once](../../daymark/tests/test_transport.py#L690) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/policy-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP09-002

- **Test ID:** SOP09-002.
- **Requirement:** Generate and retry the same monthly batch, including after a worker crash; each eligible student/charge/period produces one invoice obligation and no duplicate one-time admission charge.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves policy/waivers; Accountant generates reviewed billing. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Explicit monthly billing and due-day rules, calendar-day proration, sibling/staff relationships and security-liability account. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees/policies`. Generate and retry the same monthly batch, including after a worker crash; each eligible student/charge/period produces one invoice obligation and no duplicate one-time admission charge. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP09-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_new_admission_is_billed_once_and_item_discount_is_respected](../../daymark/tests/test_billing.py#L106), [test_supplemental_batch_is_allowed_without_rebilling_prior_students](../../daymark/tests/test_billing.py#L140), [test_interrupted_native_batch_rolls_back_then_expired_lease_recovers_once](../../daymark/tests/test_billing_jobs.py#L58) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/policy-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP09-003

- **Test ID:** SOP09-003.
- **Requirement:** Change a tariff or waiver with a future effective date; future previews change while posted historical invoices remain unchanged. Reject conflicting active policies.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves policy/waivers; Accountant generates reviewed billing. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Explicit monthly billing and due-day rules, calendar-day proration, sibling/staff relationships and security-liability account. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees/policies`. Change a tariff or waiver with a future effective date; future previews change while posted historical invoices remain unchanged. Reject conflicting active policies. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP09-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_future_policy_and_waiver_versions_preserve_posted_history_and_reject_overlap](../../daymark/tests/test_billing.py#L359), [test_two_partial_plans_cannot_create_the_same_monthly_obligation](../../daymark/tests/test_billing.py#L441) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/policy-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP09-004

- **Test ID:** SOP09-004.
- **Requirement:** Test month-end, short months, entry/exit dates, payment due dates, discounts, and rounding. Block the affected production charge when the billing calendar or security-charge waiver rule is unconfigured.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves policy/waivers; Accountant generates reviewed billing. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Explicit monthly billing and due-day rules, calendar-day proration, sibling/staff relationships and security-liability account. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/fees/policies`. Test month-end, short months, entry/exit dates, payment due dates, discounts, and rounding. Block the affected production charge when the billing calendar or security-charge waiver rule is unconfigured. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP09-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_partial_month_calendar_days_and_waiver_are_explained_and_round_once](../../daymark/tests/test_billing.py#L416), [test_unconfigured_calendar_security_rule_and_forbidden_waiver_block_posting](../../daymark/tests/test_billing.py#L249), [test_stale_preview_and_ambiguous_midmonth_policy_are_rejected_atomically](../../daymark/tests/test_billing.py#L155) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/policy-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
