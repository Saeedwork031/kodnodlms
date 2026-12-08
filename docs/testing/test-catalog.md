# Executable native test catalog

These methods run through `pnpm test:integration` on the guarded disposable site. [Latest run](evidence/native-release.log). Requirements and narrower companions: [traceability](../requirements-traceability.md).

## academic_sessions

- [test_new_session_retains_original_calendar_roster_and_report](../../daymark/tests/test_academic_sessions.py#L52)
- [test_overlapping_session_and_foreign_class_session_rejected](../../daymark/tests/test_academic_sessions.py#L90)
- [test_terms_are_campus_scoped_and_must_fit_without_overlap](../../daymark/tests/test_academic_sessions.py#L116)
- [test_future_holiday_amendments_are_audited_and_preserve_past](../../daymark/tests/test_academic_sessions.py#L139)

## accounting

- [test_advance_partial_allocation_retry_no_new_cash_and_scope](../../daymark/tests/test_accounting.py#L145)
- [test_advance_refund_reconciles_and_approved_reverse_restores_balance](../../daymark/tests/test_accounting.py#L165)
- [test_opening_receivable_uses_temporary_account_original_date_and_no_admission](../../daymark/tests/test_accounting.py#L202)
- [test_expense_journal_and_reversal_balance_and_remain_independently_approved](../../daymark/tests/test_accounting.py#L235)
- [test_self_approval_limit_expiry_and_closed_period_are_denied](../../daymark/tests/test_accounting.py#L259)
- [test_revoked_requester_and_other_campus_control_accounts_are_denied](../../daymark/tests/test_accounting.py#L296)
- [test_credit_refund_consumes_only_available_credit_and_cannot_cross_student](../../daymark/tests/test_accounting.py#L350)

## admissions

- [test_pending_form_has_seven_day_followup_and_approval_enrolls_once](../../daymark/tests/test_admissions.py#L58)
- [test_guardian_can_be_reused_for_siblings_without_merging_payers](../../daymark/tests/test_admissions.py#L87)
- [test_reject_requires_reason_and_does_not_create_student](../../daymark/tests/test_admissions.py#L109)
- [test_cross_campus_class_and_guardian_are_rejected](../../daymark/tests/test_admissions.py#L121)
- [test_existing_import_and_source_id_are_explicit](../../daymark/tests/test_admissions.py#L137)
- [test_followup_records_received_document_and_audit](../../daymark/tests/test_admissions.py#L155)

## assessments

- [test_profile_and_promotion_require_current_released_approved_grade](../../daymark/tests/test_assessments.py#L149)
- [test_results_are_private_until_independent_release_and_native_records_reconcile](../../daymark/tests/test_assessments.py#L231)
- [test_correction_amends_native_result_and_preserves_released_snapshot](../../daymark/tests/test_assessments.py#L248)
- [test_missing_attendance_out_of_range_marks_and_self_release_are_rejected](../../daymark/tests/test_assessments.py#L302)
- [test_changed_exam_attendance_requires_another_review](../../daymark/tests/test_assessments.py#L326)
- [test_foreign_teacher_and_cross_student_portal_read_are_denied](../../daymark/tests/test_assessments.py#L351)
- [test_mapped_learning_score_retains_provenance_and_requires_independent_release](../../daymark/tests/test_assessments.py#L489)
- [test_changed_formative_score_blocks_review_and_manual_override_needs_reason](../../daymark/tests/test_assessments.py#L545)
- [test_mapping_requires_principal_approval_and_does_not_allow_another_class](../../daymark/tests/test_assessments.py#L588)

## assignments

- [test_native_submission_retry_grading_and_learning_progress](../../daymark/tests/test_assignments.py#L150)
- [test_feedback_history_survives_resubmission_and_stale_grading_is_rejected](../../daymark/tests/test_assignments.py#L172)
- [test_late_policy_uses_server_time_and_rejects_after_cutoff](../../daymark/tests/test_assignments.py#L192)
- [test_private_image_reencoded_and_download_permission_revoked_with_enrollment](../../daymark/tests/test_assignments.py#L212)
- [test_unsafe_file_and_forged_grading_are_rejected_without_saved_submission](../../daymark/tests/test_assignments.py#L242)
- [test_unpublished_foreign_teacher_and_out_of_range_marks_are_denied](../../daymark/tests/test_assignments.py#L265)
- [test_exact_campus_deadline_accepts_before_and_at_but_rejects_after](../../daymark/tests/test_assignments.py#L281)
- [test_oversized_valid_image_fails_before_creating_submission](../../daymark/tests/test_assignments.py#L313)

## attendance

- [test_submit_persists_native_records_and_dashboard](../../daymark/tests/test_attendance.py#L46)
- [test_lost_response_retry_has_one_effect](../../daymark/tests/test_attendance.py#L68)
- [test_key_reuse_with_changed_input_is_conflict](../../daymark/tests/test_attendance.py#L82)
- [test_stale_revision_is_conflict](../../daymark/tests/test_attendance.py#L90)
- [test_correction_cancels_only_changed_upstream_row_and_audits](../../daymark/tests/test_attendance.py#L99)
- [test_assigned_teacher_can_submit_but_cannot_correct](../../daymark/tests/test_attendance.py#L130)
- [test_other_campus_and_foreign_student_are_denied](../../daymark/tests/test_attendance.py#L144)
- [test_exam_register_does_not_overwrite_daily_native_attendance](../../daymark/tests/test_attendance.py#L160)
- [test_forged_exam_slot_is_rejected_before_any_write](../../daymark/tests/test_attendance.py#L211)
- [test_monthly_report_excludes_drafts_holidays_and_preserves_unmarked](../../daymark/tests/test_attendance.py#L221)
- [test_daily_register_cannot_smuggle_a_period_reference](../../daymark/tests/test_attendance.py#L244)

## attendance_policy

- [test_unconfigured_percentage_then_exact_approved_credit](../../daymark/tests/test_attendance_policy.py#L44)
- [test_future_version_preserves_report_and_forbids_retroactive_rewrite](../../daymark/tests/test_attendance_policy.py#L73)

## billing

- [test_existing_student_cannot_acquire_admission_fee_via_client_flag](../../daymark/tests/test_billing.py#L95)
- [test_new_admission_is_billed_once_and_item_discount_is_respected](../../daymark/tests/test_billing.py#L106)
- [test_supplemental_batch_is_allowed_without_rebilling_prior_students](../../daymark/tests/test_billing.py#L140)
- [test_stale_preview_and_ambiguous_midmonth_policy_are_rejected_atomically](../../daymark/tests/test_billing.py#L155)
- [test_security_liability_and_zero_waiver_reconcile_without_revenue_inflation](../../daymark/tests/test_billing.py#L180)
- [test_unconfigured_calendar_security_rule_and_forbidden_waiver_block_posting](../../daymark/tests/test_billing.py#L249)
- [test_sibling_eligibility_rechecks_active_enrollment_and_shared_guardian](../../daymark/tests/test_billing.py#L272)
- [test_staff_parent_uses_scoped_employment_dates_and_approved_rate](../../daymark/tests/test_billing.py#L312)
- [test_future_policy_and_waiver_versions_preserve_posted_history_and_reject_overlap](../../daymark/tests/test_billing.py#L359)
- [test_partial_month_calendar_days_and_waiver_are_explained_and_round_once](../../daymark/tests/test_billing.py#L416)
- [test_two_partial_plans_cannot_create_the_same_monthly_obligation](../../daymark/tests/test_billing.py#L441)

## billing_jobs

- [test_interrupted_native_batch_rolls_back_then_expired_lease_recovers_once](../../daymark/tests/test_billing_jobs.py#L58)
- [test_revoked_requester_cannot_post_queued_charges](../../daymark/tests/test_billing_jobs.py#L88)

## commerce

- [test_purchase_ten_sets_return_one_bill_nine_and_pay_once](../../daymark/tests/test_commerce.py#L148)
- [test_partial_receipt_over_receipt_billing_and_duplicate_supplier_number](../../daymark/tests/test_commerce.py#L215)
- [test_request_permissions_urgent_policy_and_failed_post_are_atomic](../../daymark/tests/test_commerce.py#L261)
- [test_pack_sale_return_book_and_allocate_credit_without_cash](../../daymark/tests/test_commerce.py#L318)
- [test_separate_delivery_and_invoice_snapshot_and_insufficient_stock](../../daymark/tests/test_commerce.py#L401)
- [test_return_and_credit_deny_foreign_student_and_wrong_source](../../daymark/tests/test_commerce.py#L440)
- [test_urgent_policy_limit_independent_approval_and_native_order_retry](../../daymark/tests/test_commerce.py#L502)
- [test_changed_urgent_policy_invalidates_pending_review](../../daymark/tests/test_commerce.py#L556)

## courses

- [test_sync_uses_native_enrollment_and_retries_preserve_progress](../../daymark/tests/test_courses.py#L114)
- [test_unpublished_locked_and_foreign_lessons_are_denied](../../daymark/tests/test_courses.py#L142)
- [test_withdrawal_removes_access_without_deleting_progress](../../daymark/tests/test_courses.py#L159)
- [test_published_course_outline_is_frozen_and_teacher_is_scoped](../../daymark/tests/test_courses.py#L174)

## exit_adjustments

- [test_reviewed_backdated_exit_retains_invoice_attendance_and_stops_future_billing](../../daymark/tests/test_exit_adjustments.py#L109)
- [test_changed_financial_snapshot_requires_new_review_and_rejection_preserves_enrollment](../../daymark/tests/test_exit_adjustments.py#L176)
- [test_foreign_teacher_and_missing_acknowledgement_are_denied](../../daymark/tests/test_exit_adjustments.py#L199)

## finance

- [test_5000_invoice_3000_receipt_2000_due_balances_ledger](../../daymark/tests/test_finance.py#L68)
- [test_payment_retry_creates_one_receipt](../../daymark/tests/test_finance.py#L95)
- [test_duplicate_charge_reference_cannot_create_second_invoice](../../daymark/tests/test_finance.py#L111)
- [test_overpayment_and_cross_student_allocation_are_rejected](../../daymark/tests/test_finance.py#L117)
- [test_advance_is_unallocated_and_can_be_reversed](../../daymark/tests/test_finance.py#L129)
- [test_closed_period_and_teacher_posting_are_rejected](../../daymark/tests/test_finance.py#L144)
- [test_native_account_item_invoice_access_is_denied_outside_posting](../../daymark/tests/test_finance.py#L154)

## finance_setup

- [test_explicit_mapping_retry_and_native_invoice_receipt](../../daymark/tests/test_finance_setup.py#L80)
- [test_invalid_accounts_stale_revision_and_posted_mapping_change_are_denied](../../daymark/tests/test_finance_setup.py#L108)
- [test_foreign_company_and_shared_cost_center_are_denied](../../daymark/tests/test_finance_setup.py#L142)
- [test_school_roles_cannot_create_unscoped_companies_or_change_mapping](../../daymark/tests/test_finance_setup.py#L177)

## identity

- [test_one_use_invitation_sets_password_and_membership](../../daymark/tests/test_identity.py#L44)
- [test_existing_account_must_sign_in_and_password_cannot_be_reset](../../daymark/tests/test_identity.py#L76)
- [test_expiry_cross_scope_and_self_escalation_denied](../../daymark/tests/test_identity.py#L86)
- [test_owner_can_remove_other_role_but_not_self_or_owner](../../daymark/tests/test_identity.py#L104)
- [test_owner_revokes_invitation_and_old_link_cannot_be_used](../../daymark/tests/test_identity.py#L136)
- [test_recovery_one_use_expiry_replacement_and_no_secret_audit](../../daymark/tests/test_identity.py#L168)
- [test_recovery_rechecks_issuer_authority_and_all_target_campuses](../../daymark/tests/test_identity.py#L206)

## imports

- [test_dry_run_reports_duplicate_invalid_and_foreign_rows_before_mutations](../../daymark/tests/test_imports.py#L77)
- [test_resumed_chunks_deduplicate_students_guardians_and_preserve_original_dates](../../daymark/tests/test_imports.py#L102)
- [test_crashed_chunk_rolls_back_only_uncommitted_work_and_access_revocation_pauses](../../daymark/tests/test_imports.py#L139)
- [test_cancellation_preserves_accepted_rows_and_export_escapes_formulas](../../daymark/tests/test_imports.py#L170)
- [test_capacity_change_after_preview_rejects_row_without_partial_admission](../../daymark/tests/test_imports.py#L186)

## inventory

- [test_receipt_issue_and_native_ledgers_reconcile](../../daymark/tests/test_inventory.py#L134)
- [test_transfer_preserves_company_stock_and_denies_foreign_campus](../../daymark/tests/test_inventory.py#L165)
- [test_negative_stock_and_unapproved_prices_are_rejected](../../daymark/tests/test_inventory.py#L192)
- [test_monthly_count_requires_independent_approval_and_retries_once](../../daymark/tests/test_inventory.py#L216)
- [test_stock_movement_after_count_requires_rejection_and_recount](../../daymark/tests/test_inventory.py#L254)
- [test_pack_version_preserves_component_allocations_and_no_pack_stock](../../daymark/tests/test_inventory.py#L313)
- [test_campus_reorder_versions_advise_without_posting_stock](../../daymark/tests/test_inventory.py#L345)
- [test_inventory_officer_can_read_but_cannot_approve_reorder_policy](../../daymark/tests/test_inventory.py#L384)

## lifecycle

- [test_trial_expiry_suspension_export_policy_restore_and_audit](../../daymark/tests/test_lifecycle.py#L85)
- [test_real_course_activation_prerequisites_retry_disable_and_conflict](../../daymark/tests/test_lifecycle.py#L115)
- [test_support_requires_grant_and_is_readonly_scoped_and_audited](../../daymark/tests/test_lifecycle.py#L172)
- [test_support_expiry_revocation_and_disabled_identity_are_immediate](../../daymark/tests/test_lifecycle.py#L203)
- [test_local_operator_authority_idempotency_and_owner_invitation](../../daymark/tests/test_lifecycle.py#L224)
- [test_suspended_private_file_denial_and_owner_report_worker_export](../../daymark/tests/test_lifecycle.py#L277)

## lookups

- [test_pages_search_and_retained_selection_reach_every_authorized_student](../../daymark/tests/test_lookups.py#L41)
- [test_role_purpose_foreign_selected_record_and_query_injection_are_denied](../../daymark/tests/test_lookups.py#L54)
- [test_pagination_and_dynamic_table_input_are_rejected](../../daymark/tests/test_lookups.py#L71)

## onboarding

- [test_calendar_identity_uses_complete_campus_id](../../daymark/tests/test_onboarding.py#L13)

## operational_imports

- [test_staff_dry_run_rejects_bad_rows_and_retries_without_duplicate_days](../../daymark/tests/test_operational_imports.py#L134)
- [test_staff_closed_month_and_duplicate_workday_cannot_be_imported](../../daymark/tests/test_operational_imports.py#L163)
- [test_opening_independent_approval_posts_once_and_balances_native_ledger](../../daymark/tests/test_operational_imports.py#L184)
- [test_opening_approver_is_independent_and_limit_covers_whole_batch](../../daymark/tests/test_operational_imports.py#L228)
- [test_opening_uncommitted_chunk_rolls_back_and_revoked_creator_pauses](../../daymark/tests/test_operational_imports.py#L246)
- [test_staff_and_finance_import_rows_remain_separately_authorized](../../daymark/tests/test_operational_imports.py#L283)

## operator_recovery

- [test_trusted_owner_recovery_is_idempotent_and_audited_without_secret](../../daymark/tests/test_operator_recovery.py#L32)
- [test_school_accounts_and_non_owner_targets_cannot_use_console_recovery](../../daymark/tests/test_operator_recovery.py#L51)

## outbox

- [test_delivery_retry_creates_one_notification](../../daymark/tests/test_outbox.py#L37)
- [test_campus_event_identifiers_do_not_collide](../../daymark/tests/test_outbox.py#L46)
- [test_failure_rolls_back_notifications_and_keeps_business_event](../../daymark/tests/test_outbox.py#L53)
- [test_revoked_recipient_is_skipped](../../daymark/tests/test_outbox.py#L70)
- [test_preferences_read_state_and_role_revocation_are_enforced](../../daymark/tests/test_outbox.py#L83)
- [test_absence_targets_verified_guardian_once_and_revocation_hides_notice](../../daymark/tests/test_outbox.py#L141)

## payroll

- [test_deposit_ten_native_payrolls_then_zero_and_liability](../../daymark/tests/test_payroll.py#L208)
- [test_approval_payment_retry_reversal_and_scoped_payslip](../../daymark/tests/test_payroll.py#L232)
- [test_advance_recovery_adjustment_and_ledger_reconciliation](../../daymark/tests/test_payroll.py#L287)
- [test_native_failure_rolls_back_slips_journals_and_period_close](../../daymark/tests/test_payroll.py#L348)
- [test_hourly_unpaid_and_midmonth_contract_proration](../../daymark/tests/test_payroll.py#L369)
- [test_join_exit_proration_uses_native_employee_boundaries](../../daymark/tests/test_payroll.py#L416)
- [test_reviewed_withholding_missing_review_and_native_tax_liability](../../daymark/tests/test_payroll.py#L464)
- [test_changed_preview_and_closed_accounting_period_are_atomic](../../daymark/tests/test_payroll.py#L500)
- [test_missing_finalization_negative_net_and_scope](../../daymark/tests/test_payroll.py#L542)
- [test_exited_employee_deposit_return_is_independent_bounded_balanced_and_reversible](../../daymark/tests/test_payroll.py#L576)

## people

- [test_leave_reassignment_revokes_previous_approval_and_preserves_audit](../../daymark/tests/test_people.py#L81)
- [test_contract_history_approvals_and_private_fields](../../daymark/tests/test_people.py#L233)
- [test_two_stage_leave_posts_only_after_hr_validation_and_cancels_once](../../daymark/tests/test_people.py#L268)
- [test_pending_balance_overlap_holidays_and_withdrawal](../../daymark/tests/test_people.py#L292)
- [test_hourly_leave_native_fraction_and_remaining_attendance](../../daymark/tests/test_people.py#L320)
- [test_staff_month_revisions_finalization_reopening_and_student_separation](../../daymark/tests/test_people.py#L365)
- [test_missing_days_employment_exit_and_synchronous_revocation](../../daymark/tests/test_people.py#L442)
- [test_unpaid_leave_closed_payroll_and_atomic_native_failure](../../daymark/tests/test_people.py#L481)
- [test_future_exit_enforced_without_scheduler](../../daymark/tests/test_people.py#L522)
- [test_new_session_assigns_future_hrms_calendar_without_rewriting_old_calendar](../../daymark/tests/test_people.py#L550)

## portals

- [test_verified_siblings_have_separate_real_balances](../../daymark/tests/test_portals.py#L61)
- [test_guessed_child_and_foreign_campus_are_denied](../../daymark/tests/test_portals.py#L95)
- [test_relationship_revocation_takes_effect_immediately](../../daymark/tests/test_portals.py#L102)

## private_documents

- [test_optional_images_preserve_automatic_fee_plan_and_bform_followup](../../daymark/tests/test_private_documents.py#L83)
- [test_imported_students_do_not_receive_new_admission_plan_or_document_block](../../daymark/tests/test_private_documents.py#L131)
- [test_private_images_are_sanitized_and_denied_after_scope_revocation](../../daymark/tests/test_private_documents.py#L154)
- [test_invalid_and_oversized_content_never_creates_completed_document](../../daymark/tests/test_private_documents.py#L188)
- [test_personnel_files_are_available_to_hr_and_not_employee_classroom_role](../../daymark/tests/test_private_documents.py#L197)

## quizzes

- [test_native_scoring_retry_and_learning_completion](../../daymark/tests/test_quizzes.py#L140)
- [test_answer_keys_are_absent_and_bank_is_denied_to_students](../../daymark/tests/test_quizzes.py#L163)
- [test_server_deadline_expires_attempt_without_accepting_late_answers](../../daymark/tests/test_quizzes.py#L182)
- [test_changed_revision_foreign_questions_and_forged_choices_are_rejected](../../daymark/tests/test_quizzes.py#L201)
- [test_wrong_answer_is_scored_zero_and_does_not_complete_lesson](../../daymark/tests/test_quizzes.py#L221)

## reporting

- [test_finance_metrics_reconcile_native_receipts_dues_and_balanced_company](../../daymark/tests/test_reporting.py#L68)
- [test_unmarked_is_distinct_and_network_attendance_reconciles](../../daymark/tests/test_reporting.py#L121)
- [test_private_report_file_scope_cancellation_and_lease_recovery](../../daymark/tests/test_reporting.py#L149)
- [test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday](../../daymark/tests/test_reporting.py#L187)
- [test_failed_notification_retry_is_scoped_and_health_does_not_claim_unseen_worker](../../daymark/tests/test_reporting.py#L216)
- [test_revoked_requester_does_not_publish_an_export](../../daymark/tests/test_reporting.py#L243)

## scheduling

- [test_native_schedule_conflict_and_idempotency](../../daymark/tests/test_scheduling.py#L64)
- [test_holiday_foreign_subject_and_room_capacity_rejected](../../daymark/tests/test_scheduling.py#L77)
- [test_teacher_delivery_and_optimistic_revision](../../daymark/tests/test_scheduling.py#L88)
- [test_failed_recurrence_rolls_back_all_lessons](../../daymark/tests/test_scheduling.py#L107)
- [test_substitute_suggestions_and_locked_save_exclude_conflicts_and_disabled_users](../../daymark/tests/test_scheduling.py#L147)
- [test_reschedule_collision_rolls_back_then_valid_edit_preserves_identity](../../daymark/tests/test_scheduling.py#L204)
- [test_lecture_report_reconciles_each_outcome_and_empty_teaching_day](../../daymark/tests/test_scheduling.py#L238)

## students

- [test_transfer_keeps_origin_and_effective_rosters](../../daymark/tests/test_students.py#L52)
- [test_exit_then_readmission_uses_same_student_and_preserves_history](../../daymark/tests/test_students.py#L75)
- [test_stale_transition_and_capacity_are_rejected](../../daymark/tests/test_students.py#L90)
- [test_native_class_identity_uses_full_scope_not_short_campus_prefix](../../daymark/tests/test_students.py#L99)
- [test_teacher_cannot_move_student_or_see_foreign_profile](../../daymark/tests/test_students.py#L147)

## transaction_recovery

- [test_rolled_back_financial_attempt_replays_once_without_duplicate_gl](../../daymark/tests/test_transaction_recovery.py#L48)
- [test_exhausted_contention_is_visible_and_leaves_no_posting](../../daymark/tests/test_transaction_recovery.py#L78)

## transport

- [test_guardian_transport_schedule_and_notice_recheck_verified_relationship](../../daymark/tests/test_transport.py#L196)
- [test_effective_fares_preserve_invoice_and_native_payroll_history](../../daymark/tests/test_transport.py#L344)
- [test_capacity_duplicate_foreign_scope_and_unavailable_vehicle](../../daymark/tests/test_transport.py#L390)
- [test_midmonth_proration_reversal_and_history_guards](../../daymark/tests/test_transport.py#L446)
- [test_vehicle_costs_odometer_correction_and_driver_history](../../daymark/tests/test_transport.py#L494)
- [test_foreign_rider_fare_approval_and_atomic_billing_failure](../../daymark/tests/test_transport.py#L553)
- [test_service_day_fare_segments_and_frozen_source_details](../../daymark/tests/test_transport.py#L600)
- [test_replacement_capacity_atomicity_expiry_and_retained_service_history](../../daymark/tests/test_transport.py#L619)
- [test_combined_fee_batch_owns_one_transport_obligation_and_retries_once](../../daymark/tests/test_transport.py#L690)

## upstream_contracts

- [test_native_document_fields_used_by_school_adapters_exist](../../daymark/tests/test_upstream_contracts.py#L8)
- [test_supported_extensions_and_sensitive_storage_contracts](../../daymark/tests/test_upstream_contracts.py#L54)

