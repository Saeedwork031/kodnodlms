"""Narrow extensions for Daymark hourly leave and traceable native attendance amendments."""

from decimal import Decimal

import frappe
from frappe.utils import getdate

from daymark.core.errors import require
from daymark.employees.policies import policy_on, working_dates


class DaymarkLeaveApplicationMixin:
    def after_insert(self):
        if not self.custom_daymark_campus:
            return super().after_insert()

    def on_update(self):
        # Daymark notifications are emitted by the owning command after its final transition.
        # Native HRMS broadcasts are not campus-scoped and must not expose these records.
        if not self.custom_daymark_campus:
            return super().on_update()

    def publish_update(self):
        if not self.custom_daymark_campus:
            return super().publish_update()

    def notify_employee(self):
        if not self.custom_daymark_campus:
            return super().notify_employee()

    def validate_balance_leaves(self):
        if not self.custom_daymark_hours:
            return super().validate_balance_leaves()
        from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

        require(
            self.custom_daymark_campus and getdate(self.from_date) == getdate(self.to_date),
            "Hourly leave requires one campus workday.",
        )
        policy = policy_on(self.custom_daymark_campus, self.from_date)
        require(
            working_dates(policy, self.from_date, self.to_date),
            "Hourly leave cannot use a holiday.",
        )
        hours = Decimal(str(self.custom_daymark_hours))
        require(
            0 < hours <= Decimal(str(policy.daily_hours)), "Leave hours exceed the daily schedule."
        )
        self.total_leave_days = float(
            (hours / Decimal(str(policy.daily_hours))).quantize(Decimal("0.000001"))
        )
        if not frappe.db.get_value("Leave Type", self.leave_type, "is_lwp"):
            available = get_leave_balance_on(
                self.employee,
                self.leave_type,
                self.from_date,
                self.to_date,
                consider_all_leaves_in_the_allocation_period=True,
                for_consumption=True,
                leave_application=None if self.is_new() else self.name,
            )
            require(
                Decimal(str(available.leave_balance_for_consumption))
                >= Decimal(str(self.total_leave_days)),
                "Insufficient paid leave balance.",
                "CONFLICT",
                409,
            )

    def validate_attendance(self):
        if not self.custom_daymark_hours:
            return super().validate_attendance()
        require(
            not frappe.db.exists(
                "Attendance",
                {"employee": self.employee, "attendance_date": self.from_date, "docstatus": 1},
            ),
            "Correct or remove the existing attendance before validating hourly leave; mark the remaining working hours afterwards.",
            "CONFLICT",
            409,
        )

    def update_attendance(self):
        if not self.custom_daymark_campus:
            return super().update_attendance()
        if self.custom_daymark_hours or self.status != "Approved":
            return
        policy = policy_on(self.custom_daymark_campus, self.from_date)
        for day in working_dates(policy, self.from_date, self.to_date):
            prior = frappe.db.get_value(
                "Attendance",
                {"employee": self.employee, "attendance_date": day, "docstatus": 1},
                "name",
            )
            if prior:
                old = frappe.get_doc("Attendance", prior)
                require(
                    old.status in {"Absent", "Half Day"} and not old.leave_application,
                    "Existing attendance must be corrected before validating this leave.",
                    "CONFLICT",
                    409,
                )
                old.flags.ignore_permissions = True
                old.cancel()
            half = self.half_day and getdate(self.half_day_date) == day
            doc = frappe.get_doc(
                {
                    "doctype": "Attendance",
                    "employee": self.employee,
                    "company": self.company,
                    "attendance_date": day,
                    "status": "Half Day" if half else "On Leave",
                    "half_day_status": "Present" if half else None,
                    "leave_type": self.leave_type,
                    "leave_application": self.name,
                    "custom_daymark_campus": self.custom_daymark_campus,
                    "working_hours": float(policy.daily_hours) / 2 if half else 0,
                    "amended_from": prior,
                }
            ).insert(ignore_permissions=True)
            doc.flags.ignore_permissions = True
            doc.submit()

    def cancel_attendance(self):
        if not self.custom_daymark_campus:
            return super().cancel_attendance()
        # Cancel precisely the attendance produced by this application using native lifecycle.
        for name in frappe.get_all(
            "Attendance", filters={"leave_application": self.name, "docstatus": 1}, pluck="name"
        ):
            doc = frappe.get_doc("Attendance", name)
            doc.flags.ignore_permissions = True
            doc.cancel()


class DaymarkStaffAttendanceMixin:
    def check_leave_record(self):
        if self.custom_daymark_campus:
            leaves = frappe.get_all(
                "Leave Application",
                filters={
                    "employee": self.employee,
                    "custom_daymark_campus": self.custom_daymark_campus,
                    "status": "Approved",
                    "docstatus": 1,
                    "from_date": ["<=", self.attendance_date],
                    "to_date": [">=", self.attendance_date],
                },
                fields=["custom_daymark_hours"],
            )
            if leaves and all(row.custom_daymark_hours for row in leaves):
                require(
                    self.status == "Present",
                    "Verify attendance for the hours remaining after hourly leave.",
                )
                self.leave_type, self.leave_application = None, None
                return
        return super().check_leave_record()
