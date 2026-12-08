from datetime import date
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.onboarding.schemas import CampusSetup
from daymark.onboarding.services import setup_campus


class TestCampusIdentity(IntegrationTestCase):
    def test_calendar_identity_uses_complete_campus_id(self):
        self.addCleanup(frappe.db.rollback)
        frappe.set_user("Administrator")
        suffix = uuid4().hex
        campus_ids = [suffix[:6] + uuid4().hex[6:], suffix[:6] + uuid4().hex[6:]]
        with patch("daymark.onboarding.services.stable_id", side_effect=campus_ids):
            for campus_id in campus_ids:
                result = setup_campus(
                    CampusSetup(
                        school_name="Calendar collision fixture",
                        campus_name="Campus",
                        abbreviation="SAME",
                        academic_year="DM Test " + str(date.today().year),
                        starts_on=date(date.today().year, 1, 1),
                        ends_on=date(date.today().year, 12, 31),
                        working_days=list(range(5)),
                        idempotency_key=str(uuid4()),
                    )
                )
                self.assertEqual(result["campus"], campus_id)
        calendars = [
            frappe.db.get_value("Daymark Campus", campus_id, "holiday_list")
            for campus_id in campus_ids
        ]
        self.assertEqual(len(set(calendars)), 2)
        for calendar in calendars:
            self.assertTrue(frappe.db.exists("Holiday List", calendar))
