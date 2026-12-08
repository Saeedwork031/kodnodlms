from datetime import date
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.employees import services as employees
from daymark.employees.policies import policy_on, working_dates
from daymark.employees.schemas import EmployeeCommand, PolicyCommand
from daymark.fees.configuration import demo_setup as finance_setup
from daymark.fees.schemas import FinanceSetup
from daymark.fleet import queries as fleet_queries
from daymark.fleet import services as fleet
from daymark.fleet.schemas import (
    CorrectionCommand,
    CorrectionReview,
    DriverCommand,
    LogCommand,
    OutageCommand,
    VehicleCommand,
    VehicleUpdate,
)
from daymark.payroll import configuration as payroll_configuration
from daymark.payroll.schemas import DemoSetup
from daymark.staff_attendance import services as staff
from daymark.staff_attendance.policies import month_bounds, period_record
from daymark.staff_attendance.schemas import MarkCommand, PeriodCommand
from daymark.tests import test_payroll
from daymark.tests.fixtures import school_fixtures, user
from daymark.transport import billing, queries, services
from daymark.transport.schemas import (
    BillCommand,
    EndCommand,
    FareCommand,
    FareReview,
    ReplaceServiceCommand,
    ReverseBill,
    RiderCommand,
    RouteCommand,
    ServiceCommand,
    SettingsCommand,
)


class TestTransport(IntegrationTestCase):
    base = test_payroll.TestPayroll.base
    contract = test_payroll.TestPayroll.contract
    prepare = test_payroll.TestPayroll.prepare
    review = test_payroll.TestPayroll.review

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.year = date.today().year - 1
        cls.school = school_fixtures(year=cls.year)
        suffix = uuid4().hex[:6].upper()
        finance_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Daymark Transport " + suffix,
                abbreviation=suffix,
            )
        )
        cls.hr = user("transport-hr-" + suffix.lower() + "@example.test")
        cls.manager = user("transport-manager-" + suffix.lower() + "@example.test")
        for identity, role in [(cls.hr, "HR"), (cls.manager, "Transport")]:
            insert_owned(
                "Daymark Campus Membership",
                {
                    "campus": cls.school["campus"],
                    "user": identity,
                    "school_role": role,
                    "active": 1,
                },
            )
        employees.configure(
            PolicyCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                title="Synthetic transport payroll policy",
                effective_from=date(cls.year, 1, 1),
                daily_hours=8,
                leave_year_start_month=1,
                annual_paid_days=12,
                proration="Working Days",
                deposit_percent=10,
                deposit_cap=30000,
            )
        )
        payroll_configuration.demo_setup(
            DemoSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                deposit_timing="Confirmation month",
                policy_reference="Synthetic confirmation month and no-tax fixture",
            )
        )
        settings = payroll_configuration.settings_for(cls.school["campus"])
        billing.configure(
            SettingsCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                income_account=settings.transport_account,
            )
        )
        cls.students = frappe.get_all(
            "Daymark Enrollment",
            filters={"campus": cls.school["campus"]},
            pluck="student",
            order_by="student",
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        self.staff = []
        for label, number, identity in [
            ("Driver", "DRIVER-001", None),
            ("Rider", "RIDER-001", self.school["teacher"]),
        ]:
            frappe.set_user(self.hr)
            self.employee = employees.create(
                EmployeeCommand(
                    **self.base(),
                    first_name=label,
                    last_name="Fixture",
                    employee_number=number,
                    date_of_birth=date(1990, 1, 1),
                    date_of_joining=date(self.year, 1, 1),
                    gender="Male",
                    user=identity,
                    manager=self.school["owner"],
                )
            )["employee"]
            self.contract("Initial", date(self.year, 1, 1), 30000)
            self.staff.append(self.employee)
        self.contract("Confirmation", date(self.year, 1, 2), 30000)
        self.driver = self.staff[0]
        frappe.set_user(self.manager)
        self.vehicle = self.new_vehicle(3)
        self.driver_assignment = fleet.assign_driver(
            DriverCommand(
                **self.base(),
                vehicle=self.vehicle,
                employee=self.driver,
                from_date=date(self.year, 1, 1),
                to_date=date(self.year, 12, 31),
                reason="Synthetic assigned school driver",
            )
        )["assignment"]
        self.route = services.create_route(
            RouteCommand(
                **self.base(),
                route_code="NORTH",
                title="North campus route",
                stops=[{"code": "GATE", "title": "North gate", "pickup_time": "07:15"}],
            )
        )["route"]
        self.service = services.assign_service(
            ServiceCommand(
                **self.base(),
                route=self.route,
                vehicle=self.vehicle,
                from_date=date(self.year, 10, 1),
                to_date=date(self.year, 11, 30),
                reason="Synthetic term service",
            )
        )["service"]
        self.fare("Student", 1000, date(self.year, 10, 1))
        self.fare("Employee", 400, date(self.year, 10, 1))

    def new_vehicle(self, capacity):
        return fleet.create_vehicle(
            VehicleCommand(
                **self.base(),
                license_plate="DM-" + uuid4().hex[:10].upper(),
                make="Synthetic",
                model="School van",
                fuel_type="Diesel",
                last_odometer=1000,
                capacity=capacity,
                registration_expires=date(self.year, 12, 31),
                permit_expires=date(self.year, 12, 31),
                insurance_start=date(self.year, 1, 1),
                insurance_expires=date(self.year, 12, 31),
            )
        )["vehicle"]

    def test_guardian_transport_schedule_and_notice_recheck_verified_relationship(self):
        from daymark.core.commands import stable_id
        from daymark.jobs.outbox import deliver
        from daymark.notifications.services import notices
        from daymark.portals.services import dashboard

        guardian = user("transport-guardian-" + uuid4().hex[:8] + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["campus"],
                "user": guardian,
                "school_role": "Guardian",
                "active": 1,
            },
        )
        link = insert_owned(
            "Daymark Guardian Link",
            {
                "campus": self.school["campus"],
                "student": self.students[0],
                "guardian_user": guardian,
                "verified": 1,
                "verified_by": self.school["owner"],
            },
        )
        data = RiderCommand(
            **self.base(),
            route=self.route,
            stop_code="GATE",
            rider_kind="Student",
            student=self.students[0],
            from_date=date(self.year, 10, 1),
            to_date=date(self.year, 11, 30),
            reason="Guardian approved synthetic school transport",
        )
        result = services.assign_rider(data)
        self.assertEqual(result, services.assign_rider(data))
        event = stable_id(self.school["campus"], "rider-assigned:" + result["assignment"])
        self.assertTrue(deliver(event))
        self.assertFalse(deliver(event))
        frappe.set_user(guardian)
        with (
            patch("daymark.portals.services.today", return_value=f"{self.year}-10-15"),
            patch("daymark.transport.student_portal.today", return_value=f"{self.year}-10-15"),
        ):
            schedule = dashboard(self.school["campus"], self.students[0])["transport"]
            self.assertEqual(
                [
                    (row["route"], row["stop"], row["pickup_time"], row["vehicles"])
                    for row in schedule
                ],
                [("North campus route", "North gate", "07:15", [self.vehicle])],
            )
            self.assertEqual(len(notices(self.school["campus"])), 1)
            self.assertNotIn("employee", schedule[0])
            with self.assertRaises(DomainError):
                dashboard(self.school["campus"], self.students[1])
            frappe.db.set_value(link.doctype, link.name, "verified", 0)
            self.assertEqual(notices(self.school["campus"]), [])
            with self.assertRaises(DomainError):
                dashboard(self.school["campus"], self.students[0])

    def fare(self, kind, amount, start, proration="Calendar Days"):
        frappe.set_user(self.manager)
        requested = services.propose_fare(
            FareCommand(
                **self.base(),
                route=self.route,
                stop_code="GATE",
                rider_kind=kind,
                amount=amount,
                effective_from=start,
                proration=proration,
                billable_months=list(range(1, 13)),
                due_day=10,
                policy_reference="Synthetic calendar-day fare and monthly billing policy",
            )
        )
        frappe.set_user(self.school["owner"])
        command = FareReview(
            **self.base(),
            fare=requested["fare"],
            expected_revision=1,
            action="Approve",
            reason="Independent synthetic fare approval",
        )
        result = services.review_fare(command)
        self.assertEqual(services.review_fare(command), result)
        return requested["fare"]

    def rider(self, kind, identity, start=None, end=None):
        frappe.set_user(self.manager)
        command = RiderCommand(
            **self.base(),
            route=self.route,
            stop_code="GATE",
            rider_kind=kind,
            student=identity if kind == "Student" else None,
            employee=identity if kind == "Employee" else None,
            from_date=start or date(self.year, 10, 1),
            to_date=end or date(self.year, 11, 30),
            reason="Synthetic verified transport rider",
        )
        result = services.assign_rider(command)
        self.assertEqual(services.assign_rider(command), result)
        return result

    def bill(self, month):
        frappe.set_user(self.school["owner"])
        preview = billing.preview(self.school["campus"], f"{self.year}-{month:02d}")
        command = BillCommand(
            **self.base(), period=preview["period"], preview_fingerprint=preview["fingerprint"]
        )
        result = billing.post(command)
        self.assertEqual(billing.post(command), result)
        return result

    def finalize(self, month):
        period = f"{self.year}-{month:02d}"
        start, end = month_bounds(period)
        days = working_dates(policy_on(self.school["campus"], start), start, end)
        frappe.set_user(self.hr)
        for day in days:
            old = period_record(self.school["campus"], period)
            staff.mark(
                MarkCommand(
                    **self.base(),
                    attendance_date=day,
                    expected_revision=old.revision if old else 0,
                    entries=[
                        {"employee": employee, "status": "Present"} for employee in self.staff
                    ],
                    reason="Synthetic verified month",
                )
            )
        frappe.set_user(self.school["owner"])
        staff.transition(
            PeriodCommand(
                **self.base(),
                period=period,
                expected_revision=period_record(self.school["campus"], period).revision,
                action="Finalize",
                reason="Independent staff month approval",
            )
        )
        return period

    def test_effective_fares_preserve_invoice_and_native_payroll_history(self):
        self.rider("Student", self.students[0])
        self.rider("Employee", self.employee)
        october = self.bill(10)
        self.assertEqual(money(october["total"]), 1000)
        old = self.review(self.prepare(self.finalize(10)), "Approve")
        old_snapshot = frappe.db.get_value("Daymark Payroll Run", old["run"], "preview")
        old_row = next(
            r for r in frappe.parse_json(old_snapshot)["rows"] if r["employee"] == self.employee
        )
        self.assertEqual(money(old_row["amounts"]["transport"]), 400)
        self.assertEqual(money(old_row["net"]), 26600)
        self.fare("Student", 1200, date(self.year, 11, 1))
        self.fare("Employee", 500, date(self.year, 11, 1))
        november = self.bill(11)
        self.assertEqual(money(november["total"]), 1200)
        updated = self.review(self.prepare(self.finalize(11)), "Approve")
        row = next(
            r
            for r in frappe.parse_json(
                frappe.db.get_value("Daymark Payroll Run", updated["run"], "preview")
            )["rows"]
            if r["employee"] == self.employee
        )
        self.assertEqual(money(row["amounts"]["transport"]), 500)
        self.assertEqual(money(row["net"]), 26500)
        self.assertEqual(
            frappe.db.get_value("Daymark Payroll Run", old["run"], "preview"), old_snapshot
        )
        self.assertEqual(
            money(
                frappe.db.get_value("Sales Invoice", october["bills"][0]["invoice"], "grand_total")
            ),
            1000,
        )
        self.assertEqual(len(billing.preview(self.school["campus"], f"{self.year}-10")["rows"]), 0)
        self.assertEqual(
            frappe.db.count(
                "Daymark Transport Bill", {"campus": self.school["campus"], "state": "Posted"}
            ),
            2,
        )
        self.assertEqual(
            frappe.db.count("Salary Slip", {"employee": self.employee, "docstatus": 1}), 2
        )

    def test_capacity_duplicate_foreign_scope_and_unavailable_vehicle(self):
        self.rider("Student", self.students[0])
        self.rider("Student", self.students[1])
        self.rider("Employee", self.employee)
        with self.assertRaises(DomainError):
            self.rider("Student", self.students[2])
        with self.assertRaises(DomainError):
            self.rider("Student", self.students[0])
        with self.assertRaises(DomainError):
            fleet.outage(
                OutageCommand(
                    **self.base(),
                    vehicle=self.vehicle,
                    from_date=date(self.year, 10, 2),
                    to_date=date(self.year, 10, 3),
                    reason="Cannot interrupt a booked vehicle",
                )
            )
        fleet.outage(
            OutageCommand(
                **self.base(),
                vehicle=self.vehicle,
                from_date=date(self.year, 12, 1),
                to_date=date(self.year, 12, 2),
                reason="Approved maintenance outage",
            )
        )
        with self.assertRaises(DomainError):
            services.assign_service(
                ServiceCommand(
                    **self.base(),
                    route=self.route,
                    vehicle=self.vehicle,
                    from_date=date(self.year, 12, 1),
                    to_date=date(self.year, 12, 2),
                    reason="Unavailable vehicle must fail",
                )
            )
        second = self.new_vehicle(5)
        with self.assertRaises(DomainError):
            fleet.assign_driver(
                DriverCommand(
                    **self.base(),
                    vehicle=second,
                    employee=self.driver,
                    from_date=date(self.year, 10, 1),
                    to_date=date(self.year, 10, 2),
                    reason="Double-assigned driver must fail",
                )
            )
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.workspace(self.school["campus"])
        with self.assertRaises(DomainError):
            fleet_queries.detail(self.school["campus"], self.vehicle)

    def test_midmonth_proration_reversal_and_history_guards(self):
        assigned = self.rider(
            "Student", self.students[0], start=date(self.year, 11, 16), end=date(self.year, 11, 30)
        )
        posted = self.bill(11)
        self.assertEqual(money(posted["total"]), 500)
        frappe.set_user(self.manager)
        with self.assertRaises(DomainError):
            services.end_assignment(
                EndCommand(
                    **self.base(),
                    kind="Rider",
                    record=assigned["assignment"],
                    expected_revision=1,
                    ends_on=date(self.year, 11, 20),
                    reason="Posted charge cannot silently change",
                )
            )
        frappe.set_user(self.school["owner"])
        reversed_bill = billing.reverse(
            ReverseBill(
                **self.base(),
                bill=posted["bills"][0]["bill"],
                reason="Approved synthetic invoice correction",
            )
        )
        self.assertEqual(reversed_bill["state"], "Reversed")
        self.assertEqual(
            frappe.db.get_value("Sales Invoice", posted["bills"][0]["invoice"], "docstatus"), 2
        )
        frappe.set_user(self.manager)
        services.end_assignment(
            EndCommand(
                **self.base(),
                kind="Rider",
                record=assigned["assignment"],
                expected_revision=1,
                ends_on=date(self.year, 11, 20),
                reason="Corrected effective transport exit",
            )
        )
        corrected = self.bill(11)
        self.assertEqual(money(corrected["total"]), Decimal("166.67"))
        self.assertEqual(
            frappe.db.get_value("Daymark Transport Bill", corrected["bills"][0]["bill"], "version"),
            2,
        )

    def test_vehicle_costs_odometer_correction_and_driver_history(self):
        frappe.set_user(self.manager)
        command = LogCommand(
            **self.base(),
            vehicle=self.vehicle,
            date=date(self.year, 10, 5),
            odometer=1100,
            fuel_qty=10,
            fuel_price=250,
            service_cost=1000,
            bill_reference="SYNTHETIC-FUEL-001",
            reason="Fuel and maintenance bill recorded",
        )
        log = fleet.record_log(command)
        self.assertEqual(fleet.record_log(command), log)
        report = fleet_queries.detail(self.school["campus"], self.vehicle)
        self.assertEqual(
            (report["distance"], report["recorded_cost"], report["cost_per_km"]),
            (100, "3500.00", "35.00"),
        )
        with self.assertRaises(DomainError):
            fleet.record_log(
                command.model_copy(update={"idempotency_key": str(uuid4()), "odometer": 900})
            )
        correction = fleet.correct_odometer(
            CorrectionCommand(
                **self.base(),
                vehicle=self.vehicle,
                old_reading=1100,
                new_reading=1050,
                reason="Meter reading reviewed against the original record",
            )
        )
        with self.assertRaises(DomainError):
            fleet.review_correction(
                CorrectionReview(
                    **self.base(),
                    correction=correction["correction"],
                    expected_revision=1,
                    action="Approve",
                    reason="Self approval must fail",
                )
            )
        frappe.set_user(self.school["owner"])
        fleet.review_correction(
            CorrectionReview(
                **self.base(),
                correction=correction["correction"],
                expected_revision=1,
                action="Approve",
                reason="Independent meter evidence review",
            )
        )
        self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1050)
        self.assertEqual(frappe.db.get_value("Vehicle Log", log["vehicle_log"], "odometer"), 1100)
        report = fleet_queries.detail(self.school["campus"], self.vehicle)
        self.assertIsNone(report["cost_per_km"])
        self.assertEqual(report["driver_history"][0]["employee"], self.driver)

    def test_foreign_rider_fare_approval_and_atomic_billing_failure(self):
        frappe.set_user(self.manager)
        foreign = frappe.db.get_value(
            "Daymark Enrollment", {"campus": self.school["other_campus"]}, "student"
        )
        with self.assertRaises(DomainError):
            self.rider("Student", foreign)
        requested = services.propose_fare(
            FareCommand(
                **self.base(),
                route=self.route,
                stop_code="GATE",
                rider_kind="Student",
                amount=1200,
                effective_from=date(self.year, 11, 1),
                proration="Calendar Days",
                billable_months=[11],
                due_day=10,
                policy_reference="Synthetic revised calendar-day fare",
            )
        )
        with self.assertRaises(DomainError):
            services.review_fare(
                FareReview(
                    **self.base(),
                    fare=requested["fare"],
                    expected_revision=1,
                    action="Approve",
                    reason="Unauthorized fare approval",
                )
            )
        self.rider("Student", self.students[0])
        with patch(
            "daymark.transport.billing.audit", side_effect=RuntimeError("Synthetic audit failure")
        ):
            with self.assertRaises(RuntimeError):
                self.bill(10)
        self.assertFalse(
            frappe.db.exists("Daymark Transport Bill", {"campus": self.school["campus"]})
        )
        self.assertFalse(
            frappe.db.exists("Sales Invoice", {"custom_daymark_campus": self.school["campus"]})
        )
        self.bill(10)
        with self.assertRaises(DomainError):
            self.fare("Student", 1500, date(self.year, 10, 15))

    def test_service_day_fare_segments_and_frozen_source_details(self):
        from daymark.transport.policies import service_dates

        first = self.fare("Student", 1000, date(self.year, 11, 1), "Service Days")
        second = self.fare("Student", 1500, date(self.year, 11, 16), "Service Days")
        self.rider("Student", self.students[0], date(self.year, 11, 10), date(self.year, 11, 30))
        days = service_dates(self.school["campus"], date(self.year, 11, 1), date(self.year, 11, 30))
        expected = money(Decimal(1000) * sum(10 <= d.day <= 15 for d in days) / len(days))
        expected += money(Decimal(1500) * sum(d.day >= 16 for d in days) / len(days))
        bill = self.bill(11)
        self.assertEqual(money(bill["total"]), expected)
        source = frappe.parse_json(
            frappe.db.get_value("Daymark Transport Bill", bill["bills"][0]["bill"], "snapshot")
        )["sources"]
        self.assertEqual([s["fare"] for s in source], [first, second])
        self.assertEqual(source[0]["pickup_time"], "07:15")
        self.assertEqual(source[0]["services"][0]["vehicle"], self.vehicle)
        self.assertEqual(source[0]["services"][0]["employee"], self.driver)

    def test_replacement_capacity_atomicity_expiry_and_retained_service_history(self):
        self.rider("Student", self.students[0])
        self.rider("Student", self.students[1])
        posted = self.bill(10)
        snapshot = frappe.db.get_value(
            "Daymark Transport Bill", posted["bills"][0]["bill"], "snapshot"
        )
        frappe.set_user(self.manager)
        replacement = self.new_vehicle(1)
        fleet.assign_driver(
            DriverCommand(
                **self.base(),
                vehicle=replacement,
                employee=self.employee,
                from_date=date(self.year, 10, 1),
                to_date=date(self.year, 11, 30),
                reason="Replacement driver assignment",
            )
        )
        command = ReplaceServiceCommand(
            **self.base(),
            service=self.service,
            expected_revision=1,
            vehicle=replacement,
            effective_from=date(self.year, 11, 1),
            reason="Approved vehicle replacement",
        )
        with patch("daymark.transport.services.today", return_value=f"{self.year}-11-01"):
            with self.assertRaises(DomainError):
                services.replace_service(command)
            self.assertEqual(
                frappe.db.get_value("Daymark Route Service", self.service, "revision"), 1
            )
            fleet.update_vehicle(
                VehicleUpdate(
                    **self.base(),
                    vehicle=replacement,
                    expected_revision=1,
                    capacity=3,
                    registration_expires=date(self.year, 12, 31),
                    permit_expires=date(self.year, 12, 31),
                    insurance_expires=date(self.year, 12, 31),
                    enabled=True,
                    reason="Corrected passenger capacity",
                )
            )
            result = services.replace_service(command)
            self.assertEqual(services.replace_service(command), result)
        self.assertEqual(
            str(frappe.db.get_value("Daymark Route Service", self.service, "to_date")),
            f"{self.year}-10-31",
        )
        self.assertEqual(
            frappe.db.get_value("Daymark Transport Bill", posted["bills"][0]["bill"], "snapshot"),
            snapshot,
        )
        next_bill = self.bill(11)
        source = frappe.parse_json(
            frappe.db.get_value("Daymark Transport Bill", next_bill["bills"][0]["bill"], "snapshot")
        )["sources"]
        self.assertEqual(source[0]["services"][0]["vehicle"], replacement)
        from daymark.fleet.policies import available

        with self.assertRaises(DomainError):
            available(
                self.school["campus"],
                replacement,
                date(self.year + 1, 1, 1),
                date(self.year + 1, 1, 2),
            )

    def test_combined_fee_batch_owns_one_transport_obligation_and_retries_once(self):
        from daymark.fees import services as fees
        from daymark.fees.schemas import BillingCommand, PlanCommand, PolicyCommand

        self.rider("Student", self.students[0])
        frappe.set_user(self.school["owner"])
        start = date(self.year, 10, 1)
        policy = fees.create_policy(
            PolicyCommand(
                **self.base(),
                school_class=self.school["school_class"],
                title="Combined tuition",
                effective_from=start,
                billing_calendar="Monthly",
                lines=[{"label": "Tuition", "amount": 2000}],
            )
        )["policy"]
        fees.assign_plan(
            PlanCommand(
                **self.base(), student=self.students[0], policy=policy, effective_from=start
            )
        )
        preview = fees.billing_preview(self.school["campus"], f"{self.year}-10")
        self.assertEqual(preview["exceptions"], [])
        self.assertEqual(money(preview["total"]), 3000)
        command = BillingCommand(
            **self.base(), period=preview["period"], preview_fingerprint=preview["fingerprint"]
        )
        result = fees.post_billing(command)
        self.assertEqual(fees.post_billing(command), result)
        self.assertEqual(len(result["invoices"]), 2)
        self.assertEqual(
            frappe.db.count(
                "Daymark Transport Bill", {"campus": self.school["campus"], "state": "Posted"}
            ),
            1,
        )
        self.assertEqual(billing.preview(self.school["campus"], f"{self.year}-10")["rows"], [])
        self.assertEqual(
            money(fees.billing_preview(self.school["campus"], f"{self.year}-10")["total"]), 0
        )
