"""Inspect query counts and real report queue latency on synthetic local fixtures.

Run from bench/sites with bench Python. Only redacted aggregate SQL statistics
leave the process; no SQL text, parameters, passwords or student rows are saved.
"""

import json
import re
import sys
import time
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils import get_datetime

from daymark.attendance.schemas import RegisterCommand
from daymark.attendance.services import get_register, submit
from daymark.reporting.datasets import build
from daymark.reporting.schemas import CreateCommand, ReportQuery
from daymark.reporting.services import create


def main():
    fixture = json.loads(Path(sys.argv[1]).read_text())
    target = Path(sys.argv[2])
    assert fixture["complete"] and fixture["site"] == "daymark-test.localhost"
    frappe.init(site=fixture["site"])
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
    actor = fixture["actors"][0]
    school = next(c for c in fixture["classes"] if c["teacher"] == actor["user"])
    day = date.fromisoformat(fixture["day"]) - timedelta(days=1)
    while day.weekday() > 4:
        day -= timedelta(days=1)
    frappe.set_user(actor["user"])
    register = get_register(actor["campus"], school["name"], day)
    assert register["state"] == "Draft", "Choose a fresh profiling date."
    payload = RegisterCommand(
        campus=actor["campus"],
        school_class=school["name"],
        school_date=day,
        idempotency_key=str(uuid4()),
        entries=[{"student": r["student"], "attendance": "Present"} for r in register["entries"]],
    )
    original_sql = frappe.db.sql

    def measure(fn):
        totals = defaultdict(lambda: {"count": 0, "milliseconds": 0.0})

        def sql(query, *args, **kwargs):
            started = time.perf_counter()
            try:
                return original_sql(query, *args, **kwargs)
            finally:
                text = str(query)
                verb = text.strip().split(None, 1)[0].upper() if text.strip() else "OTHER"
                tables = sorted(set(re.findall(r"`(tab[^`]+)`", text)))
                key = verb + " " + ", ".join(tables)
                totals[key]["count"] += 1
                totals[key]["milliseconds"] += (time.perf_counter() - started) * 1000

        frappe.db.sql = sql
        started = time.perf_counter()
        try:
            result = fn()
        finally:
            elapsed = time.perf_counter() - started
            frappe.db.sql = original_sql
        return result, {
            "duration_seconds": round(elapsed, 4),
            "query_count": sum(r["count"] for r in totals.values()),
            "query_milliseconds": round(sum(r["milliseconds"] for r in totals.values()), 2),
            "by_operation": [
                {"operation": k, "count": r["count"], "milliseconds": round(r["milliseconds"], 2)}
                for k, r in sorted(
                    totals.items(), key=lambda item: item[1]["milliseconds"], reverse=True
                )
            ],
        }

    _, attendance = measure(lambda: submit(payload))
    frappe.db.rollback()  # profiling must not create a second committed benchmark register
    owner = frappe.db.get_value(
        "Daymark Campus Membership",
        {"campus": actor["campus"], "school_role": "Owner", "active": 1},
        "user",
    )
    assert owner
    frappe.set_user(owner)
    end = date.fromisoformat(fixture["day"])
    query = ReportQuery(
        report="Attendance", campuses=fixture["campuses"], starts_on=end.replace(day=1), ends_on=end
    )
    report, reporting = measure(lambda: build(query))
    reporting["rows"] = report["row_count"]
    reporting["campuses"] = len(fixture["campuses"])
    reporting["state_counts"] = report["state_counts"]
    frappe.db.rollback()
    queued = create(
        CreateCommand(campus=actor["campus"], idempotency_key=str(uuid4()), query=query)
    )
    frappe.db.commit()
    began = time.perf_counter()
    while time.perf_counter() - began < 120:
        job = frappe.db.get_value(
            "Daymark Report Job",
            queued["job"],
            ["state", "creation", "started_at", "completed_at"],
            as_dict=True,
        )
        frappe.db.rollback()
        if job.state in {"Completed", "Failed"}:
            break
        time.sleep(0.2)
    queue = {
        "state": job.state,
        "observed_seconds": round(time.perf_counter() - began, 3),
        "queue_delay_seconds": (
            get_datetime(job.started_at) - get_datetime(job.creation)
        ).total_seconds()
        if job.started_at
        else None,
        "worker_seconds": (
            get_datetime(job.completed_at) - get_datetime(job.started_at)
        ).total_seconds()
        if job.completed_at and job.started_at
        else None,
    }
    evidence = {
        "measured_at": datetime.now(UTC).isoformat(),
        "profile": fixture["profile"],
        "attendance_rows": len(register["entries"]),
        "attendance_in_process": attendance,
        "monthly_report_in_process": reporting,
        "real_worker_report": queue,
        "limitations": [
            "In-process aggregate query profiler; SQL instrumentation adds overhead.",
            "Actual queued report uses the existing local worker; not a production SLA.",
            "No raw SQL, parameters, credentials or student records are included.",
        ],
    }
    target.write_text(json.dumps(evidence, indent=2) + "\n")
    print(
        json.dumps(
            {
                "attendance_queries": attendance["query_count"],
                "attendance_seconds": attendance["duration_seconds"],
                "report_queries": reporting["query_count"],
                "report_rows": reporting["rows"],
                "report_seconds": reporting["duration_seconds"],
                "queue": queue,
            }
        )
    )
    frappe.destroy()
    if job.state != "Completed":
        raise SystemExit("Real worker report did not complete.")


if __name__ == "__main__":
    main()
