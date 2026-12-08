"""Reconcile native persistence after HTTP load. Run from bench/sites with bench Python."""

import json
import sys
from pathlib import Path

import frappe

from daymark.core.commands import stable_id


def main():
    fixture = json.loads(Path(sys.argv[1]).read_text())
    report_path = Path(sys.argv[2])
    report = json.loads(report_path.read_text())
    assert fixture["site"] == "daymark-test.localhost" and fixture["complete"]
    frappe.init(site=fixture["site"])
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo
    scope = {"campus": ["in", fixture["campuses"]]}
    native_scope = {"custom_daymark_campus": ["in", fixture["campuses"]]}
    expected_students = sum(row["students"] for row in fixture["classes"])
    classes = [
        next(c for c in fixture["classes"] if c["teacher"] == a["user"]) for a in fixture["actors"]
    ]
    selected = [c["name"] for c in classes]
    registers = frappe.get_all(
        "Daymark Register",
        filters={
            **scope,
            "school_class": ["in", selected],
            "school_date": fixture["day"],
            "register_kind": "Daily",
        },
        fields=["name", "state", "revision"],
    )
    register_names = [r.name for r in registers]
    event_names = [
        stable_id(
            c["campus"],
            f"register:{stable_id(c['campus'], c['name'], fixture['day'], 'Daily', 'daily')}:1",
        )
        for c in classes
    ]
    commands = frappe.get_all(
        "Daymark Command",
        filters={**scope, "operation": "attendance.submit", "state": "Completed"},
        fields=["response"],
    )
    actual = {
        "students": frappe.db.count("Student", native_scope),
        "enrollments": frappe.db.count("Daymark Enrollment", scope),
        "registers": len(registers),
        "native_submitted_attendance": frappe.db.count(
            "Student Attendance", {**native_scope, "date": fixture["day"], "docstatus": 1}
        ),
        "native_cancelled_attendance": frappe.db.count(
            "Student Attendance", {**native_scope, "date": fixture["day"], "docstatus": 2}
        ),
        "audit_submissions": frappe.db.count(
            "Daymark Audit Event",
            {
                **scope,
                "action": "attendance.submitted",
                "reference_name": ["in", register_names or [""]],
            },
        ),
        "completed_commands": sum(
            frappe.parse_json(r.response).get("school_date") == fixture["day"] for r in commands
        ),
        "queued_source_events": frappe.db.count(
            "Daymark Outbox", {**scope, "topic": "attendance.saved", "name": ["in", event_names]}
        ),
    }
    expected = {
        "students": expected_students,
        "enrollments": expected_students,
        "registers": len(classes),
        "native_submitted_attendance": sum(c["students"] for c in classes),
        "native_cancelled_attendance": 0,
        "audit_submissions": len(classes),
        "completed_commands": len(classes),
        "queued_source_events": len(classes),
    }
    okay = actual == expected and all(r.state == "Submitted" and r.revision == 1 for r in registers)
    report["native_reconciliation"] = {
        "status": "PASS" if okay else "FAIL",
        "actual": actual,
        "expected": expected,
    }
    report_path.write_text(json.dumps(report, indent=2))
    frappe.destroy()
    print("Native load reconciliation:", "PASS" if okay else "FAIL", json.dumps(actual))
    if not okay:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
