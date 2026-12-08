"""Kill an isolated synthetic billing worker after native posting but before commit.

Run from bench/sites with bench Python: script.py evidence.json private-log-dir.
Only a freshly-created synthetic school in daymark-test.localhost is used.
"""

import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.utils import add_to_date, now_datetime

from daymark.fees import jobs
from daymark.fees.billing import billing_preview
from daymark.fees.configuration import demo_setup
from daymark.fees.policies import assign_plan, create_policy
from daymark.fees.schemas import BillingCommand, FinanceSetup, PlanCommand, PolicyCommand
from daymark.tests.fixtures import school_fixtures


def main():
    evidence, logs = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    logs.mkdir(parents=True, exist_ok=True, mode=0o700)
    common = Path("common_site_config.json")
    original = common.read_text()
    config = json.loads(original)
    queue = "daymark_bill_recovery_" + uuid4().hex[:8]
    config.setdefault("workers", {})[queue] = {"timeout": 90}
    common.write_text(json.dumps(config, indent=2))
    common.chmod(0o600)
    process = None
    start_time = time.monotonic()
    try:
        frappe.init(site="daymark-test.localhost")
        frappe.connect()
        assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
        school = school_fixtures()
        code = uuid4().hex[:6].upper()
        base = {"campus": school["campus"], "idempotency_key": str(uuid4())}
        demo_setup(
            FinanceSetup(**base, company_name="Killed billing worker " + code, abbreviation=code)
        )
        start = school["day"].replace(day=1)
        student = frappe.db.get_value("Daymark Enrollment", {"campus": school["campus"]}, "student")
        frappe.db.set_value(
            "Daymark Enrollment",
            {"campus": school["campus"], "student": student},
            "start_date",
            start,
        )
        policy = create_policy(
            PolicyCommand(
                **base,
                school_class=school["school_class"],
                title="Recovery tuition",
                effective_from=start,
                billing_calendar="Monthly",
                lines=[{"label": "Tuition", "amount": 1000}],
            )
        )["policy"]
        assign_plan(PlanCommand(**base, student=student, policy=policy, effective_from=start))
        preview = billing_preview(school["campus"], str(start)[:7])
        with patch("frappe.enqueue"):
            job = jobs.create(
                BillingCommand(
                    **base, period=preview["period"], preview_fingerprint=preview["fingerprint"]
                )
            )["job"]
            frappe.db.commit()
        from frappe.utils import background_jobs

        background_jobs.get_queues_timeout.cache_clear()
        marker = "billing-recovery:" + uuid4().hex
        frappe.enqueue(
            "daymark.tests.recovery_jobs.held_billing",
            name=job,
            marker=marker,
            queue=queue,
            job_id="held-billing-" + job,
        )

        def worker(log_name):
            return subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "frappe.utils.bench_helper",
                    "frappe",
                    "worker",
                    "--queue",
                    queue,
                    "--burst",
                    "--quiet",
                ],
                stdout=(logs / log_name).open("w"),
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )

        process = worker("before-kill.log")
        deadline = time.monotonic() + 30
        while (
            time.monotonic() < deadline
            and frappe.cache.get_value(marker, use_local_cache=False) != "posted-uncommitted"
        ):
            if process.poll() is not None:
                raise RuntimeError("Worker exited before the native-posting handshake")
            time.sleep(0.2)
        assert frappe.cache.get_value(marker, use_local_cache=False) == "posted-uncommitted"
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=10)
        process = None
        frappe.db.rollback()
        assert frappe.db.get_value("Daymark Billing Job", job, "state") == "Running"
        assert frappe.db.count("Sales Invoice", {"custom_daymark_campus": school["campus"]}) == 0
        assert frappe.db.count("Daymark Billing Charge", {"campus": school["campus"]}) == 0
        frappe.db.rollback()
        frappe.db.sql("SELECT name FROM `tabDaymark Billing Job` WHERE name=%s FOR UPDATE", job)
        # Move only this synthetic lease past its normal ten-minute recovery cutoff.
        frappe.db.set_value(
            "Daymark Billing Job", job, "started_at", add_to_date(now_datetime(), minutes=-11)
        )
        frappe.db.commit()
        for attempt in range(2):
            frappe.enqueue(
                "daymark.fees.jobs.process",
                name=job,
                queue=queue,
                job_id=f"recovered-billing-{job}-{attempt}",
            )
            process = worker(f"restart-{attempt}.log")
            assert process.wait(timeout=30) == 0
            process = None
            frappe.db.rollback()
            assert frappe.db.get_value("Daymark Billing Job", job, "state") == "Completed"
            invoices = frappe.get_all(
                "Sales Invoice",
                filters={"custom_daymark_campus": school["campus"], "docstatus": 1},
                pluck="name",
            )
            assert len(invoices) == 1
            assert frappe.db.count("Daymark Billing Charge", {"campus": school["campus"]}) == 1
            assert frappe.db.count("GL Entry", {"voucher_no": invoices[0], "is_cancelled": 0}) == 2
        evidence.write_text(
            json.dumps(
                {
                    "status": "PASS",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "seconds": round(time.monotonic() - start_time, 3),
                    "site": "daymark-test.localhost",
                    "checks": [
                        "SIGKILL after native invoice/GL submission before transaction commit",
                        "database connection rollback leaves no invoice, charge or GL",
                        "durable Running job survives process death",
                        "fresh worker recovers expired lease and posts one obligation",
                        "replay leaves one invoice, one charge and two balanced GL rows",
                    ],
                    "limitations": [
                        "Only the isolated test queue was stopped.",
                        "Synthetic lease timestamp advanced instead of waiting ten minutes.",
                        "No external payment or messaging provider involved.",
                    ],
                },
                indent=2,
            )
            + "\n"
        )
        print("PASS: killed billing worker rolled back and restarted exactly once.")
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
        common.write_text(original)
        common.chmod(0o600)
        frappe.destroy()


if __name__ == "__main__":
    main()
