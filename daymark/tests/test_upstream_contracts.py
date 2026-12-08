"""Fail visibly when pinned native schema/extension contracts drift."""

import frappe
from frappe.tests import IntegrationTestCase


class TestUpstreamContracts(IntegrationTestCase):
    def test_native_document_fields_used_by_school_adapters_exist(self):
        contracts = {
            "Student": {"first_name", "date_of_birth", "joining_date", "custom_daymark_campus"},
            "Program Enrollment": {"student", "program", "academic_year", "enrollment_date"},
            "Student Attendance": {"student", "student_group", "date", "status", "course_schedule"},
            "Sales Invoice": {
                "customer",
                "company",
                "outstanding_amount",
                "items",
                "custom_daymark_student",
            },
            "Payment Entry": {"party", "references", "unallocated_amount", "base_received_amount"},
            "Stock Ledger Entry": {
                "item_code",
                "warehouse",
                "actual_qty",
                "stock_value_difference",
            },
            "GL Entry": {"company", "account", "debit", "credit", "is_cancelled", "voucher_no"},
            "Salary Slip": {
                "employee",
                "earnings",
                "deductions",
                "net_pay",
                "custom_daymark_payroll_run",
            },
            "Leave Application": {"employee", "total_leave_days", "custom_daymark_hours"},
            "LMS Assignment Submission": {
                "assignment",
                "member",
                "status",
                "comments",
                "evaluator",
            },
            "LMS Quiz Submission": {"quiz", "member", "score"},
            "Assessment Result": {"student", "assessment_plan", "details", "total_score"},
        }
        for doctype, fields in contracts.items():
            with self.subTest(doctype=doctype):
                meta = frappe.get_meta(doctype)
                missing = fields - {f.fieldname for f in meta.fields}
                self.assertFalse(
                    missing, f"Native adapter schema drift: {doctype}: {sorted(missing)}"
                )

    def test_supported_extensions_and_sensitive_storage_contracts(self):
        from frappe.model.base_document import get_controller

        contracts = {
            "Student Attendance": (
                "validate_student",
                "validate_duplication",
                "validate_is_holiday",
            ),
            "LMS Assignment Submission": (
                "enforce_member_ownership",
                "enforce_assignment_access",
                "enforce_grading_permission",
            ),
            "LMS Quiz Submission": ("before_insert", "notify_member"),
        }
        for doctype, methods in contracts.items():
            controller = get_controller(doctype)
            self.assertTrue(
                any(cls.__module__.startswith("daymark.") for cls in controller.__mro__)
            )
            for method in methods:
                self.assertTrue(
                    callable(getattr(controller, method, None)),
                    f"Missing extension contract: {doctype}.{method}",
                )
        self.assertEqual(
            int(frappe.get_meta("Leave Ledger Entry").get_field("leaves").precision), 6
        )
        self.assertEqual(
            frappe.get_meta("Daymark Report Job").get_field("result_file").options, "File"
        )
