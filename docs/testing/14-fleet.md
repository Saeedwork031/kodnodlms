# SOP 14 Fleet — test cases

- **Scope/fixture:** Synthetic registered vehicle, dated driver/service assignments, known 100 km distance and 3,500 running cost.
- **Actors:** Transport manager records; Owner/Principal approves corrections.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP14-001

- **Test ID:** SOP14-001.
- **Requirement:** Assign drivers to a vehicle across dated intervals; the historical lookup returns the correct driver and rejects prohibited overlapping assignments.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager records; Owner/Principal approves corrections. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic registered vehicle, dated driver/service assignments, known 100 km distance and 3,500 running cost. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/fleet · /fleet, /fleet/:vehicle`. Assign drivers to a vehicle across dated intervals; the historical lookup returns the correct driver and rejects prohibited overlapping assignments. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP14-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_vehicle_costs_odometer_correction_and_driver_history](../../daymark/tests/test_transport.py#L494), [test_replacement_capacity_atomicity_expiry_and_retained_service_history](../../daymark/tests/test_transport.py#L619) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP14-002

- **Test ID:** SOP14-002.
- **Requirement:** Record fuel quantities/costs, odometer readings, and service bills; compute running-cost reports from the exact source entries and handle missing/zero-distance data without misleading ratios.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager records; Owner/Principal approves corrections. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic registered vehicle, dated driver/service assignments, known 100 km distance and 3,500 running cost. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/fleet · /fleet, /fleet/:vehicle`. Record fuel quantities/costs, odometer readings, and service bills; compute running-cost reports from the exact source entries and handle missing/zero-distance data without misleading ratios. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP14-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_vehicle_costs_odometer_correction_and_driver_history](../../daymark/tests/test_transport.py#L494) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP14-003

- **Test ID:** SOP14-003.
- **Requirement:** Mark a vehicle off-road or unavailable and reject conflicting transport assignment; surface upcoming document expirations without fabricating regulatory rules.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager records; Owner/Principal approves corrections. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic registered vehicle, dated driver/service assignments, known 100 km distance and 3,500 running cost. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/fleet · /fleet, /fleet/:vehicle`. Mark a vehicle off-road or unavailable and reject conflicting transport assignment; surface upcoming document expirations without fabricating regulatory rules. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP14-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_capacity_duplicate_foreign_scope_and_unavailable_vehicle](../../daymark/tests/test_transport.py#L390), [test_replacement_capacity_atomicity_expiry_and_retained_service_history](../../daymark/tests/test_transport.py#L619) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP14-004

- **Test ID:** SOP14-004.
- **Requirement:** Reject unauthorized changes, impossible negative readings, and unexplained odometer regression. Permit an approved correction with history and ensure campus access restrictions apply to exports.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Transport manager records; Owner/Principal approves corrections. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Synthetic registered vehicle, dated driver/service assignments, known 100 km distance and 3,500 running cost. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `frontend/src/features/fleet · /fleet, /fleet/:vehicle`. Reject unauthorized changes, impossible negative readings, and unexplained odometer regression. Permit an approved correction with history and ensure campus access restrictions apply to exports. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP14-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_vehicle_costs_odometer_correction_and_driver_history](../../daymark/tests/test_transport.py#L494), [test_foreign_rider_fare_approval_and_atomic_billing_failure](../../daymark/tests/test_transport.py#L553) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](transport-browser.md); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
