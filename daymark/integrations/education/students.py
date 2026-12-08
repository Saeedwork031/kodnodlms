import frappe


class DaymarkStudentMixin:
    """Keep upstream customer creation scoped while invitations stay explicit."""

    def validate_user(self):
        if not self.get("custom_daymark_campus"):
            return super().validate_user()

    def create_customer(self):
        if not self.get("custom_daymark_campus"):
            return super().create_customer()
        customer = frappe.get_doc(
            {
                "doctype": "Customer",
                "customer_name": self.student_name,
                "customer_group": self.customer_group or "Student",
                "customer_type": "Individual",
                "custom_daymark_campus": self.custom_daymark_campus,
            }
        ).insert(ignore_permissions=True)
        self.db_set("customer", customer.name, update_modified=False)

    def update_linked_customer(self):
        if not self.get("custom_daymark_campus"):
            return super().update_linked_customer()
        customer = frappe.get_doc("Customer", self.customer)
        if customer.custom_daymark_campus != self.custom_daymark_campus:
            frappe.throw("Student and payer must belong to the same campus.")
        customer.customer_name = self.student_name
        customer.save(ignore_permissions=True)
