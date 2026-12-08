"""Synthetic provisioning replay and HTTP lifecycle drill. Run from bench/sites.

Arguments: private-input.json private-job-directory evidence.json.
Keeps the initial owner's password/token private; never contacts external services.
"""

import json
import secrets
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import frappe
import requests
from frappe.utils import today

from daymark.onboarding.access import state
from daymark.onboarding.operator import ServiceChange, change_service

BASE = "http://127.0.0.1:8017"
SITE = "daymark-provision.localhost"


def snapshot():
    return {
        doctype: frappe.db.count(doctype)
        for doctype in [
            "Daymark Campus",
            "Daymark Invitation",
            "Daymark Campus Membership",
            "Student",
            "Daymark Enrollment",
            "Daymark Register",
            "Sales Invoice",
            "Payment Entry",
            "Email Queue",
        ]
    }


def rpc(session, method, values=None, *, post=False, expected=200):
    response = session.request(
        "POST" if post else "GET",
        BASE + "/api/method/daymark.api.v1." + method,
        json=values if post else None,
        params=None if post else values,
        timeout=30,
    )
    assert response.status_code == expected, f"{method}: unexpected HTTP {response.status_code}"
    return response.json().get("message", {}).get("data")


def main():
    filename, directory, evidence = map(lambda value: Path(value).resolve(), sys.argv[1:4])
    config, job = json.loads(filename.read_text()), json.loads((directory / "job.json").read_text())
    assert config["site"] == job["site"] == SITE and config["synthetic"] and job["stage"] == "Ready"
    frappe.init(site=SITE)
    frappe.connect()
    assert frappe.conf.daymark_demo and frappe.conf.mute_emails and frappe.conf.pause_scheduler
    before = snapshot()
    assert before["Daymark Invitation"] == 1 and before["Daymark Campus"] == 1
    frappe.destroy()
    # Recreate the last durable control-plane checkpoint, as after a crash between
    # the committed school transaction and the job manifest update. No DB rollback.
    ready = dict(job)
    job["stage"] = "Apps ready"
    job.pop("owner_invitation", None)
    (directory / "job.json").write_text(json.dumps(job))
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("provision_school.py")),
            str(filename),
            str(directory),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    resumed = json.loads((directory / "job.json").read_text())
    assert (
        resumed["owner_invitation"] == ready["owner_invitation"]
        and resumed["campus"] == ready["campus"]
    )
    frappe.init(site=SITE)
    frappe.connect()
    assert snapshot() == before
    original_service = state()
    session = requests.Session()
    session.headers.update({"X-Frappe-Site-Name": SITE, "Accept": "application/json"})
    token = ready["owner_invitation"]["path"].split("#", 1)[1]
    secret = directory / "verification-account.json"
    password = secrets.token_urlsafe(32)
    secret.touch(mode=0o600, exist_ok=True)
    secret.chmod(0o600)
    secret.write_text(json.dumps({"user": config["owner"]["email"], "password": password}))
    rpc(session, "identity.accept", {"payload": {"token": token, "password": password}}, post=True)
    rpc(
        session,
        "identity.accept",
        {"payload": {"token": token, "password": password}},
        post=True,
        expected=409,
    )
    login = session.post(
        BASE + "/api/method/login",
        json={"usr": config["owner"]["email"], "pwd": password},
        timeout=30,
    )
    assert login.status_code == 200
    boot = rpc(session, "session.bootstrap")
    assert boot["campuses"][0]["roles"] == ["Owner"] and boot["service"]["enforce_modules"]
    session.headers["X-Frappe-CSRF-Token"] = boot["csrf_token"]
    campus = ready["campus"]
    command = {"payload": {"campus": campus, "idempotency_key": str(uuid4())}}
    sample = rpc(session, "onboarding.samples", command, post=True)
    assert rpc(session, "onboarding.samples", command, post=True) == sample
    params = {"campus": campus, "school_class": sample["school_class"], "school_date": today()}
    register = rpc(session, "attendance.register", params)
    save = {
        "payload": {
            **params,
            "idempotency_key": str(uuid4()),
            "expected_revision": 0,
            "entries": [
                {"student": row["student"], "attendance": "Present"} for row in register["entries"]
            ],
        }
    }
    saved = rpc(session, "attendance.submit", save, post=True)
    assert rpc(session, "attendance.submit", save, post=True) == saved
    frappe.db.commit()
    retained = snapshot()
    assert (
        retained["Student"] == retained["Daymark Enrollment"] == 8
        and retained["Daymark Register"] == 1
    )

    def change(target, policy):
        frappe.set_user("Administrator")
        change_service(
            ServiceChange(
                idempotency_key=str(uuid4()),
                expected_revision=state()["revision"],
                state=target,
                plan_name=original_service["plan_name"],
                trial_ends_on=original_service["trial_ends_on"],
                export_policy=policy,
                reason="Synthetic HTTP lifecycle verification",
                operator_reference="local-qa-http",
            )
        )
        frappe.db.commit()

    try:
        change("Suspended", "Owner exports")
        rpc(session, "school.classes", {"campus": campus}, expected=403)
        rpc(session, "attendance.submit", save, post=True, expected=403)
        export = rpc(
            session,
            "imports.export_students",
            {"campus": campus, "school_class": sample["school_class"]},
            post=True,
        )
        assert export["row_count"] == 8 and "student_name" in export["csv"]
        change("Suspended", "No access")
        rpc(
            session,
            "imports.export_students",
            {"campus": campus, "school_class": sample["school_class"]},
            post=True,
            expected=403,
        )
        status = rpc(session, "lifecycle.workspace", {"campus": campus})
        assert not status["can_export"] and not status["classes"]
        denied = session.post(
            BASE + "/api/method/daymark.onboarding.operator.change_service", json={}, timeout=30
        )
        assert denied.status_code == 403
    finally:
        change(original_service["configured_state"], original_service["export_policy"])
    assert rpc(session, "attendance.register", params)["state"] == "Submitted"
    copied = requests.Session()
    copied.headers["X-Frappe-Site-Name"] = "daymark.localhost"
    copied.cookies.update(session.cookies)
    assert not rpc(copied, "session.bootstrap")["authenticated"]
    frappe.db.commit()
    assert snapshot() == retained
    assert retained["Sales Invoice"] == retained["Payment Entry"] == retained["Email Queue"] == 0
    result = {
        "status": "PASS",
        "checked_at": datetime.now(UTC).isoformat(),
        "site": SITE,
        "resume": "Separate process at site/apps checkpoints; replayed Apps ready manifest after school transaction commit",
        "native_counts_after_first_day": retained,
        "invitation_replay": "one invitation; same private link; second acceptance HTTP 409",
        "first_day": "8 students, 1 submitted register, retries unchanged",
        "suspension": "reads/writes denied immediately; owner export policy enforced; restoration retains records",
        "isolation": "copied school cookie rejected by independent site",
        "service_updates": "local operator only, versioned and audited",
        "external_messages": 0,
        "limits": [
            "Synthetic local database; no hosted provisioning/deployment",
            "Checkpoint replay models the crash boundary; this drill did not kill a provisioning process during SQL execution",
        ],
    }
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(result, indent=2) + "\n")
    frappe.destroy()
    print("Provisioning replay and HTTP lifecycle: PASS")


if __name__ == "__main__":
    main()
