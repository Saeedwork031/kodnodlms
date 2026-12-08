"""Real role/campus/site HTTP boundaries. Run after scripts/seed_role_matrix.py.

Arguments: private-fixture.json public-evidence.json. No private response bodies or
credentials are printed; a failing check reports role/route/status only.
"""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import requests

BASE = "http://127.0.0.1:8017"
# Reviewed product matrix, intentionally independent from runtime MODULE_ROLES.
READS = {
    "school.classes": {"Owner", "Principal", "Coordinator", "Admissions", "Teacher"},
    "fees.workspace": {"Owner", "Principal", "Cashier", "Accountant"},
    "inventory.workspace": {
        "Owner",
        "Principal",
        "Coordinator",
        "Inventory",
        "Procurement",
        "Accountant",
    },
    "purchasing.workspace": {"Owner", "Principal", "Procurement", "Inventory", "Accountant"},
    "sales.workspace": {"Owner", "Principal", "Cashier", "Accountant", "Inventory"},
    "employees.workspace": {"Owner", "Principal", "HR"},
    "payroll.workspace": {"Owner", "Principal", "HR", "Accountant"},
    "fleet.workspace": {"Owner", "Principal", "Coordinator", "Transport", "Accountant"},
    "transport.workspace": {"Owner", "Principal", "Coordinator", "Transport", "Accountant"},
    "courses.workspace": {"Owner", "Principal", "Coordinator", "Teacher", "Student"},
    "identity.workspace": {"Owner"},
}


def main():
    fixture = json.loads(Path(sys.argv[1]).read_text())
    assert (
        fixture["site"] == "daymark-test.localhost"
        and fixture["other_site"] == "daymark-other.localhost"
    )
    sessions, checks, exports = {}, [], {}
    started = time.monotonic()

    def record(role, label, response, expected):
        if response.status_code not in expected:
            raise AssertionError(
                f"{role} {label}: HTTP {response.status_code}, expected {expected}"
            )
        checks.append({"role": role, "check": label, "status": response.status_code})

    def call(session, method, params=None, payload=None):
        return session.request(
            "POST" if payload is not None else "GET",
            BASE + "/api/method/daymark.api.v1." + method,
            params=params,
            json={"payload": payload} if payload is not None else None,
            timeout=20,
        )

    try:
        for role, account in fixture["accounts"].items():
            session = requests.Session()
            session.headers.update(
                {"X-Frappe-Site-Name": fixture["site"], "Accept": "application/json"}
            )
            record(
                role,
                "login",
                session.post(
                    BASE + "/api/method/login",
                    json={"usr": account["user"], "pwd": account["password"]},
                    timeout=20,
                ),
                {200},
            )
            boot = call(session, "session.bootstrap").json()["message"]["data"]
            assert boot["authenticated"]
            assert all(c["is_demo"] for c in boot["campuses"])
            session.headers["X-Frappe-CSRF-Token"] = boot["csrf_token"]
            sessions[role] = session
            for method, allowed in READS.items():
                response = call(session, method, {"campus": fixture["campus"]})
                record(role, method + ":own", response, {200} if role in allowed else {403})
                if role in allowed:
                    assert response.json()["message"]["ok"], (
                        f"{role} {method}: unsuccessful data envelope"
                    )
                record(
                    role,
                    method + ":foreign-campus",
                    call(session, method, {"campus": fixture["other_campus"]}),
                    {403},
                )
            for kind, purpose, allowed in [
                ("Student", "fees", READS["fees.workspace"]),
                ("Item", "inventory", READS["inventory.workspace"]),
            ]:
                params = {
                    "campus": fixture["campus"],
                    "kind": kind,
                    "purpose": purpose,
                    "page_size": 2,
                }
                response = call(session, "lookups.search", params)
                record(
                    role, "search:" + kind + ":own", response, {200} if role in allowed else {403}
                )
                if role in allowed:
                    result = response.json()["message"]["data"]
                    assert len(result["options"]) <= 2 and result["page"] == 1
                record(
                    role,
                    "search:" + kind + ":foreign",
                    call(session, "lookups.search", params | {"campus": fixture["other_campus"]}),
                    {403},
                )
            record(
                role,
                "nested-foreign-class",
                call(
                    session,
                    "school.roster",
                    {"campus": fixture["campus"], "school_class": fixture["other_class"]},
                ),
                {403, 404},
            )
            for route in [
                "/api/resource/Student",
                "/api/resource/Employee",
                "/api/resource/Sales%20Invoice",
                "/api/method/frappe.desk.search.search_link?doctype=Student&txt=a",
                "/app/employee",
                "/printview?doctype=Student&name=not-a-record",
            ]:
                record(
                    role,
                    "native:" + route.split("?")[0],
                    session.get(BASE + route, timeout=20),
                    {403},
                )
            record(
                role,
                "legacy-rpc",
                session.post(
                    BASE + "/",
                    data={"cmd": "frappe.client.get_list", "doctype": "User"},
                    timeout=20,
                ),
                {403},
            )
            invoice = {
                "campus": fixture["other_campus"],
                "idempotency_key": str(uuid4()),
                "student": fixture["student"],
                "label": "Denied matrix charge",
                "amount": "1",
                "posting_date": fixture["day"],
                "due_date": fixture["day"],
                "charge_reference": str(uuid4()),
            }
            record(
                role,
                "foreign-financial-mutation",
                call(session, "fees.invoice", payload=invoice),
                {403},
            )
            invoice.update(campus=fixture["campus"], school_role="Owner")
            record(
                role,
                "mass-assigned-privilege",
                call(session, "fees.invoice", payload=invoice),
                {422} if role != "Operator" else {403},
            )
            copied = requests.Session()
            copied.headers["X-Frappe-Site-Name"] = fixture["other_site"]
            copied.cookies.update(session.cookies)
            isolated = call(copied, "session.bootstrap")
            record(role, "other-site-bootstrap", isolated, {200})
            assert not isolated.json()["message"]["data"]["authenticated"], (
                f"{role}: copied cookie authenticated on another database"
            )
            record(
                role,
                "other-site-private-read",
                call(copied, "fees.workspace", {"campus": fixture["campus"]}),
                {401, 403},
            )
            copied.close()
        # Four permitted attendance report requesters, each with a private result.
        # Keep below the endpoint's unchanged ten-per-minute creation throttle.
        for role in ["Owner", "Principal", "Coordinator", "Teacher"]:
            session = sessions[role]
            query = {
                "report": "Attendance",
                "campuses": [fixture["campus"]],
                "starts_on": fixture["day"],
                "ends_on": fixture["day"],
            }
            response = call(
                session,
                "reporting.create",
                payload={
                    "campus": fixture["campus"],
                    "idempotency_key": str(uuid4()),
                    "query": query,
                },
            )
            record(role, "report-queued", response, {200})
            job = response.json()["message"]["data"]["job"]
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                detail = call(
                    session, "reporting.detail", {"campus": fixture["campus"], "job": job}
                ).json()["message"]["data"]
                if detail["state"] in {"Completed", "Failed"}:
                    break
                time.sleep(0.2)
            assert detail["state"] == "Completed", f"{role}: report worker did not complete"
            downloaded = session.post(
                BASE + "/api/method/daymark.api.v1.reporting.download",
                json={"campus": fixture["campus"], "job": job},
                timeout=20,
            )
            record(role, "own-report-download", downloaded, {200})
            assert "attachment" in downloaded.headers.get("Content-Disposition", "")
            assert "private" in downloaded.headers.get("Cache-Control", "")
            exports[role] = job
        for role, session in sessions.items():
            for owner, job in exports.items():
                if owner == role:
                    continue
                record(
                    role,
                    "foreign-requester-report-detail:" + owner,
                    call(session, "reporting.detail", {"campus": fixture["campus"], "job": job}),
                    {403, 404},
                )
                record(
                    role,
                    "foreign-requester-export:" + owner,
                    session.post(
                        BASE + "/api/method/daymark.api.v1.reporting.download",
                        json={"campus": fixture["campus"], "job": job},
                        timeout=20,
                    ),
                    {403, 404},
                )
                record(
                    role,
                    "foreign-requester-job-mutation:" + owner,
                    call(
                        session,
                        "reporting.cancel",
                        payload={
                            "campus": fixture["campus"],
                            "job": job,
                            "idempotency_key": str(uuid4()),
                            "reason": "Denied foreign report cancellation",
                        },
                    ),
                    {403, 404},
                )
        Path(sys.argv[2]).write_text(
            json.dumps(
                {
                    "status": "PASS",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "seconds": round(time.monotonic() - started, 3),
                    "roles": list(sessions),
                    "check_count": len(checks),
                    "checks": checks,
                    "limitations": [
                        "Fourteen product roles; operator has no support grant in this matrix. Granted/revoked support is tested separately in the browser suite.",
                        "Eleven module entry points plus nested class, financial mutation, upstream, report-job/export and independent-site checks; not every field/action permutation.",
                        "Private report downloads are exercised; other attachment classes are covered by separate HTTP/native suites.",
                        "Realtime transport is disabled in the local pilot; no socket-server channel certification.",
                        "Same-machine loopback tests use the trusted site-routing header; production proxy must strip untrusted forwarding headers.",
                    ],
                },
                indent=2,
            )
            + "\n"
        )
        print(f"PASS: {len(checks)} real HTTP checks across {len(sessions)} roles and two sites.")
    finally:
        for session in sessions.values():
            session.post(BASE + "/api/method/logout", timeout=20)
            session.close()


if __name__ == "__main__":
    main()
