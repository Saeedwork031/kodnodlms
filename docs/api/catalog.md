# Current API catalog

Methods use `/api/method/daymark.api.v1.<module>.<method>`. Mutations require the session CSRF token; domain commands accept a strict `payload`, while explicitly listed download/export commands use their named scoped parameters. JSON success is `{message:{ok:true,data:...}}`; errors include code, message, fields and request_id. `assignments.download` returns a private JPEG; `reporting.download` is an audited POST returning private CSV with no-store caching. Public invitation methods are explicitly decorated and rate-limited.

| Module | Function | Transport | Parameters | Input model |
| --- | --- | --- | --- | --- |
| academics | `workspace` | GET | `campus: str` | Scoped query |
| academics | `master` | POST | `payload: dict` | `MasterCommand` |
| academics | `assign_teacher` | POST | `payload: dict` | `TeacherAssignment` |
| academics | `create_session` | POST | `payload: dict` | `SessionCommand` |
| academics | `activate_session` | POST | `payload: dict` | `ActivateSession` |
| academics | `create_term` | POST | `payload: dict` | `TermCommand` |
| academics | `change_holiday` | POST | `payload: dict` | `HolidayCommand` |
| accounting | `workspace` | GET | `campus: str` | Scoped query |
| accounting | `detail` | GET | `campus: str, request: str` | Scoped query |
| accounting | `balances` | GET | `campus: str, student: str` | Scoped query |
| accounting | `configure` | POST | `payload: dict` | `PolicyCommand` |
| accounting | `create` | POST | `payload: dict` | `RequestCommand` |
| accounting | `decide` | POST | `payload: dict` | `DecisionCommand` |
| accounting | `allocate` | POST | `payload: dict` | `AllocationCommand` |
| admissions | `workspace` | GET | `campus: str` | Scoped query |
| admissions | `guardian` | POST | `payload: dict` | `GuardianCommand` |
| admissions | `apply` | POST | `payload: dict` | `ApplicationCommand` |
| admissions | `decide` | POST | `payload: dict` | `DecisionCommand` |
| admissions | `complete_followup` | POST | `payload: dict` | `FollowupCommand` |
| admissions | `configure` | POST | `payload: dict` | `PolicyCommand` |
| assessments | `workspace` | GET | `campus: str` | Scoped query |
| assessments | `detail` | GET | `campus: str, exam: str` | Scoped query |
| assessments | `report_cards` | GET | `campus: str, student: str` | Scoped query |
| assessments | `policy` | POST | `payload: dict` | `GradePolicyCommand` |
| assessments | `create` | POST | `payload: dict` | `ExamCommand` |
| assessments | `marks` | POST | `payload: dict` | `MarkCommand` |
| assessments | `review` | POST | `payload: dict` | `ReviewCommand` |
| assessments | `approve_mapping` | POST | `payload: dict` | `MappingCommand` |
| assessments | `import_marks` | POST | `payload: dict` | `ImportMarksCommand` |
| assignments | `workspace` | GET | `campus: str` | Scoped query |
| assignments | `detail` | GET | `campus: str, homework: str` | Scoped query |
| assignments | `create` | POST | `payload: dict` | `HomeworkCommand` |
| assignments | `publish` | POST | `payload: dict` | `PublishCommand` |
| assignments | `submit` | POST | `payload: dict` | `SubmissionCommand` |
| assignments | `grade` | POST | `payload: dict` | `GradeCommand` |
| assignments | `download` | GET | `campus: str, file: str` | Scoped query |
| attendance | `register` | GET | `campus: str, school_class: str, school_date: str, register_kind: str, slot: str` | Scoped query |
| attendance | `submit` | POST | `payload: dict` | `RegisterCommand` |
| attendance | `monthly` | GET | `campus: str, school_class: str, month: str` | Scoped query |
| attendance | `policies` | GET | `campus: str` | Scoped query |
| attendance | `configure` | POST | `payload: dict` | `AttendancePolicyCommand` |
| courses | `workspace` | GET | `campus: str` | Scoped query |
| courses | `detail` | GET | `campus: str, course_link: str` | Scoped query |
| courses | `create` | POST | `payload: dict` | `CourseCommand` |
| courses | `outline` | POST | `payload: dict` | `OutlineCommand` |
| courses | `publish` | POST | `payload: dict` | `PublishCommand` |
| courses | `sync` | POST | `payload: dict` | `SyncCommand` |
| courses | `progress` | POST | `payload: dict` | `ProgressCommand` |
| documents | `listing` | GET | `campus: str, kind: str, record: str` | Scoped query |
| documents | `upload` | POST | `payload: dict` | `UploadCommand` |
| documents | `retire` | POST | `payload: dict` | `RetireCommand` |
| documents | `download` | GET | `campus: str, document: str` | Scoped query |
| employees | `workspace` | GET | `campus: str` | Scoped query |
| employees | `detail` | GET | `campus: str, employee: str` | Scoped query |
| employees | `configure` | POST | `payload: dict` | `PolicyCommand` |
| employees | `create` | POST | `payload: dict` | `EmployeeCommand` |
| employees | `contract` | POST | `payload: dict` | `ContractCommand` |
| employees | `review` | POST | `payload: dict` | `ReviewCommand` |
| employees | `exit_employee` | POST | `payload: dict` | `ExitCommand` |
| fees | `workspace` | GET | `campus: str` | Scoped query |
| fees | `setup_options` | GET | `campus: str, company: str | None` | Scoped query |
| fees | `create_company` | POST | `payload: dict` | `CompanyCommand` |
| fees | `create_cost_center` | POST | `payload: dict` | `CostCenterCommand` |
| fees | `configure` | POST | `payload: dict` | `MappingCommand` |
| fees | `policies` | GET | `campus: str, student: str | None` | Scoped query |
| fees | `demo_setup` | POST | `payload: dict` | `FinanceSetup` |
| fees | `invoice` | POST | `payload: dict` | `InvoiceCommand` |
| fees | `payment` | POST | `payload: dict` | `PaymentCommand` |
| fees | `reverse` | POST | `payload: dict` | `ReverseCommand` |
| fees | `policy` | POST | `payload: dict` | `PolicyCommand` |
| fees | `plan` | POST | `payload: dict` | `PlanCommand` |
| fees | `preview` | GET | `campus: str, period: str` | Scoped query |
| fees | `post_batch` | POST | `payload: dict` | `BillingCommand` |
| fees | `billing_job` | GET | `campus: str, name: str` | Scoped query |
| fleet | `workspace` | GET | `campus: str, day: str | None` | Scoped query |
| fleet | `detail` | GET | `campus: str, vehicle: str` | Scoped query |
| fleet | `create_vehicle` | POST | `payload: dict` | `VehicleCommand` |
| fleet | `update_vehicle` | POST | `payload: dict` | `VehicleUpdate` |
| fleet | `assign_driver` | POST | `payload: dict` | `DriverCommand` |
| fleet | `outage` | POST | `payload: dict` | `OutageCommand` |
| fleet | `cancel_assignment` | POST | `payload: dict` | `CancelCommand` |
| fleet | `record_log` | POST | `payload: dict` | `LogCommand` |
| fleet | `correct_odometer` | POST | `payload: dict` | `CorrectionCommand` |
| fleet | `review_correction` | POST | `payload: dict` | `CorrectionReview` |
| identity | `workspace` | GET | `campus: str` | Scoped query |
| identity | `invite` | POST | `payload: dict` | `InviteCommand` |
| identity | `invitation_link` | POST | `campus: str, name: str` | Scoped query |
| identity | `invitation_info` | POST | `token: str` | Scoped query |
| identity | `accept` | POST | `payload: dict` | `AcceptInvitation` |
| identity | `membership` | POST | `payload: dict` | `MembershipCommand` |
| identity | `student_link` | POST | `payload: dict` | `LinkCommand` |
| identity | `revoke_invitation` | POST | `payload: dict` | `RevokeInvitation` |
| identity | `issue_recovery` | POST | `payload: dict` | `RecoveryCommand` |
| identity | `recovery_link` | POST | `campus: str, name: str` | Scoped query |
| identity | `recover` | POST | `payload: dict` | `RecoverPassword` |
| imports | `workspace` | GET | `campus: str` | Scoped query |
| imports | `detail` | GET | `campus: str, batch: str, offset: int, limit: int` | Scoped query |
| imports | `stage` | POST | `payload: dict` | `StageCommand` |
| imports | `review` | POST | `payload: dict` | `ReviewCommand` |
| imports | `export_students` | POST | `campus: str, school_class: str` | Scoped query |
| inventory | `workspace` | GET | `campus: str, q: str, page: int` | Scoped query |
| inventory | `configure` | POST | `payload: dict` | `ConfigureCommand` |
| inventory | `item` | POST | `payload: dict` | `CatalogCommand` |
| inventory | `price` | POST | `payload: dict` | `PriceCommand` |
| inventory | `approve_reorder` | POST | `payload: dict` | `ReorderCommand` |
| inventory | `move` | POST | `payload: dict` | `MoveCommand` |
| inventory | `count` | POST | `payload: dict` | `CountCommand` |
| inventory | `review_count` | POST | `payload: dict` | `CountReview` |
| leave | `workspace` | GET | `campus: str` | Scoped query |
| leave | `request` | POST | `payload: dict` | `RequestCommand` |
| leave | `review` | POST | `payload: dict` | `ReviewCommand` |
| lifecycle | `workspace` | GET | `campus: str | None` | Scoped query |
| lifecycle | `activate` | POST | `payload: dict` | `ActivationCommand` |
| lifecycle | `grant_support` | POST | `payload: dict` | `GrantCommand` |
| lifecycle | `revoke_support` | POST | `payload: dict` | `RevokeCommand` |
| lookups | `search` | GET | `campus: str, purpose: str, kind: str, q: str, page: int, page_size: int, selected: str, student: str` | `Lookup` |
| notifications | `workspace` | GET | `campus: str` | Scoped query |
| notifications | `read` | POST | `payload: dict` | `ReadCommand` |
| notifications | `preferences` | POST | `payload: dict` | `PreferenceCommand` |
| notifications | `reassign_leave` | POST | `payload: dict` | `ReassignCommand` |
| onboarding | `campus` | POST | `payload: dict` | `CampusSetup` |
| onboarding | `school_class` | POST | `payload: dict` | `ClassSetup` |
| onboarding | `samples` | POST | `payload: dict` | `SampleClass` |
| operations | `live` | GET | `` | Scoped query |
| operations | `readiness` | GET | `campus: str` | Scoped query |
| operations | `workspace` | GET | `campus: str` | Scoped query |
| operations | `retry` | POST | `payload: dict` | `RetryCommand` |
| payroll | `workspace` | GET | `campus: str` | Scoped query |
| payroll | `preparation` | GET | `campus: str, period: str` | Scoped query |
| payroll | `detail` | GET | `campus: str, run: str` | Scoped query |
| payroll | `payslips` | GET | `campus: str` | Scoped query |
| payroll | `configure` | POST | `payload: dict` | `SettingsCommand` |
| payroll | `demo_setup` | POST | `payload: dict` | `DemoSetup` |
| payroll | `prepare` | POST | `payload: dict` | `PrepareCommand` |
| payroll | `review` | POST | `payload: dict` | `ReviewCommand` |
| payroll | `advance` | POST | `payload: dict` | `AdvanceCommand` |
| payroll | `adjustment` | POST | `payload: dict` | `AdjustmentCommand` |
| payroll | `review_request` | POST | `payload: dict` | `AuxiliaryReview` |
| payroll | `deposit_return` | POST | `payload: dict` | `DepositReturnCommand` |
| portals | `children` | GET | `campus: str` | Scoped query |
| portals | `dashboard` | GET | `campus: str, student: str` | Scoped query |
| purchasing | `workspace` | GET | `campus: str` | Scoped query |
| purchasing | `detail` | GET | `campus: str, request: str` | Scoped query |
| purchasing | `supplier` | POST | `payload: dict` | `SupplierCommand` |
| purchasing | `request` | POST | `payload: dict` | `RequestCommand` |
| purchasing | `review` | POST | `payload: dict` | `ApprovalCommand` |
| purchasing | `receive` | POST | `payload: dict` | `ReceiptCommand` |
| purchasing | `return_goods` | POST | `payload: dict` | `ReturnCommand` |
| purchasing | `bill` | POST | `payload: dict` | `BillCommand` |
| purchasing | `pay` | POST | `payload: dict` | `PayCommand` |
| purchasing | `urgent_policy` | POST | `payload: dict` | `UrgentPolicyCommand` |
| quizzes | `bank` | GET | `campus: str, course_link: str` | Scoped query |
| quizzes | `detail` | GET | `campus: str, quiz_link: str` | Scoped query |
| quizzes | `question` | POST | `payload: dict` | `QuestionCommand` |
| quizzes | `create` | POST | `payload: dict` | `QuizCommand` |
| quizzes | `publish` | POST | `payload: dict` | `QuizPublishCommand` |
| quizzes | `start` | POST | `payload: dict` | `StartCommand` |
| quizzes | `save` | POST | `payload: dict` | `AttemptCommand` |
| quizzes | `finish` | POST | `payload: dict` | `AttemptCommand` |
| reporting | `workspace` | GET | `campus: str` | Scoped query |
| reporting | `create` | POST | `payload: dict` | `CreateCommand` |
| reporting | `cancel` | POST | `payload: dict` | `CancelCommand` |
| reporting | `detail` | GET | `campus: str, job: str` | Scoped query |
| reporting | `download` | POST | `campus: str, job: str` | Scoped query |
| sales | `workspace` | GET | `campus: str` | Scoped query |
| sales | `detail` | GET | `campus: str, sale: str` | Scoped query |
| sales | `create` | POST | `payload: dict` | `SaleCommand` |
| sales | `invoice` | POST | `payload: dict` | `InvoiceCommand` |
| sales | `return_goods` | POST | `payload: dict` | `ReturnCommand` |
| sales | `allocate` | POST | `payload: dict` | `AllocateCommand` |
| scheduling | `workspace` | GET | `campus: str, starts_on: str, ends_on: str` | Scoped query |
| scheduling | `create` | POST | `payload: dict` | `ScheduleCommand` |
| scheduling | `update` | POST | `payload: dict` | `LessonCommand` |
| scheduling | `substitutes` | GET | `campus: str, lesson: str` | Scoped query |
| scheduling | `reschedule` | POST | `payload: dict` | `RescheduleCommand` |
| school | `classes` | GET | `campus: str` | Scoped query |
| school | `roster` | GET | `campus: str, school_class: str, school_date: str | None` | Scoped query |
| school | `overview` | GET | `campus: str, school_date: str | None` | Scoped query |
| school | `notifications` | GET | `campus: str` | Scoped query |
| session | `bootstrap` | GET | `` | Scoped query |
| staff_attendance | `register` | GET | `campus: str, attendance_date: str` | Scoped query |
| staff_attendance | `month` | GET | `campus: str, period: str` | Scoped query |
| staff_attendance | `mark` | POST | `payload: dict` | `MarkCommand` |
| staff_attendance | `transition` | POST | `payload: dict` | `PeriodCommand` |
| students | `profile` | GET | `campus: str, student: str, period: str | None` | Scoped query |
| students | `transition` | POST | `payload: dict` | `Transition` |
| students | `exit_preview` | GET | `campus: str, student: str, effective_date: str` | Scoped query |
| students | `exit_history` | GET | `campus: str, student: str` | Scoped query |
| students | `request_exit` | POST | `payload: dict` | `ExitRequest` |
| students | `review_exit` | POST | `payload: dict` | `ExitReview` |
| study_packs | `workspace` | GET | `campus: str` | Scoped query |
| study_packs | `create` | POST | `payload: dict` | `PackCommand` |
| transport | `workspace` | GET | `campus: str` | Scoped query |
| transport | `billing_preview` | GET | `campus: str, period: str` | Scoped query |
| transport | `configure` | POST | `payload: dict` | `SettingsCommand` |
| transport | `create_route` | POST | `payload: dict` | `RouteCommand` |
| transport | `assign_service` | POST | `payload: dict` | `ServiceCommand` |
| transport | `replace_service` | POST | `payload: dict` | `ReplaceServiceCommand` |
| transport | `propose_fare` | POST | `payload: dict` | `FareCommand` |
| transport | `review_fare` | POST | `payload: dict` | `FareReview` |
| transport | `assign_rider` | POST | `payload: dict` | `RiderCommand` |
| transport | `end_assignment` | POST | `payload: dict` | `EndCommand` |
| transport | `post_billing` | POST | `payload: dict` | `BillCommand` |
| transport | `reverse_billing` | POST | `payload: dict` | `ReverseBill` |

Generated from implemented endpoint signatures, not a claim of complete HTTP coverage. Mutation models are colocated with their modules. Two native schema/extension contract checks passed against pinned apps; real HTTP tests check representative response/error/download shapes. Fully generated response schemas and exhaustive per-endpoint contracts remain pending.
