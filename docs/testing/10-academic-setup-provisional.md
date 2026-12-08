# SOP 10 Academic setup — provisional — test cases

- **Scope/fixture:** Independent Lahore/Multan scopes, current year and separate upcoming year, explicit room/class capacities.
- **Actors:** Owner/Principal approves session/calendar; Coordinator manages subjects/classes.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP10-001

- **Test ID:** SOP10-001.
- **Requirement:** Create Lahore Grade 7 A and Multan Grade 7 A in the same session; allow both while preventing a duplicate within the same defined scope.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves session/calendar; Coordinator manages subjects/classes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Independent Lahore/Multan scopes, current year and separate upcoming year, explicit room/class capacities. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/academics; /setup; /students`. Create Lahore Grade 7 A and Multan Grade 7 A in the same session; allow both while preventing a duplicate within the same defined scope. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP10-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_class_identity_uses_full_scope_not_short_campus_prefix](../../daymark/tests/test_students.py#L99), [test_calendar_identity_uses_complete_campus_id](../../daymark/tests/test_onboarding.py#L13) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** PROVISIONAL. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Original SOP 10 is missing; implemented academic scope is provisional.

## SOP10-002

- **Test ID:** SOP10-002.
- **Requirement:** Assign subjects, classrooms, capacities, and teachers; reject invalid links, overlapping session dates, and over-capacity assignment according to the explicitly configured policy.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves session/calendar; Coordinator manages subjects/classes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Independent Lahore/Multan scopes, current year and separate upcoming year, explicit room/class capacities. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/academics; /setup; /students`. Assign subjects, classrooms, capacities, and teachers; reject invalid links, overlapping session dates, and over-capacity assignment according to the explicitly configured policy. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP10-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_overlapping_session_and_foreign_class_session_rejected](../../daymark/tests/test_academic_sessions.py#L90), [test_holiday_foreign_subject_and_room_capacity_rejected](../../daymark/tests/test_scheduling.py#L77) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** PROVISIONAL. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Original SOP 10 is missing; implemented academic scope is provisional.

## SOP10-003

- **Test ID:** SOP10-003.
- **Requirement:** Start a new academic session and promote enrollments without rewriting prior session classes, attendance, or results. Prevent deleting referenced academic records.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves session/calendar; Coordinator manages subjects/classes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Independent Lahore/Multan scopes, current year and separate upcoming year, explicit room/class capacities. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/academics; /setup; /students`. Start a new academic session and promote enrollments without rewriting prior session classes, attendance, or results. Prevent deleting referenced academic records. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP10-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_new_session_retains_original_calendar_roster_and_report](../../daymark/tests/test_academic_sessions.py#L52), [test_future_holiday_amendments_are_audited_and_preserve_past](../../daymark/tests/test_academic_sessions.py#L139), [test_new_session_assigns_future_hrms_calendar_without_rewriting_old_calendar](../../daymark/tests/test_people.py#L550) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** PROVISIONAL. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Original SOP 10 is missing; implemented academic scope is provisional.

## SOP10-004

- **Test ID:** SOP10-004.
- **Requirement:** Verify access controls and dependent admission/timetable/attendance workflows. Keep original-SOP coverage marked provisional until SOP 10 is supplied and reconciled.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Owner/Principal approves session/calendar; Coordinator manages subjects/classes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** Independent Lahore/Multan scopes, current year and separate upcoming year, explicit room/class capacities. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/academics; /setup; /students`. Verify access controls and dependent admission/timetable/attendance workflows. Keep original-SOP coverage marked provisional until SOP 10 is supplied and reconciled. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP10-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_terms_are_campus_scoped_and_must_fit_without_overlap](../../daymark/tests/test_academic_sessions.py#L116), [test_profile_and_promotion_require_current_released_approved_grade](../../daymark/tests/test_assessments.py#L149) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** PROVISIONAL. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Original SOP 10 is missing; implemented academic scope is provisional.
