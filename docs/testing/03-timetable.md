# SOP 03 Timetable — test cases

- **Scope/fixture:** One Mathematics subject, capacity-40 classroom, eight-student class and distinct available/busy substitutes.
- **Actors:** Coordinator or Principal; Teacher records assigned outcomes.
- **Environment:** `daymark-test.localhost`, seven pinned apps, synthetic records and muted external notifications. Run `pnpm test:integration` from the repository; the wrapper refuses an unguarded site. Test methods below are direct links to executable fixtures and exact native assertions.
- **Evidence convention:** [native release log](evidence/native-release.log) records the latest complete run; [verification](verification.md) records date, environment and source fingerprint. Manual instructions are reproducible cases, not claims that a human performed them.

## SOP03-001

- **Test ID:** SOP03-001.
- **Requirement:** Create a valid week and reject overlapping teacher, room, or section assignments, including edits that introduce a collision and simultaneous conflicting saves.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Coordinator or Principal; Teacher records assigned outcomes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One Mathematics subject, capacity-40 classroom, eight-student class and distinct available/busy substitutes. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/timetable`. Create a valid week and reject overlapping teacher, room, or section assignments, including edits that introduce a collision and simultaneous conflicting saves. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP03-001; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_native_schedule_conflict_and_idempotency](../../daymark/tests/test_scheduling.py#L64), [test_reschedule_collision_rolls_back_then_valid_edit_preserves_identity](../../daymark/tests/test_scheduling.py#L204) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** Parallel booking evidence is recorded separately in concurrency.json.

## SOP03-002

- **Test ID:** SOP03-002.
- **Requirement:** Request a substitute for a period; offer only available, eligible teachers and reject a manually forged conflicting assignment.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Coordinator or Principal; Teacher records assigned outcomes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One Mathematics subject, capacity-40 classroom, eight-student class and distinct available/busy substitutes. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/timetable`. Request a substitute for a period; offer only available, eligible teachers and reject a manually forged conflicting assignment. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP03-002; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_substitute_suggestions_and_locked_save_exclude_conflicts_and_disabled_users](../../daymark/tests/test_scheduling.py#L147) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP03-003

- **Test ID:** SOP03-003.
- **Requirement:** Record delivered, missed, and substituted lectures; the coordinator and VP reports must match the exact underlying period outcomes, including days with no scheduled teaching.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Coordinator or Principal; Teacher records assigned outcomes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One Mathematics subject, capacity-40 classroom, eight-student class and distinct available/busy substitutes. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/timetable`. Record delivered, missed, and substituted lectures; the coordinator and VP reports must match the exact underlying period outcomes, including days with no scheduled teaching. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP03-003; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_teacher_delivery_and_optimistic_revision](../../daymark/tests/test_scheduling.py#L88), [test_lecture_report_reconciles_each_outcome_and_empty_teaching_day](../../daymark/tests/test_scheduling.py#L238) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.

## SOP03-004

- **Test ID:** SOP03-004.
- **Requirement:** Apply holidays and timetable changes by effective date; preserve completed lecture history and restrict changes to authorized coordinators/campuses.
- **Level:** Real Frappe integration with the database/upstream documents; browser/HTTP companions where linked below.
- **Role and scope:** Coordinator or Principal; Teacher records assigned outcomes. Use the authorized Lahore fixture first; use the independently assigned Multan identity for denial checks.
- **Preconditions:** One Mathematics subject, capacity-40 classroom, eight-student class and distinct available/busy substitutes. Start with the test method’s fresh fixture rather than reusing a completed one-shot browser run.
- **Steps:** Open `/timetable`. Apply holidays and timetable changes by effective date; preserve completed lecture history and restrict changes to authorized coordinators/campuses. Inspect the linked test’s native records; reload the affected screen and sign in again before checking persistence.
- **Expected UI:** Show the saved result, effective dates and counts/amounts required by SOP03-004; rejected inputs show a visible error and retain the form. An unconfigured policy or failed posting must never display success.
- **Expected persistence:** The exact assertions in [test_holiday_foreign_subject_and_room_capacity_rejected](../../daymark/tests/test_scheduling.py#L77), [test_reschedule_collision_rolls_back_then_valid_edit_preserves_identity](../../daymark/tests/test_scheduling.py#L204), [test_future_holiday_amendments_are_audited_and_preserve_past](../../daymark/tests/test_academic_sessions.py#L139) must hold. Preserve source IDs and original snapshots; financial/stock effects use native submit/cancel rather than direct ledger writes.
- **Expected side effects:** Attributable campus/actor audit record for consequential commands; only committed events reach the local inbox. No test sends external messages.
- **Negative companion:** Use the denied-role/foreign-reference branch of the linked tests. Assert both the safe error and unchanged native counts/balances; selected/search results must remain in the same authorized scope.
- **Retry companion:** Reuse the original command key with identical input; compare returned IDs and source document counts. The named concurrency/worker reports cover only their stated races, not every possible interleaving.
- **Evidence:** [native release](evidence/native-release.log); [workflow/matrix](evidence/academic-browser.log); test methods linked above. Exact commands/date/source checkpoint: [verification](verification.md).
- **Status:** IMPLEMENTED; linked checks tested. Manual/browser coverage is limited to the linked report’s named journeys.
- **Limits / next verification:** The linked tests verify the named native assertions. Additional browser/accessibility/manual permutations outside those reports remain NOT RUN.
