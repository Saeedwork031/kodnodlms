"""Real HTTP smoke checks against explicitly selected local synthetic Daymark sites.

Run with the bench Python. Credentials stay in a private file outside this repository.
This creates one draft homework resource with a tiny synthetic image, never sends messages.
"""

import argparse
import base64
import io
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import requests
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--base-url", default="http://127.0.0.1:8017")
parser.add_argument("--site", default="daymark.localhost")
parser.add_argument("--other-site", default="daymark-other.localhost")
parser.add_argument("--credentials", required=True)
parser.add_argument("--fixture", required=True)
args, rest = parser.parse_known_args()
if urlparse(args.base_url).hostname not in {"127.0.0.1", "localhost"}:
    raise SystemExit("Only a loopback synthetic environment is allowed.")
if not all(
    s.startswith("daymark") and s.endswith(".localhost") for s in [args.site, args.other_site]
):
    raise SystemExit("Only explicitly named local Daymark sites are allowed.")
credentials = json.loads(Path(args.credentials).read_text())
fixture = json.loads(Path(args.fixture).read_text())


def login(user):
    session = requests.Session()
    session.headers.update({"X-Frappe-Site-Name": args.site, "Accept": "application/json"})
    response = session.post(
        args.base_url + "/api/method/login",
        json={"usr": user, "pwd": credentials[user]},
        timeout=20,
    )
    if response.status_code != 200:
        raise AssertionError(f"Synthetic login failed with HTTP {response.status_code}.")
    bootstrap = session.get(
        args.base_url + "/api/method/daymark.api.v1.session.bootstrap", timeout=20
    ).json()["message"]["data"]
    if (
        not bootstrap["authenticated"]
        or not bootstrap["campuses"]
        or not all(c["is_demo"] for c in bootstrap["campuses"])
    ):
        raise AssertionError("HTTP fixtures require a synthetic demo campus.")
    session.headers["X-Frappe-CSRF-Token"] = bootstrap["csrf_token"]
    return session


def request(session, method, params=None, payload=None):
    return session.request(
        "POST" if payload is not None else "GET",
        args.base_url + "/api/method/daymark.api.v1." + method,
        params=params,
        json={"payload": payload} if payload is not None else None,
        timeout=25,
    )


class HttpSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner = login("owner@daymark.test")
        cls.teacher = login("teacher@daymark.test")
        cls.learner = login("learner@daymark.test")
        cls.guardian = login("guardian@daymark.test")
        cls.campus = fixture["campus"]

    @classmethod
    def tearDownClass(cls):
        for session in [cls.owner, cls.teacher, cls.learner, cls.guardian]:
            session.post(args.base_url + "/api/method/logout", timeout=20)
            session.close()

    def test_private_people_modules_deny_learning_and_guardian_roles(self):
        for session in [self.teacher, self.learner, self.guardian]:
            for method, values in [
                ("employees.workspace", {}),
                ("staff_attendance.month", {"period": "2026-11"}),
                ("payroll.workspace", {}),
            ]:
                with self.subTest(method=method):
                    response = request(session, method, {"campus": self.campus, **values})
                    self.assertEqual(response.status_code, 403)
                    self.assertNotIn("basic_salary", response.text)
                    self.assertNotIn("date_of_birth", response.text)
        own_leave = request(self.teacher, "leave.workspace", {"campus": self.campus})
        self.assertEqual(own_leave.status_code, 200)
        self.assertNotIn("basic_salary", own_leave.text)
        self.assertNotIn("date_of_birth", own_leave.text)

    def test_native_hr_and_commerce_routes_are_closed(self):
        for doctype in [
            "Employee",
            "Leave Application",
            "Salary Slip",
            "Salary Structure",
            "Salary Structure Assignment",
            "Additional Salary",
            "Supplier",
            "Purchase Invoice",
        ]:
            with self.subTest(doctype=doctype):
                response = self.owner.get(args.base_url + "/api/resource/" + doctype, timeout=20)
                self.assertEqual(response.status_code, 403)

    def test_report_download_is_private_scoped_csv_and_reconciles(self):
        workspace = request(self.owner, "reporting.workspace", {"campus": self.campus})
        self.assertEqual(workspace.status_code, 200)
        jobs = workspace.json()["message"]["data"]["jobs"]
        completed = {
            row["query"]["report"]: row for row in reversed(jobs) if row["state"] == "Completed"
        }
        self.assertTrue(
            {
                "Collections",
                "Stock",
                "Trial Balance",
                "Payroll",
                "Transport",
                "Fees",
                "Attendance",
                "Lectures",
            }
            <= completed.keys()
        )
        job = completed["Collections"]["name"]
        detail = request(self.owner, "reporting.detail", {"campus": self.campus, "job": job})
        self.assertEqual(detail.status_code, 200)
        self.assertIn("7600.00", detail.text)
        # Downloads use a CSRF-protected POST and never return an unguarded storage URL.
        response = self.owner.post(
            args.base_url + "/api/method/daymark.api.v1.reporting.download",
            json={"campus": self.campus, "job": job},
            timeout=25,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response.headers.get("Content-Disposition", ""))
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))
        self.assertIn("base_received_amount", response.text)
        self.assertIn("3000.00", response.text)
        self.assertIn("4600.00", response.text)
        self.assertNotIn("24300.00", response.text)
        for session in [self.teacher, self.learner, self.guardian]:
            denied = session.post(
                args.base_url + "/api/method/daymark.api.v1.reporting.download",
                json={"campus": self.campus, "job": job},
                timeout=25,
            )
            self.assertEqual(denied.status_code, 404)
            self.assertNotIn("base_received_amount", denied.text)

    def test_import_and_service_health_are_role_scoped(self):
        for method in ["imports.workspace", "operations.workspace"]:
            self.assertEqual(request(self.owner, method, {"campus": self.campus}).status_code, 200)
            for session in [self.teacher, self.learner, self.guardian]:
                self.assertEqual(request(session, method, {"campus": self.campus}).status_code, 403)

    def test_employee_payslip_does_not_grant_payroll_review(self):
        response = request(self.teacher, "payroll.payslips", {"campus": self.campus})
        self.assertEqual(response.status_code, 200)
        rows = response.json()["message"]["data"]["rows"]
        self.assertTrue(rows, "Run the synthetic November payroll browser fixture first.")
        self.assertEqual({r["employee_name"] for r in rows}, {"Sana Ahmed"})
        self.assertEqual(rows[0]["net"], "27000.00")
        for session in [self.teacher, self.guardian, self.learner]:
            denied = request(
                session, "payroll.detail", {"campus": self.campus, "run": rows[0]["run"]}
            )
            self.assertEqual(denied.status_code, 403)
            self.assertNotIn("confirmation", denied.text.lower())
        hr = login("hr@daymark.test")
        try:
            denied = request(
                hr,
                "payroll.review",
                payload={
                    "campus": self.campus,
                    "run": rows[0]["run"],
                    "idempotency_key": str(uuid4()),
                    "expected_revision": 3,
                    "action": "Approve",
                    "reason": "Unauthorized HTTP approval test",
                },
            )
            self.assertEqual(denied.status_code, 403)
        finally:
            hr.post(args.base_url + "/api/method/logout", timeout=20)
            hr.close()

    def test_legacy_cmd_cannot_bypass_route_restrictions(self):
        for path in [
            "/",
            "/daymark",
            "/api/method/daymark.api.v1.session.bootstrap",
        ]:
            with self.subTest(path=path):
                response = self.learner.get(
                    args.base_url + path,
                    params={"cmd": "frappe.client.get_list", "doctype": "Student"},
                    timeout=20,
                )
                self.assertEqual(response.status_code, 403)

    def test_upstream_api_and_desk_are_denied(self):
        for path in [
            "/api/resource/Student",
            "/api/v2/document/Student",
            "/api/method/frappe.client.get_list?doctype=Student",
            "/app/student",
            "/printview?doctype=Student&name=EDU-STU-2026-00001",
        ]:
            with self.subTest(path=path):
                response = self.learner.get(args.base_url + path, timeout=20, allow_redirects=False)
                self.assertEqual(response.status_code, 403)

    def test_missing_and_invalid_csrf_cannot_mutate(self):
        for token in ["", "invalid-token"]:
            response = self.teacher.post(
                args.base_url + "/api/method/daymark.api.v1.assignments.create",
                headers={"X-Frappe-CSRF-Token": token},
                json={"payload": {}},
                timeout=20,
            )
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json().get("exc_type"), "CSRFTokenError")
        response = request(self.teacher, "assignments.create", payload={})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["message"]["error"]["code"], "VALIDATION")

    def test_student_bank_and_foreign_child_are_denied(self):
        response = request(
            self.learner,
            "quizzes.bank",
            {"campus": self.campus, "course_link": fixture["course_link"]},
        )
        self.assertEqual(response.status_code, 403)
        for session in [self.learner, self.guardian]:
            response = request(
                session,
                "portals.dashboard",
                {"campus": self.campus, "student": "EDU-STU-2026-00002"},
            )
            self.assertEqual(response.status_code, 404)
            self.assertNotIn("Hamza", response.text)

    def test_cookie_from_one_site_cannot_authenticate_another(self):
        isolated = requests.Session()
        isolated.cookies.update(self.owner.cookies)
        response = isolated.get(
            args.base_url + "/api/method/daymark.api.v1.session.bootstrap",
            headers={"X-Frappe-Site-Name": args.other_site},
            timeout=20,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["message"]["data"]["authenticated"])
        # The original site's session remains valid.
        self.assertTrue(
            request(self.owner, "session.bootstrap").json()["message"]["data"]["authenticated"]
        )

    def test_logout_invalidates_replayed_session_cookie(self):
        session = login("learner@daymark.test")
        cookies = session.cookies.copy()
        self.assertEqual(
            session.post(args.base_url + "/api/method/logout", timeout=20).status_code, 200
        )
        replay = requests.Session()
        replay.headers["X-Frappe-Site-Name"] = args.site
        replay.cookies.update(cookies)
        response = request(replay, "session.bootstrap")
        self.assertFalse(response.json()["message"]["data"]["authenticated"])
        replay.close()
        session.close()
        self.__class__.learner.close()
        self.__class__.learner = login("learner@daymark.test")

    def test_private_image_download_checks_auth_and_draft_access(self):
        raw = io.BytesIO()
        Image.new("RGB", (12, 12), "teal").save(raw, "PNG")
        payload = {
            "campus": self.campus,
            "idempotency_key": str(uuid4()),
            "course_link": fixture["course_link"],
            "lesson": fixture["lesson"],
            "title": "HTTP permission verification · draft",
            "instructions": "Synthetic private worksheet for a local access check.",
            "due_at": (datetime.now() + timedelta(days=3)).isoformat(),
            "late_policy": "Reject",
            "max_versions": 1,
            "pass_percent": 50,
            "rubric": [{"label": "Understanding", "max_points": 10}],
            "image_base64": base64.b64encode(raw.getvalue()).decode(),
        }
        first = request(self.teacher, "assignments.create", payload=payload)
        self.assertEqual(first.status_code, 200)
        saved = first.json()["message"]["data"]
        self.assertEqual(
            request(self.teacher, "assignments.create", payload=payload).json()["message"]["data"],
            saved,
        )
        detail = request(
            self.teacher,
            "assignments.detail",
            {"campus": self.campus, "homework": saved["homework"]},
        ).json()["message"]["data"]
        params = {"campus": self.campus, "file": detail["attachment"]}
        response = request(self.teacher, "assignments.download", params)
        self.assertEqual(response.status_code, 200)
        self.assertIn("image/jpeg", response.headers["Content-Type"])
        self.assertEqual(Image.open(io.BytesIO(response.content)).format, "JPEG")
        self.assertEqual(request(self.learner, "assignments.download", params).status_code, 404)
        guest = requests.Session()
        guest.headers["X-Frappe-Site-Name"] = args.site
        self.assertIn(request(guest, "assignments.download", params).status_code, {401, 403})
        guest.close()


if __name__ == "__main__":
    unittest.main(argv=["http_checks.py", *rest], verbosity=2)
