app_name = "daymark"
app_title = "Daymark"
app_publisher = "Daymark"
app_description = "School operations and learning in one campus-aware workspace"
app_email = "support@example.invalid"
app_license = "GPL-3.0-or-later"
required_apps = ["erpnext", "education", "hrms", "payments", "lms"]

after_install = "daymark.setup.install.after_install"
after_migrate = "daymark.setup.install.after_migrate"
before_request = ["daymark.core.permissions.protect_upstream_api"]
website_route_rules = [{"from_route": "/daymark/<path:app_path>", "to_route": "daymark"}]

extend_doctype_class = {
    "Salary Slip": ["daymark.integrations.hrms.payroll.DaymarkSalarySlipMixin"],
    "Leave Application": ["daymark.integrations.hrms.leave.DaymarkLeaveApplicationMixin"],
    "Attendance": ["daymark.integrations.hrms.leave.DaymarkStaffAttendanceMixin"],
    "Stock Reconciliation": ["daymark.integrations.erpnext.stock.DaymarkStockReconciliationMixin"],
    "LMS Quiz Submission": ["daymark.integrations.learning.quizzes.DaymarkQuizSubmissionMixin"],
    "Assessment Result": [
        "daymark.integrations.education.assessments.DaymarkAssessmentResultMixin"
    ],
    "LMS Assignment Submission": [
        "daymark.integrations.learning.assignments.DaymarkSubmissionMixin"
    ],
    "Student": ["daymark.integrations.education.students.DaymarkStudentMixin"],
    "Student Attendance": ["daymark.integrations.education.attendance.DaymarkAttendanceMixin"],
}

has_permission = {
    "Journal Entry": "daymark.core.permissions.journal_permission",
    "Salary Structure": "daymark.integrations.hrms.access.structure_permission",
    "Salary Slip": "daymark.integrations.hrms.access.salary_permission",
    "Employee": "daymark.integrations.hrms.access.permission",
    "File": "daymark.core.permissions.file_permission",
    "Account": "daymark.core.permissions.account_permission",
    "Item": "daymark.core.permissions.item_permission",
    "Customer": "daymark.core.permissions.customer_permission",
    "Supplier": "daymark.core.permissions.supplier_permission",
    "Sales Invoice": "daymark.core.permissions.invoice_permission",
    "Purchase Invoice": "daymark.core.permissions.purchase_invoice_permission",
}
permission_query_conditions = {
    "Journal Entry": "daymark.core.permissions.journal_query",
    "Salary Structure": "daymark.integrations.hrms.access.structure_query",
    "Salary Slip": "daymark.integrations.hrms.access.salary_query",
    "Employee": "daymark.integrations.hrms.access.query",
    "Account": "daymark.core.permissions.account_query",
    "Item": "daymark.core.permissions.item_query",
    "Customer": "daymark.core.permissions.customer_query",
    "Supplier": "daymark.core.permissions.supplier_query",
    "Sales Invoice": "daymark.core.permissions.invoice_query",
    "Purchase Invoice": "daymark.core.permissions.purchase_invoice_query",
}
scheduler_events = {
    "all": [
        "daymark.jobs.outbox.drain",
        "daymark.imports.worker.drain",
        "daymark.operations.health.tick",
        "daymark.reporting.worker.drain",
        "daymark.fees.jobs.drain",
        "daymark.assessments.quizzes.expire_attempts",
    ],
    "daily": ["daymark.jobs.outbox.due_followups", "daymark.employees.services.process_exits"],
}
