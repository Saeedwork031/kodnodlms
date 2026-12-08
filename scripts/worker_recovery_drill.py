"""Kill/restart an isolated test queue worker and reconcile a committed outbox event.

Run in bench/sites with bench Python: script.py private-e2e.json evidence.json private-log-dir.
No production queue workers are stopped. Temporary custom queue configuration is restored.
"""

import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import frappe
from redis import Redis

from daymark.core.commands import enqueue, stable_id
from daymark.core.context import authorize
from daymark.operations.health import readiness, tick


def main():
    fixture = json.loads(Path(sys.argv[1]).read_text())
    assert fixture["site"] == "daymark-test.localhost"
    evidence, logs = Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    logs.mkdir(parents=True, exist_ok=True, mode=0o700)
    common = Path("common_site_config.json")
    original = common.read_text()
    config = json.loads(original)
    queue = "daymark_recovery_" + uuid4().hex[:8]
    config.setdefault("workers", {})[queue] = {"timeout": 90}
    common.write_text(json.dumps(config, indent=2))
    common.chmod(0o600)
    process = None
    started = time.monotonic()
    try:
        frappe.init(site=fixture["site"])
        frappe.connect()
        assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
        frappe.set_user(fixture["owner"])
        access = authorize(fixture["campus"])
        key, marker = str(uuid4()), "recovery:" + uuid4().hex
        enqueue(
            access,
            "test.recovery",
            key,
            {"recipients": [access.user], "title": "Synthetic recovery notice"},
        )
        event = stable_id(access.campus, key)
        frappe.db.commit()
        from frappe.utils import background_jobs

        background_jobs.get_queues_timeout.cache_clear()
        frappe.enqueue(
            "daymark.tests.recovery_jobs.held_delivery",
            event_id=event,
            marker=marker,
            queue=queue,
            job_id="recovery-held-" + key,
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
                cwd=Path.cwd(),
                stdout=(logs / log_name).open("w"),
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )

        process = worker("worker-before-kill.log")
        deadline = time.monotonic() + 25
        while (
            time.monotonic() < deadline
            and frappe.cache.get_value(marker, use_local_cache=False) != "started"
        ):
            if process.poll() is not None:
                raise RuntimeError("Isolated worker exited before the recovery handshake")
            time.sleep(0.2)
        assert frappe.cache.get_value(marker, use_local_cache=False) == "started", (
            "Worker never started the held delivery"
        )
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=10)
        process = None
        frappe.db.rollback()
        assert frappe.db.get_value("Daymark Outbox", event, "state") == "Pending"
        assert not frappe.db.exists(
            "Daymark Notification",
            {"event_key": stable_id(frappe.local.site, access.campus, event, access.user)},
        )
        # A fresh dispatcher recovers the persisted event without depending on the lost RQ job.
        for attempt in range(2):
            frappe.enqueue(
                "daymark.jobs.outbox.deliver",
                name=event,
                queue=queue,
                job_id=f"recovery-redeliver-{key}-{attempt}",
            )
            process = worker(f"worker-restart-{attempt}.log")
            assert process.wait(timeout=25) == 0
            process = None
            frappe.db.rollback()
            assert frappe.db.get_value("Daymark Outbox", event, "state") == "Delivered"
            assert (
                frappe.db.count(
                    "Daymark Notification",
                    {"event_key": stable_id(frappe.local.site, access.campus, event, access.user)},
                )
                == 1
            )
        # Real refused TCP dependency in this diagnostic process only; do not stop shared Redis.
        saved_connection = background_jobs._redis_queue_conn
        try:
            background_jobs._redis_queue_conn = Redis(
                host="127.0.0.1", port=1, socket_connect_timeout=0.3, socket_timeout=0.3
            )
            unavailable = readiness(access.campus)
            assert not unavailable["checks"]["queue"] and not unavailable["ready"]
        finally:
            background_jobs._redis_queue_conn = saved_connection
        tick()
        paused = readiness(access.campus)
        assert paused["scheduler_disabled"] and not paused["ready"]
        assert frappe.db.get_value("Daymark Outbox", event, "state") == "Delivered"
        result = {
            "status": "PASS",
            "timestamp": datetime.now(UTC).isoformat(),
            "duration_seconds": round(time.monotonic() - started, 3),
            "scope": "daymark-test.localhost / isolated daymark_recovery queue",
            "checks": [
                "committed outbox survives killed worker before delivery",
                "new worker delivers the persisted event",
                "second delivery attempt creates no duplicate notification",
                "real refused TCP queue connection marks readiness false",
                "paused scheduler marks readiness false even with a fresh heartbeat",
            ],
            "limitations": [
                "Queue dependency failure was confined to this process; shared Redis was not stopped.",
                "External messaging providers remain unconfigured; no provider delivery is claimed.",
            ],
        }
        evidence.write_text(json.dumps(result, indent=2))
        print("PASS: killed-worker recovery, deduplication and unavailable-dependency health.")
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
        common.write_text(original)
        common.chmod(0o600)
        frappe.destroy()


if __name__ == "__main__":
    main()
