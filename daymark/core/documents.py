import frappe
from frappe.model.document import Document


class ProtectedDocument(Document):
    """All application mutations enter through validated, scoped command services."""

    def validate(self):
        if not self.flags.daymark_command and frappe.session.user != "Administrator":
            frappe.throw(
                "Use the authorized Daymark workflow to change this record.", frappe.PermissionError
            )
        if (
            self.doctype
            in {
                "Daymark Audit Event",
                "Daymark Service Event",
                "Daymark Submission Version",
                "Daymark Feedback",
                "Daymark Report Card",
                "Daymark Mark Mapping",
                "Daymark Mark Import",
                "Daymark Study Pack",
                "Daymark Stock Movement",
                "Daymark Purchase Event",
                "Daymark Sale Return",
                "Daymark Credit Allocation",
                "Daymark Staff Policy",
                "Daymark Leave Entitlement",
                "Daymark Payroll Settings",
                "Daymark Vehicle Event",
                "Daymark Transport Route",
                "Daymark Transport Settings",
                "Daymark External Identity",
                "Daymark Accounting Policy",
                "Daymark Purchasing Policy",
                "Daymark Admission Policy",
                "Daymark Grade Policy",
                "Daymark Academic Session",
                "Daymark Calendar Event",
                "Daymark Attendance Policy",
                "Daymark Reorder Policy",
            }
            and not self.is_new()
        ):
            frappe.throw("Historical events cannot be edited.", frappe.PermissionError)

    def on_trash(self):
        if not frappe.flags.in_test:
            frappe.throw(
                "Historical Daymark records must be archived, not deleted.", frappe.PermissionError
            )


def insert_owned(doctype, values, name=None):
    doc = frappe.get_doc({"doctype": doctype, **values})
    doc.flags.daymark_command = True
    return doc.insert(ignore_permissions=True, set_name=name)


def save_owned(doc):
    doc.flags.daymark_command = True
    return doc.save(ignore_permissions=True)
