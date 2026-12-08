import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

SCOPED = [
    "Academic Term",
    "Student",
    "Student Group",
    "Program Enrollment",
    "Student Attendance",
    "Guardian",
    "Customer",
    "Sales Invoice",
    "Payment Entry",
    "Purchase Order",
    "Purchase Receipt",
    "Purchase Invoice",
    "Delivery Note",
    "Stock Entry",
    "Stock Reconciliation",
    "Employee",
    "Attendance",
    "Leave Application",
    "Salary Slip",
    "Salary Structure",
    "Salary Structure Assignment",
    "Additional Salary",
    "Leave Allocation",
    "Leave Type",
    "Holiday List Assignment",
    "Payroll Entry",
    "Vehicle",
    "Vehicle Log",
    "LMS Course",
    "LMS Enrollment",
    "LMS Assignment",
    "LMS Assignment Submission",
    "LMS Quiz",
    "LMS Question",
    "LMS Quiz Submission",
    "Course Schedule",
    "Course Chapter",
    "Course Lesson",
    "LMS Course Progress",
    "Student Applicant",
    "Journal Entry",
    "Item",
    "Supplier",
    "Instructor",
    "Course",
    "Room",
    "Assessment Plan",
    "Assessment Result",
    "Grading Scale",
]


def after_install():
    for role, desk in [("Daymark User", 1), ("Daymark Owner", 1)]:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk}).insert()
    after_migrate()
    # Daymark invitations are explicit. Upstream student insertion must not send welcome emails.
    frappe.db.set_single_value("Education Settings", "user_creation_skip", 1)
    frappe.db.set_single_value("Website Settings", "disable_signup", 1)


def after_migrate():
    from frappe.desk.page.setup_wizard.install_fixtures import update_genders

    from daymark.integrations.erpnext.finance import ensure_school_masters

    if not frappe.db.exists("Role", "Daymark Operator"):
        frappe.get_doc(
            {"doctype": "Role", "role_name": "Daymark Operator", "desk_access": 0}
        ).insert(ignore_permissions=True)

    update_genders()
    ensure_school_masters()
    # This read capability is denied by hooks outside a narrowly scoped posting adapter.
    for doctype in (
        "Account",
        "Item",
        "Sales Invoice",
        "Purchase Invoice",
        "Customer",
        "Supplier",
        "Employee",
        "Salary Slip",
        "Salary Structure",
        "Journal Entry",
    ):
        if frappe.db.exists("Role", "Daymark User") and not frappe.db.exists(
            "Custom DocPerm", {"parent": doctype, "role": "Daymark User", "permlevel": 0}
        ):
            from frappe.permissions import add_permission

            add_permission(doctype, "Daymark User", ptype="read")
    fields = {}
    for doctype in SCOPED:
        if not frappe.db.exists("DocType", doctype):
            continue
        fields[doctype] = [
            {
                "fieldname": "custom_daymark_campus",
                "label": "Daymark Campus",
                "fieldtype": "Link",
                "options": "Daymark Campus",
                "read_only": 1,
                "no_copy": 1,
                "allow_on_submit": 1,
            }
        ]
    fields.setdefault("Instructor", []).append(
        {
            "fieldname": "custom_daymark_user",
            "label": "Daymark User",
            "fieldtype": "Link",
            "options": "User",
            "read_only": 1,
        }
    )
    fields.setdefault("Sales Invoice", []).append(
        {
            "fieldname": "custom_daymark_student",
            "label": "Daymark Student",
            "fieldtype": "Link",
            "options": "Student",
            "read_only": 1,
            "allow_on_submit": 1,
        }
    )
    fields.setdefault("Payment Entry", []).append(
        {
            "fieldname": "custom_daymark_student",
            "label": "Daymark Student",
            "fieldtype": "Link",
            "options": "Student",
            "read_only": 1,
            "allow_on_submit": 1,
        }
    )
    fields.setdefault("Leave Application", []).append(
        {
            "fieldname": "custom_daymark_hours",
            "label": "Daymark Leave Hours",
            "fieldtype": "Float",
            "precision": 2,
            "read_only": 1,
        }
    )
    for doctype in ["Salary Slip", "Salary Structure Assignment", "Additional Salary"]:
        fields.setdefault(doctype, []).append(
            {
                "fieldname": "custom_daymark_payroll_run",
                "label": "Daymark Payroll Run",
                "fieldtype": "Link",
                "options": "Daymark Payroll Run",
                "read_only": 1,
                "no_copy": 1,
            }
        )
    create_custom_fields(fields, update=True)
    make_property_setter("Student", "student_email_id", "reqd", 0, "Check", for_doctype=False)
    # HRMS defaults to tenths of a day; Daymark's hourly leave requires exact fractions.
    for doctype, fieldname in [
        ("Leave Application", "total_leave_days"),
        ("Leave Ledger Entry", "leaves"),
    ]:
        make_property_setter(doctype, fieldname, "precision", "6", "Int", for_doctype=False)
        # Frappe 16 persists Float precision in DECIMAL scale. Metadata alone would
        # still round a quarter day to 0.3 in the original decimal(21,1) column.
        frappe.db.updatedb(doctype, frappe.get_meta(doctype, cached=False))
    # A period may have supplemental batches; charge keys prevent a second charge.
    if frappe.db.exists("DocType", "Daymark Billing Run"):
        indexes = frappe.db.sql("SHOW INDEX FROM `tabDaymark Billing Run`", as_dict=True)
        if any(row.Key_name == "unique_campus_period" for row in indexes):
            frappe.db.sql_ddl(
                "ALTER TABLE `tabDaymark Billing Run` DROP INDEX `unique_campus_period`"
            )
    for doctype, columns in [
        ("Daymark Import Row", ["batch", "row_number"]),
        ("Daymark Accounting Policy", ["campus", "version"]),
        ("Daymark Purchasing Policy", ["campus", "version"]),
        ("Daymark Admission Policy", ["campus", "version"]),
        ("Daymark Academic Session", ["campus", "academic_year"]),
        ("Daymark Attendance Policy", ["campus", "effective_from"]),
        ("Daymark Attendance Policy", ["campus", "version"]),
        ("Daymark Reorder Policy", ["campus", "item", "version"]),
        ("Daymark Fee Policy", ["campus", "school_class", "version"]),
        ("Daymark Notification Preference", ["campus", "user"]),
        ("Daymark Module Activation", ["campus", "module_key"]),
        ("Daymark External Identity", ["campus", "source_system", "kind", "external_id"]),
        ("Daymark Class", ["campus", "class_name", "academic_year"]),
        ("Daymark Inventory Settings", ["campus"]),
        ("Daymark Inventory Settings", ["warehouse"]),
        ("Daymark Catalog Item", ["company", "sku"]),
        ("Daymark Catalog Item", ["item"]),
        ("Daymark Study Pack", ["company", "pack_code", "version"]),
        ("Daymark Stock Movement", ["stock_entry"]),
        ("Daymark Stock Count", ["campus", "warehouse", "period"]),
        ("Daymark Purchase Event", ["document_type", "document_name"]),
        ("Daymark Supplier Bill", ["company", "supplier", "bill_number"]),
        ("Daymark Sale", ["delivery_note"]),
        ("Daymark Sale", ["invoice"]),
        ("Daymark Sale Return", ["credit_note"]),
        ("Daymark Credit Allocation", ["journal_entry"]),
        ("Daymark Staff Policy", ["campus", "effective_from"]),
        ("Daymark Payroll Settings", ["campus"]),
        ("Daymark Vehicle Profile", ["vehicle"]),
        ("Daymark Vehicle Event", ["vehicle_log"]),
        ("Daymark Transport Route", ["campus", "route_code"]),
        ("Daymark Transport Fare", ["route", "stop_code", "rider_kind", "effective_from"]),
        ("Daymark Transport Settings", ["campus"]),
        ("Daymark Transport Bill", ["campus", "student", "period", "version"]),
        ("Daymark Payroll Run", ["campus", "period", "version"]),
        ("Daymark Employee Profile", ["employee"]),
        ("Daymark Employee Profile", ["user"]),
        ("Daymark Employee Profile", ["campus", "user"]),
        ("Daymark Staff Period", ["campus", "period"]),
        ("Daymark Leave Entitlement", ["employee", "year_start"]),
        ("Daymark Campus Membership", ["campus", "user", "school_role"]),
        ("Daymark Register", ["campus", "school_class", "school_date", "register_kind", "slot"]),
        ("Daymark Enrollment", ["school_class", "student", "start_date"]),
        ("Daymark Teaching Assignment", ["school_class", "teacher", "start_date"]),
        ("Daymark Finance Settings", ["campus"]),
        ("Daymark Student Account", ["campus", "student"]),
        ("Daymark Fee Plan", ["campus", "student", "effective_from"]),
        ("Daymark Billing Run", ["campus", "period", "preview_fingerprint"]),
        ("Daymark Lesson", ["schedule"]),
        ("Daymark Question", ["question"]),
        ("Daymark Quiz", ["quiz"]),
        ("Daymark Quiz Attempt", ["quiz_link", "student", "attempt_number"]),
        ("Daymark Grade Policy", ["grading_scale"]),
        ("Daymark Exam", ["assessment_plan"]),
        ("Daymark Exam Mark", ["exam", "student"]),
        ("Daymark Mark Mapping", ["exam", "criterion_index"]),
        ("Daymark Mark Import", ["mapping", "student", "source_fingerprint"]),
        ("Daymark Report Card", ["exam", "student", "release_version"]),
        ("Daymark Homework", ["assignment"]),
        ("Daymark Submission", ["homework", "student"]),
        ("Daymark Submission Version", ["submission", "version"]),
        ("Daymark Feedback", ["submission", "revision"]),
        ("Daymark Course Link", ["course"]),
        ("Daymark Course Enrollment", ["course_link", "student"]),
        ("Daymark Student User", ["campus", "student"]),
        ("Daymark Student User", ["campus", "user"]),
        ("Daymark Guardian Link", ["campus", "guardian_user", "student"]),
    ]:
        if frappe.db.exists("DocType", doctype):
            frappe.db.add_unique(doctype, columns)
    from daymark.academics.calendar import retain_current

    for campus in frappe.get_all("Daymark Campus", pluck="name"):
        retain_current(campus)
