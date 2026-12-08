"""Generate the reviewed Daymark-owned DocType definitions; no database writes."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def field(name, kind="Data", options=None, required=False, **kwargs):
    value = {"fieldname": name, "label": name.replace("_", " ").title(), "fieldtype": kind}
    if options:
        value["options"] = options
    if required:
        value["reqd"] = 1
    return value | kwargs


def link(name, target, required=True, **kwargs):
    return field(name, "Link", target, required, **kwargs)


def campus():
    return link("campus", "Daymark Campus")


definitions = {
    "Daymark Campus": [
        field("campus_name", required=True),
        field("school_name", required=True),
        field("abbreviation", required=True),
        link("academic_year", "Academic Year"),
        link("company", "Company", False),
        link("cost_center", "Cost Center", False),
        link("warehouse", "Warehouse", False),
        field("timezone", default="Asia/Karachi"),
        link("holiday_list", "Holiday List", False),
        field("working_days", "JSON"),
        link("currency", "Currency", default="PKR"),
        field("is_demo", "Check"),
        field("active", "Check", default="1"),
        field("setup_step", "Int", default="1"),
        field("setup_fingerprint"),
    ],
    "Daymark Campus Membership": [
        campus(),
        link("user", "User"),
        field(
            "school_role",
            "Select",
            "Owner\nPrincipal\nCoordinator\nAdmissions\nTeacher\nCashier\nAccountant\nInventory\nProcurement\nHR\nTransport\nStudent\nGuardian",
            True,
        ),
        field("active", "Check", default="1"),
    ],
    "Daymark Class": [
        campus(),
        field("class_name", required=True),
        link("academic_year", "Academic Year"),
        link("program", "Program"),
        link("student_group", "Student Group"),
        field("capacity", "Int", default="40"),
        field("active", "Check", default="1"),
    ],
    "Daymark Teaching Assignment": [
        campus(),
        link("school_class", "Daymark Class"),
        link("teacher", "User"),
        field("start_date", "Date", required=True),
        field("end_date", "Date"),
    ],
    "Daymark Enrollment": [
        campus(),
        link("school_class", "Daymark Class"),
        link("student", "Student"),
        link("program_enrollment", "Program Enrollment"),
        field("start_date", "Date", required=True),
        field("end_date", "Date"),
        field("roll_number", "Int", required=True),
        field("source_id"),
    ],
    "Daymark Register Entry": [
        link("student", "Student"),
        field("student_name", required=True),
        field("roll_number", "Int"),
        field("attendance", "Select", "Present\nLate\nAbsent-excused\nAbsent-unexcused", True),
        link("upstream_attendance", "Student Attendance", False),
    ],
    "Daymark Register": [
        campus(),
        link("school_class", "Daymark Class"),
        link("academic_year", "Academic Year"),
        field("school_date", "Date", required=True),
        field("register_kind", "Select", "Daily\nPeriod\nExam", True, default="Daily"),
        field("slot", default="daily"),
        field("state", "Select", "Draft\nSubmitted", True),
        link("course_schedule", "Course Schedule", False),
        field("revision", "Int", default="1"),
        link("submitted_by", "User", False),
        field("submitted_at", "Datetime"),
        field("correction_reason", "Small Text"),
        field("entries", "Table", "Daymark Register Entry", True),
    ],
    "Daymark Audit Event": [
        campus(),
        link("actor", "User"),
        field("action", required=True),
        field("reference_type", required=True),
        field("reference_name", required=True),
        field("details", "JSON"),
        field("request_id"),
    ],
    "Daymark Command": [
        campus(),
        link("actor", "User"),
        field("operation", required=True),
        field("fingerprint", required=True),
        field("response", "JSON"),
        field("state", "Select", "Started\nCompleted", True),
    ],
    "Daymark Outbox": [
        campus(),
        field("event_key", required=True, unique=1),
        field("topic", required=True),
        field("payload", "JSON"),
        field("state", "Select", "Pending\nDelivered\nFailed", True),
        field("attempts", "Int"),
        field("next_attempt", "Datetime"),
        field("last_error", "Small Text"),
        field("delivered_count", "Int"),
        field("suppressed_count", "Int"),
    ],
    "Daymark Notification": [
        campus(),
        link("recipient", "User"),
        link("student", "Student", False),
        field("title", required=True),
        field("body", "Small Text"),
        field("route"),
        field("read", "Check"),
        field("event_key", required=True, unique=1),
        field("topic"),
        field("required_roles", "JSON"),
    ],
    "Daymark Guardian Link": [
        campus(),
        link("guardian_user", "User"),
        link("student", "Student"),
        field("verified", "Check"),
        link("verified_by", "User", False),
    ],
    "Daymark Finance Settings": [
        campus(),
        field("revision", "Int", default="1"),
        field("reason", "Small Text"),
        link("company", "Company"),
        link("cost_center", "Cost Center"),
        link("receivable_account", "Account"),
        link("income_account", "Account"),
        link("cash_account", "Account"),
        link("bank_account", "Account", False),
        link("deposit_account", "Account", False),
        link("approved_by", "User"),
        field("enabled", "Check", default="1"),
    ],
    "Daymark Student Account": [campus(), link("student", "Student"), link("customer", "Customer")],
    "Daymark Admission": [
        campus(),
        link("applicant", "Student Applicant"),
        link("school_class", "Daymark Class"),
        field("application_date", "Date", required=True),
        field("joining_date", "Date", required=True),
        field("kind", "Select", "New\nExisting", True),
        field("state", "Select", "Applied\nApproved\nRejected", True),
        link("guardian", "Guardian", False),
        field("relation", "Select", "Mother\nFather\nOthers", default="Others"),
        field("b_form_status", "Select", "Pending\nReceived\nNot required", True),
        field("documents", "JSON"),
        link("student", "Student", False),
        link("approved_by", "User", False),
        field("revision", "Int", default="1"),
        field("decision_reason", "Small Text"),
        field("source_id", unique=1),
    ],
    "Daymark Followup": [
        campus(),
        field("title", required=True),
        field("reference_type", required=True),
        field("reference_name", required=True),
        field("due_date", "Date", required=True),
        link("assigned_to", "User"),
        field("state", "Select", "Open\nDone", True),
        field("notes", "Small Text"),
    ],
    "Daymark Student Event": [
        campus(),
        link("student", "Student"),
        field(
            "event_type",
            "Select",
            "Admitted\nImported\nPromoted\nTransferred\nLeft\nReadmitted",
            True,
        ),
        field("effective_date", "Date", required=True),
        link("target_campus", "Daymark Campus", False),
        link("target_class", "Daymark Class", False),
        field("reason", "Small Text"),
        link("actor", "User"),
    ],
    "Daymark Fee Policy Line": [
        link("item", "Item"),
        field("label", required=True),
        field("amount", "Currency", required=True),
        field("frequency", "Select", "Monthly\nAdmission\nAnnual", True),
        field("billable_months", "Data", default="1,2,3,4,5,6,7,8,9,10,11,12"),
        field("discountable", "Check", default="1"),
        field("category", "Select", "Fee\nSecurity", default="Fee"),
        field("waivable", "Check"),
    ],
    "Daymark Fee Policy": [
        campus(),
        link("school_class", "Daymark Class"),
        field("title", required=True),
        field("effective_from", "Date", required=True),
        field("effective_to", "Date"),
        field("due_day", "Int", default="10"),
        field("billing_calendar", "Select", "Unconfigured\nMonthly", default="Unconfigured"),
        field("invoice_day", "Int", default="1"),
        field("due_month_offset", "Int", default="0"),
        field(
            "proration", "Select", "Unconfigured\nFull Month\nCalendar Days", default="Unconfigured"
        ),
        field("manual_discount_limit", "Percent"),
        field("sibling_discount", "Percent"),
        field("staff_discount", "Percent"),
        field(
            "security_treatment",
            "Select",
            "Unconfigured\nFee Income\nRefundable Deposit",
            default="Unconfigured",
        ),
        field(
            "security_waiver", "Select", "Unconfigured\nAllowed\nForbidden", default="Unconfigured"
        ),
        link("supersedes", "Daymark Fee Policy", False),
        field("reason", "Small Text"),
        field("version", "Int", default="1"),
        field("state", "Select", "Draft\nApproved\nRetired", True),
        link("approved_by", "User", False),
        field("lines", "Table", "Daymark Fee Policy Line", True),
    ],
    "Daymark Fee Plan": [
        campus(),
        link("student", "Student"),
        link("policy", "Daymark Fee Policy"),
        field("effective_from", "Date", required=True),
        field("effective_to", "Date"),
        field("discount_percent", "Percent"),
        field("discount_reason", "Small Text"),
        field("discount_kind", "Select", "Manual\nSibling\nStaff", default="Manual"),
        link("sibling", "Student", False),
        link("staff_parent", "Employee", False),
        field("waived_items", "JSON"),
        link("supersedes", "Daymark Fee Plan", False),
        field("revision", "Int", default="1"),
        link("approved_by", "User"),
        field("admission_charge_paid", "Check"),
    ],
    "Daymark Billing Run": [
        campus(),
        field("period", required=True),
        field("state", "Select", "Posted", True),
        field("preview_fingerprint", required=True),
        field("result", "JSON"),
        link("posted_by", "User"),
    ],
    "Daymark Billing Charge": [
        campus(),
        link("student", "Student"),
        field("charge_key", required=True, unique=1),
        link("invoice", "Sales Invoice", False),
        link("policy", "Daymark Fee Policy", False),
        field("period", required=True),
        field("calculation", "JSON"),
    ],
}

definitions.update(
    {
        "Daymark Lesson": [
            campus(),
            link("school_class", "Daymark Class"),
            link("schedule", "Course Schedule"),
            link("teacher", "User"),
            link("substitute", "User", False),
            field("school_date", "Date", required=True),
            field("starts_at", "Time", required=True),
            field("ends_at", "Time", required=True),
            link("course", "Course"),
            link("room", "Room"),
            field("state", "Select", "Planned\nDelivered\nMissed\nSubstituted", True),
            field("revision", "Int", default="1"),
            field("notes", "Small Text"),
            link("updated_by", "User", False),
        ],
    }
)

definitions.update(
    {
        "Daymark Invitation": [
            campus(),
            link("invited_user", "User"),
            field("school_role", required=True),
            field("state", "Select", "Pending\nAccepted\nRevoked", True),
            field("expires_at", "Datetime", required=True),
            field("token_hash", required=True, unique=1),
            field("invite_secret", "Password"),
            field("creates_identity", "Check"),
            link("invited_by", "User"),
            field("accepted_at", "Datetime"),
        ],
        "Daymark Student User": [
            campus(),
            link("student", "Student"),
            link("user", "User"),
            field("active", "Check", default="1"),
            link("verified_by", "User"),
        ],
    }
)

definitions.update(
    {
        "Daymark Course Link": [
            campus(),
            link("school_class", "Daymark Class"),
            link("course", "LMS Course"),
            link("teacher", "User"),
            field("revision", "Int", default="1"),
            field("sequence_required", "Check", default="1"),
        ],
        "Daymark Course Enrollment": [
            campus(),
            link("course_link", "Daymark Course Link"),
            link("student", "Student"),
            link("member", "User"),
            link("enrollment", "LMS Enrollment"),
            field("active", "Check", default="1"),
        ],
    }
)

definitions.update(
    {
        "Daymark Homework": [
            campus(),
            link("course_link", "Daymark Course Link"),
            link("lesson", "Course Lesson"),
            link("assignment", "LMS Assignment"),
            link("attachment", "File", False),
            field("title", required=True),
            field("instructions", "Long Text", required=True),
            field("due_at", "Datetime", required=True),
            field("late_policy", "Select", "Reject\nAllow", True),
            field("max_versions", "Int", default="1"),
            field("rubric", "JSON", required=True),
            field("pass_percent", "Percent", default="50"),
            field("state", "Select", "Draft\nPublished", True),
            field("revision", "Int", default="1"),
            link("published_by", "User", False),
        ],
        "Daymark Submission": [
            campus(),
            link("homework", "Daymark Homework"),
            link("student", "Student"),
            link("member", "User"),
            link("native_submission", "LMS Assignment Submission"),
            field("revision", "Int", default="1"),
            field("version", "Int", default="1"),
            field("state", "Select", "Submitted\nGraded", True),
            field("score", "Float"),
            field("max_score", "Float"),
            field("late", "Check"),
        ],
        "Daymark Submission Version": [
            campus(),
            link("submission", "Daymark Submission"),
            field("version", "Int", required=True),
            field("answer", "Long Text"),
            link("attachment", "File", False),
            field("submitted_at", "Datetime", required=True),
            field("late", "Check"),
            link("submitted_by", "User"),
        ],
        "Daymark Feedback": [
            campus(),
            link("submission", "Daymark Submission"),
            field("version", "Int", required=True),
            field("revision", "Int", required=True),
            field("marks", "JSON", required=True),
            field("score", "Float", required=True),
            field("max_score", "Float", required=True),
            field("feedback", "Long Text", required=True),
            link("graded_by", "User"),
            field("graded_at", "Datetime", required=True),
        ],
    }
)

definitions.update(
    {
        "Daymark Grade Policy": [
            campus(),
            field("title", required=True),
            link("grading_scale", "Grading Scale"),
            field("absent_handling", "Select", "Zero\nDefer", True),
            field("effective_from", "Date", required=True),
            field("effective_to", "Date", required=True),
            field("intervals", "JSON", required=True),
            link("approved_by", "User"),
        ],
        "Daymark Exam": [
            campus(),
            link("school_class", "Daymark Class"),
            link("assessment_plan", "Assessment Plan"),
            link("policy", "Daymark Grade Policy"),
            field("title", required=True),
            link("teacher", "User"),
            field("exam_date", "Date", required=True),
            field("starts_at", "Time", required=True),
            field("ends_at", "Time", required=True),
            field("criteria", "JSON", required=True),
            field("state", "Select", "Marking\nReview\nReleased", True),
            field("revision", "Int", default="1"),
            field("release_version", "Int", default="0"),
            link("marked_by", "User", False),
            link("released_by", "User", False),
            field("review_reason", "Small Text"),
            field("attendance_revision", "Int", default="0"),
        ],
        "Daymark Exam Mark": [
            campus(),
            link("exam", "Daymark Exam"),
            link("student", "Student"),
            field("marks", "JSON", required=True),
            field("comment", "Small Text"),
            field("provenance", "JSON"),
            link("marked_by", "User"),
        ],
        "Daymark Mark Mapping": [
            campus(),
            link("exam", "Daymark Exam"),
            field("criterion_index", "Int", required=True),
            field("source_type", "Select", "Homework\nQuiz", True),
            field("source_name", required=True),
            link("course_link", "Daymark Course Link"),
            link("approved_by", "User"),
        ],
        "Daymark Mark Import": [
            campus(),
            link("mapping", "Daymark Mark Mapping"),
            link("student", "Student"),
            field("source_fingerprint", required=True),
            field("snapshot", "JSON", required=True),
            link("prepared_by", "User"),
        ],
        "Daymark Report Card": [
            campus(),
            link("exam", "Daymark Exam"),
            link("student", "Student"),
            field("release_version", "Int", required=True),
            link("assessment_result", "Assessment Result"),
            field("snapshot", "JSON", required=True),
            link("released_by", "User"),
            field("released_at", "Datetime", required=True),
        ],
    }
)

definitions.update(
    {
        "Daymark Question": [
            campus(),
            link("course_link", "Daymark Course Link"),
            link("question", "LMS Question"),
            link("created_by", "User"),
        ],
        "Daymark Quiz": [
            campus(),
            link("course_link", "Daymark Course Link"),
            link("lesson", "Course Lesson"),
            link("quiz", "LMS Quiz"),
            field("title", required=True),
            field("duration_seconds", "Int", required=True),
            field("max_attempts", "Int", required=True),
            field("state", "Select", "Draft\nPublished", True),
            field("revision", "Int", default="1"),
        ],
        "Daymark Quiz Attempt": [
            campus(),
            link("quiz_link", "Daymark Quiz"),
            link("student", "Student"),
            link("member", "User"),
            field("attempt_number", "Int", required=True),
            field("started_at", "Datetime", required=True),
            field("deadline", "Datetime", required=True),
            field("state", "Select", "Started\nSubmitted\nExpired", True),
            field("revision", "Int", default="1"),
            field("answers", "JSON"),
            link("native_submission", "LMS Quiz Submission", False),
            field("score", "Int"),
            field("maximum_score", "Int"),
            field("percentage", "Float"),
            field("passed", "Check"),
        ],
    }
)

definitions.update(
    {
        "Daymark Inventory Settings": [
            campus(),
            link("company", "Company"),
            link("warehouse", "Warehouse"),
            link("adjustment_account", "Account"),
            link("approved_by", "User"),
        ],
        "Daymark Catalog Item": [
            campus(),
            link("company", "Company"),
            field("sku", required=True),
            link("item", "Item"),
            field("title", required=True),
            field("selling_price", "Currency", required=True),
            field("revision", "Int", default="1"),
            link("approved_by", "User"),
            field("active", "Check", default="1"),
        ],
        "Daymark Study Pack": [
            campus(),
            link("company", "Company"),
            field("pack_code", required=True),
            field("title", required=True),
            field("version", "Int", required=True),
            field("components", "JSON", required=True),
            field("selling_price", "Currency", required=True),
            link("approved_by", "User"),
        ],
        "Daymark Stock Movement": [
            campus(),
            link("target_campus", "Daymark Campus", False),
            link("stock_entry", "Stock Entry"),
            field("kind", "Select", "Material Receipt\nMaterial Issue\nMaterial Transfer", True),
            field("reason", "Small Text", required=True),
            link("posted_by", "User"),
        ],
        "Daymark Stock Count": [
            campus(),
            link("warehouse", "Warehouse"),
            field("count_date", "Date", required=True),
            field("period", required=True),
            field("rows", "JSON", required=True),
            field("fingerprint", required=True),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            field("reason", "Small Text", required=True),
            link("counted_by", "User"),
            link("approved_by", "User", False),
            link("reconciliation", "Stock Reconciliation", False),
        ],
    }
)

definitions.update(
    {
        "Daymark Purchase Request": [
            campus(),
            link("company", "Company"),
            link("supplier", "Supplier"),
            field("needed_on", "Date", required=True),
            field("reason", "Small Text", required=True),
            field("rows", "JSON", required=True),
            link("pack", "Daymark Study Pack", False),
            field("pack_quantity", "Int"),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
            link("purchase_order", "Purchase Order", False),
        ],
        "Daymark Purchase Event": [
            campus(),
            link("request", "Daymark Purchase Request"),
            field("kind", "Select", "Receipt\nReturn\nInvoice\nPayment", True),
            field("document_type", required=True),
            field("document_name", required=True),
            field("reason", "Small Text", required=True),
            link("posted_by", "User"),
        ],
        "Daymark Supplier Bill": [
            campus(),
            link("company", "Company"),
            link("supplier", "Supplier"),
            field("bill_number", required=True),
            link("invoice", "Purchase Invoice"),
        ],
        "Daymark Sale": [
            campus(),
            link("company", "Company"),
            link("student", "Student"),
            field("rows", "JSON", required=True),
            link("delivery_note", "Delivery Note"),
            link("invoice", "Sales Invoice", False),
            link("sold_by", "User"),
            field("reason", "Small Text", required=True),
        ],
        "Daymark Sale Return": [
            campus(),
            link("sale", "Daymark Sale"),
            link("delivery_return", "Delivery Note"),
            link("credit_note", "Sales Invoice"),
            field("reason", "Small Text", required=True),
            link("posted_by", "User"),
        ],
        "Daymark Credit Allocation": [
            campus(),
            link("student", "Student"),
            link("credit_note", "Sales Invoice"),
            link("invoice", "Sales Invoice"),
            link("journal_entry", "Journal Entry"),
            field("amount", "Currency", required=True),
            field("reason", "Small Text", required=True),
            link("posted_by", "User"),
        ],
    }
)

definitions.update(
    {
        "Daymark Staff Policy": [
            campus(),
            link("company", "Company"),
            link("holiday_list", "Holiday List"),
            field("title", required=True),
            field("effective_from", "Date", required=True),
            field("daily_hours", "Float", required=True),
            field("leave_year_start_month", "Int", required=True),
            field("annual_paid_days", "Float", required=True),
            field("proration", "Select", "Working Days\nCalendar Days", True),
            field("deposit_percent", "Percent", required=True),
            field("deposit_cap", "Currency", required=True),
            link("approved_by", "User"),
        ],
        "Daymark Employee Profile": [
            campus(),
            link("employee", "Employee"),
            link("user", "User", False),
            link("manager", "User"),
            field("revision", "Int", default="1"),
            field("exit_date", "Date"),
            field("exit_reason", "Small Text"),
            field("access_revoked", "Check", default="0"),
        ],
        "Daymark Contract": [
            campus(),
            link("employee", "Employee"),
            field("effective_from", "Date", required=True),
            field("effective_to", "Date"),
            field("kind", "Select", "Initial\nRevision\nConfirmation", True),
            field("basic_salary", "Currency", required=True),
            field("probation_until", "Date"),
            field("terms", "Small Text", required=True),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            link("proposed_by", "User"),
            link("approved_by", "User", False),
        ],
        "Daymark Staff Period": [
            campus(),
            field("period", required=True),
            field("state", "Select", "Open\nFinalized\nPayroll Closed", True),
            field("revision", "Int", default="1"),
            field("snapshot", "JSON"),
            field("fingerprint"),
            link("finalized_by", "User", False),
            field("reason", "Small Text"),
        ],
        "Daymark Leave Request": [
            campus(),
            link("employee", "Employee"),
            link("policy", "Daymark Staff Policy"),
            field("leave_kind", "Select", "Paid\nUnpaid", True),
            field("from_date", "Date", required=True),
            field("to_date", "Date", required=True),
            field("half_day", "Check"),
            field("half_day_date", "Date"),
            field("hours", "Float", precision=2),
            field("requested_days", "Float", required=True, precision=6),
            field("reason", "Small Text", required=True),
            field(
                "state",
                "Select",
                "Pending\nManager Approved\nValidated\nRejected\nWithdrawn\nCancelled",
                True,
            ),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("manager", "User"),
            link("manager_approved_by", "User", False),
            link("validated_by", "User", False),
            link("leave_application", "Leave Application", False),
        ],
        "Daymark Leave Entitlement": [
            campus(),
            link("employee", "Employee"),
            link("policy", "Daymark Staff Policy"),
            field("year_start", "Date", required=True),
            field("year_end", "Date", required=True),
            link("allocation", "Leave Allocation"),
        ],
    }
)

definitions.update(
    {
        "Daymark Payroll Settings": [
            campus(),
            link("company", "Company"),
            link("cost_center", "Cost Center"),
            *[
                link(name, "Account")
                for name in [
                    "expense_account",
                    "payable_account",
                    "deposit_account",
                    "advance_account",
                    "transport_account",
                    "tax_account",
                    "cash_account",
                ]
            ],
            link("salary_structure", "Salary Structure"),
            field("components", "JSON", required=True),
            field("tax_mode", "Select", "Reviewed withholding\nSynthetic no tax", True),
            field("deposit_timing", "Select", "Confirmation month\nNext full month", True),
            field("policy_reference", "Small Text", required=True),
            link("approved_by", "User"),
        ],
        "Daymark Payroll Run": [
            campus(),
            link("company", "Company"),
            field("period", required=True),
            field("version", "Int", required=True),
            field("state", "Select", "Prepared\nPosted\nPaid\nRejected\nReversed", True),
            field("revision", "Int", default="1"),
            field("preview", "JSON", required=True),
            field("fingerprint", required=True),
            field("native_documents", "JSON"),
            link("prepared_by", "User"),
            link("approved_by", "User", False),
            link("paid_by", "User", False),
            link("accrual_entry", "Journal Entry", False),
            link("payment_entry", "Journal Entry", False),
            field("payment_reference"),
            field("reason", "Small Text"),
        ],
        "Daymark Salary Advance": [
            campus(),
            link("employee", "Employee"),
            field("amount", "Currency", required=True),
            field("installment", "Currency", required=True),
            field("posting_date", "Date", required=True),
            field("first_period", required=True),
            field("reason", "Small Text", required=True),
            field("state", "Select", "Pending\nPaid\nRejected\nReversed", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
            link("journal_entry", "Journal Entry", False),
        ],
        "Daymark Payroll Adjustment": [
            campus(),
            link("employee", "Employee"),
            link("source_run", "Daymark Payroll Run"),
            field("target_period", required=True),
            field("kind", "Select", "Earning\nDeduction", True),
            field("amount", "Currency", required=True),
            field("reason", "Small Text", required=True),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
        ],
    }
)

definitions.update(
    {
        "Daymark Vehicle Profile": [
            campus(),
            link("vehicle", "Vehicle"),
            field("capacity", "Int", required=True),
            field("registration_expires", "Date", required=True),
            field("permit_expires", "Date", required=True),
            field("revision", "Int", default="1"),
            field("enabled", "Check", default="1"),
        ],
        "Daymark Driver Assignment": [
            campus(),
            link("vehicle", "Vehicle"),
            link("employee", "Employee"),
            field("from_date", "Date", required=True),
            field("to_date", "Date", required=True),
            field("state", "Select", "Active\nCancelled", True),
            field("revision", "Int", default="1"),
            field("reason", "Small Text", required=True),
            link("assigned_by", "User"),
        ],
        "Daymark Vehicle Outage": [
            campus(),
            link("vehicle", "Vehicle"),
            field("from_date", "Date", required=True),
            field("to_date", "Date", required=True),
            field("reason", "Small Text", required=True),
            field("state", "Select", "Active\nCancelled", True),
            field("revision", "Int", default="1"),
            link("recorded_by", "User"),
        ],
        "Daymark Odometer Correction": [
            campus(),
            link("vehicle", "Vehicle"),
            field("old_reading", "Int", required=True),
            field("new_reading", "Int", required=True),
            field("reason", "Small Text", required=True),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
        ],
        "Daymark Vehicle Event": [
            campus(),
            link("vehicle", "Vehicle"),
            link("vehicle_log", "Vehicle Log"),
            field("fuel_cost", "Currency"),
            field("service_cost", "Currency"),
            field("bill_reference"),
            field("reason", "Small Text", required=True),
            link("recorded_by", "User"),
        ],
        "Daymark Transport Route": [
            campus(),
            field("route_code", required=True),
            field("title", required=True),
            field("stops", "JSON", required=True),
            field("active", "Check", default="1"),
        ],
        "Daymark Route Service": [
            campus(),
            link("route", "Daymark Transport Route"),
            link("vehicle", "Vehicle"),
            link("driver_assignment", "Daymark Driver Assignment"),
            field("from_date", "Date", required=True),
            field("to_date", "Date", required=True),
            field("state", "Select", "Active\nCancelled", True),
            field("revision", "Int", default="1"),
            field("reason", "Small Text", required=True),
            link("assigned_by", "User"),
        ],
        "Daymark Transport Fare": [
            campus(),
            link("route", "Daymark Transport Route"),
            field("stop_code", required=True),
            field("rider_kind", "Select", "Student\nEmployee", True),
            field("amount", "Currency", required=True),
            field("effective_from", "Date", required=True),
            field("proration", "Select", "Calendar Days\nService Days", True),
            field("billable_months", "JSON", required=True),
            field("due_day", "Int", required=True),
            field("policy_reference", "Small Text", required=True),
            field("state", "Select", "Pending\nApproved\nRejected", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
        ],
        "Daymark Rider Assignment": [
            campus(),
            link("route", "Daymark Transport Route"),
            field("stop_code", required=True),
            field("rider_kind", "Select", "Student\nEmployee", True),
            link("student", "Student", False),
            link("employee", "Employee", False),
            field("from_date", "Date", required=True),
            field("to_date", "Date", required=True),
            field("reason", "Small Text", required=True),
            field("state", "Select", "Active\nCancelled", True),
            field("revision", "Int", default="1"),
            link("assigned_by", "User"),
        ],
        "Daymark Transport Settings": [
            campus(),
            link("company", "Company"),
            link("income_account", "Account"),
            link("item", "Item"),
            link("approved_by", "User"),
        ],
        "Daymark Transport Bill": [
            campus(),
            link("student", "Student"),
            field("period", required=True),
            field("version", "Int", required=True),
            field("snapshot", "JSON", required=True),
            link("invoice", "Sales Invoice"),
            field("state", "Select", "Posted\nReversed", True),
            link("posted_by", "User"),
        ],
    }
)

definitions.update(
    {
        "Daymark Import Batch": [
            campus(),
            field(
                "kind",
                "Select",
                "Students\nStaff Attendance\nOpening Balances",
                True,
                default="Students",
            ),
            link("school_class", "Daymark Class", False),
            link("policy_reference", "Daymark Accounting Policy", False),
            field("source_system", required=True),
            field("mapping", "JSON"),
            field("source_fingerprint", required=True),
            field("state", "Select", "Draft\nQueued\nRunning\nPaused\nCompleted\nCancelled", True),
            field("revision", "Int", default="1"),
            link("requested_by", "User"),
            link("approved_by", "User", False),
            field("total", "Int"),
            field("last_activity", "Datetime"),
            field("last_error", "Small Text"),
        ],
        "Daymark Import Row": [
            campus(),
            link("batch", "Daymark Import Batch"),
            field("row_number", "Int", required=True),
            field("external_id"),
            field("normalized_data", "JSON", required=True),
            field("fingerprint"),
            field("state", "Select", "Ready\nAccepted\nSkipped\nRejected", True),
            field("error", "Small Text"),
            link("student", "Student", False),
            link("application", "Daymark Admission", False),
            field("record_type"),
            field("record_name"),
        ],
        "Daymark External Identity": [
            campus(),
            field("source_system", required=True),
            field("kind", "Select", "Student\nGuardian\nStaff Attendance\nOpening Balances", True),
            field("external_id", required=True),
            field("fingerprint", required=True),
            field("record_name", required=True),
            link("first_batch", "Daymark Import Batch"),
        ],
    }
)

children = {"Daymark Register Entry", "Daymark Fee Policy Line"}
definitions["Daymark Service Event"] = [
    field("operator_reference", required=True),
    field("fingerprint", required=True),
    field("previous", "JSON"),
    field("result", "JSON", required=True),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Service Account"] = [
    field("state", "Select", "Trial\nActive\nSuspended\nClosed", True),
    field("plan_name", required=True),
    field("trial_ends_on", "Date"),
    field("export_policy", "Select", "Owner exports\nNo access", True),
    field("enforce_modules", "Check", default="1"),
    field("revision", "Int", default="1"),
    field("reason", "Small Text", required=True),
    field("operator_reference", required=True),
]
definitions["Daymark Module Activation"] = [
    campus(),
    field("module_key", required=True),
    field("enabled", "Check"),
    field("revision", "Int", default="1"),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Support Grant"] = [
    campus(),
    link("operator", "User"),
    link("granted_by", "User"),
    field("expires_at", "Datetime", required=True),
    field("active", "Check", default="1"),
    field("reason", "Small Text", required=True),
    link("revoked_by", "User", False),
]
definitions["Daymark Notification Preference"] = [
    campus(),
    link("user", "User"),
    field("muted_topics", "JSON"),
]
definitions["Daymark Accounting Policy"] = [
    campus(),
    field("version", "Int", required=True),
    field("principal_limit", "Currency", required=True),
    field("approval_days", "Int", required=True),
    field("journal_accounts", "JSON", required=True),
    link("opening_account", "Account", False),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Finance Request"] = [
    campus(),
    field(
        "kind", "Select", "Expense\nJournal\nOpening\nCreditRefund\nAdvanceRefund\nReverse", True
    ),
    field("source_key", required=True, unique=1),
    field("source_reference", required=True),
    field("payload", "JSON", required=True),
    field("amount", "Currency", required=True),
    field("state", "Select", "Pending\nPosted\nRejected\nReversed", True),
    field("revision", "Int", default="1"),
    link("policy", "Daymark Accounting Policy"),
    link("requested_by", "User"),
    link("approved_by", "User", False),
    field("expires_at", "Datetime"),
    field("decision_reason", "Small Text"),
    field("document_type"),
    field("document_name"),
    link("student", "Student", False),
    field("result", "JSON"),
]
definitions["Daymark Report Job"] = [
    campus(),
    field("query", "JSON", required=True),
    field("state", "Select", "Queued\nRunning\nCompleted\nCancelled\nFailed", True),
    link("requested_by", "User"),
    field("lease"),
    field("started_at", "Datetime"),
    field("completed_at", "Datetime"),
    field("summary", "JSON"),
    link("result_file", "File", False),
    field("last_error", "Small Text"),
]
definitions["Daymark Billing Job"] = [
    campus(),
    field("period", required=True),
    field("command", "JSON", required=True),
    field("state", "Select", "Queued\nRunning\nCompleted\nFailed", True),
    link("requested_by", "User"),
    field("lease"),
    field("started_at", "Datetime"),
    field("completed_at", "Datetime"),
    field("result", "JSON"),
    field("last_error", "Small Text"),
]
definitions["Daymark Purchasing Policy"] = [
    campus(),
    field("effective_from", "Date", required=True),
    field("version", "Int", required=True),
    field("urgent_enabled", "Check"),
    field("urgent_limit", "Currency"),
    field("reason", "Small Text", required=True),
    link("approved_by", "User"),
]
definitions["Daymark Purchase Request"].extend(
    [field("urgent", "Check"), link("urgent_policy", "Daymark Purchasing Policy", False)]
)
definitions["Daymark Deposit Return"] = [
    campus(),
    link("employee", "Employee"),
    field("amount", "Currency", required=True),
    field("posting_date", "Date", required=True),
    field("reason", "Small Text", required=True),
    field("state", "Select", "Pending\nPaid\nRejected\nReversed", True),
    field("revision", "Int", default="1"),
    link("requested_by", "User"),
    link("approved_by", "User", False),
    link("journal_entry", "Journal Entry", False),
]
definitions["Daymark Account Recovery"] = [
    campus(),
    link("user", "User"),
    link("issued_by", "User"),
    field("verification_reason", "Small Text", required=True),
    field("expires_at", "Datetime", required=True),
    field("completed_at", "Datetime"),
    field("state", "Select", "Pending\nUsed\nRevoked", True),
    field("token_hash", unique=1, required=True),
    field("recovery_secret", "Password"),
]
definitions["Daymark Admission"].extend(
    [
        link("admission_policy", "Daymark Admission Policy", False),
        link("fee_plan", "Daymark Fee Plan", False),
    ]
)
definitions["Daymark Grade Policy"].append(field("promotion_grades", "JSON"))
definitions["Daymark Student Event"].append(
    link("promotion_report_card", "Daymark Report Card", False)
)
definitions["Daymark Admission Policy"] = [
    campus(),
    field("version", "Int", required=True),
    field("effective_from", "Date", required=True),
    field("fee_plan_mode", "Select", "Manual review\nAutomatic class policy", True),
    field("required_documents", "JSON"),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Private Document"] = [
    campus(),
    field("kind", "Select", "Admission\nEmployee", True),
    field("record_name", required=True),
    field("category", required=True),
    link("file", "File", False),
    field("state", "Select", "Active\nRetired", True),
    link("uploaded_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Academic Session"] = [
    campus(),
    link("academic_year", "Academic Year"),
    field("starts_on", "Date", required=True),
    field("ends_on", "Date", required=True),
    link("holiday_list", "Holiday List"),
    field("working_days", "JSON"),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Calendar Event"] = [
    campus(),
    link("academic_year", "Academic Year"),
    link("holiday_list", "Holiday List"),
    field("school_date", "Date", required=True),
    field("is_holiday", "Check"),
    field("previous_holiday", "Check"),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
definitions["Daymark Attendance Policy"] = [
    campus(),
    field("version", "Int", required=True),
    field("effective_from", "Date", required=True),
    field("late_credit", "Select", "Full\nNone", True),
    field("excused_denominator", "Select", "Include\nExclude", True),
    link("approved_by", "User"),
    field("reason", "Small Text", required=True),
]
for name, fields in definitions.items():
    slug = name.lower().replace(" ", "_")
    folder = ROOT / "daymark/daymark_school/doctype" / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "__init__.py").touch()
    child = name in children
    schema = {
        "doctype": "DocType",
        "name": name,
        "module": "Daymark School",
        "custom": 0,
        "istable": int(child),
        "engine": "InnoDB",
        "track_changes": 0 if name in {"Daymark Invitation", "Daymark Account Recovery"} else 1,
        "autoname": "hash",
        "allow_rename": 0,
        "field_order": [f["fieldname"] for f in fields],
        "fields": fields,
        "sort_field": "modified",
        "sort_order": "DESC",
        "permissions": [] if child else [{"role": "System Manager", "read": 1}],
    }
    if name == "Daymark Campus":
        schema["title_field"] = "campus_name"
    if name == "Daymark Class":
        schema["title_field"] = "class_name"
    (folder / f"{slug}.json").write_text(json.dumps(schema, indent=2) + "\n")
    base = "Document" if child else "ProtectedDocument"
    source = (
        "from frappe.model.document import Document\n"
        if child
        else "from daymark.core.documents import ProtectedDocument\n"
    )
    source += f"\n\nclass {name.replace(' ', '')}({base}):\n    pass\n"
    (folder / f"{slug}.py").write_text(source)

for path in (ROOT / "daymark").rglob("*.py"):
    for parent in path.parents:
        if parent == ROOT:
            break
        (parent / "__init__.py").touch(exist_ok=True)
print(f"Generated {len(definitions)} owned DocTypes.")
