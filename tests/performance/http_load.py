"""Measured HTTP load against a guarded, synthetic disposable school dataset.

Run with bench Python: http_load.py private-fixture.json public-evidence.json.
One session per actor; barrier starts concurrent calls. Never print credentials.
"""

import concurrent.futures
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import requests

BASE = "http://127.0.0.1:8017"


def main():
    fixture = json.loads(Path(sys.argv[1]).read_text())
    assert fixture["complete"] and fixture["site"] == "daymark-test.localhost"
    actors = fixture["actors"]
    sessions, jobs = [], []
    for actor in actors:
        session = requests.Session()
        session.headers.update(
            {"X-Frappe-Site-Name": fixture["site"], "Accept": "application/json"}
        )
        response = session.post(
            BASE + "/api/method/login",
            json={"usr": actor["user"], "pwd": actor["password"]},
            timeout=30,
        )
        assert response.status_code == 200, "Synthetic load login failed"
        bootstrap = session.get(
            BASE + "/api/method/daymark.api.v1.session.bootstrap", timeout=30
        ).json()["message"]["data"]
        assert bootstrap["authenticated"] and all(c["is_demo"] for c in bootstrap["campuses"])
        session.headers["X-Frappe-CSRF-Token"] = bootstrap["csrf_token"]
        school = next(c for c in fixture["classes"] if c["teacher"] == actor["user"])
        params = {
            "campus": actor["campus"],
            "school_class": school["name"],
            "school_date": fixture["day"],
        }
        response = session.get(
            BASE + "/api/method/daymark.api.v1.attendance.register", params=params, timeout=30
        )
        assert response.status_code == 200
        register = response.json()["message"]["data"]
        assert register["state"] == "Draft", "Use a fresh fixture for each write benchmark"
        rows = register["entries"]
        payload = {
            **params,
            "expected_revision": 0,
            "idempotency_key": str(uuid4()),
            "entries": [
                {
                    "student": r["student"],
                    "attendance": "Present" if i < len(rows) - 1 else "Absent-unexcused",
                }
                for i, r in enumerate(rows)
            ],
        }
        jobs.append({"session": session, "params": params, "payload": payload, "count": len(rows)})
        sessions.append(session)
    barrier = threading.Barrier(len(jobs))
    results = {}

    def request(job, operation, repeat=1):
        barrier.wait(timeout=30)
        samples = []
        for _ in range(repeat):
            started = time.perf_counter()
            try:
                if operation in {"submit", "retry"}:
                    response = job["session"].post(
                        BASE + "/api/method/daymark.api.v1.attendance.submit",
                        json={"payload": job["payload"]},
                        timeout=120,
                    )
                else:
                    response = job["session"].get(
                        BASE + "/api/method/daymark.api.v1.attendance.register",
                        params=job["params"],
                        timeout=120,
                    )
                elapsed = (time.perf_counter() - started) * 1000
                data = (
                    response.json().get("message", {}).get("data", {})
                    if response.status_code == 200
                    else {}
                )
                valid = response.status_code == 200 and len(data.get("entries", [])) == job["count"]
                if operation != "read":
                    valid = (
                        valid
                        and data.get("revision") == 1
                        and data.get("totals", {}).get("present") == job["count"] - 1
                    )
                samples.append({"ms": elapsed, "status": response.status_code, "valid": valid})
            except requests.RequestException as exc:
                samples.append(
                    {
                        "ms": (time.perf_counter() - started) * 1000,
                        "status": type(exc).__name__,
                        "valid": False,
                    }
                )
        return samples

    for operation, repeat in [("read", 3), ("submit", 1), ("retry", 1), ("reload", 1)]:
        started = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            batches = list(
                pool.map(lambda job, op=operation, count=repeat: request(job, op, count), jobs)
            )
        rows = [row for batch in batches for row in batch]
        times = sorted(r["ms"] for r in rows)

        def quantile(q, values=times):
            return round(values[max(0, math.ceil(len(values) * q) - 1)], 2)

        results[operation] = {
            "requests": len(rows),
            "concurrency": len(jobs),
            "p50_ms": quantile(0.5),
            "p95_ms": quantile(0.95),
            "p99_ms": quantile(0.99),
            "max_ms": round(max(times), 2),
            "duration_seconds": round(time.perf_counter() - started, 3),
            "errors": sum(not r["valid"] for r in rows),
            "http_statuses": dict(Counter(str(r["status"]) for r in rows)),
        }
        print(operation, json.dumps(results[operation]), flush=True)
        if operation == "submit" and results[operation]["errors"]:
            # Keep later retry/reload measurements: errors must remain visible, never silently retried out of the first result.
            pass
    scope_denials = 0
    for job in jobs:
        foreign = next(
            (c for c in fixture["classes"] if c["campus"] != job["params"]["campus"]), None
        )
        if foreign:
            denied = job["session"].get(
                BASE + "/api/method/daymark.api.v1.attendance.register",
                params={
                    "campus": foreign["campus"],
                    "school_class": foreign["name"],
                    "school_date": fixture["day"],
                },
                timeout=30,
            )
            scope_denials += denied.status_code == 403 and "entries" not in denied.text
    for session in sessions:
        session.post(BASE + "/api/method/logout", timeout=30)
        session.close()
    memory = None
    if platform.system() == "Darwin":
        memory = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
    evidence = {
        "measured_at": datetime.now(UTC).isoformat(),
        "profile": fixture["profile"],
        "dataset": {
            "campuses": len(fixture["campuses"]),
            "students": sum(c["students"] for c in fixture["classes"]),
            "classes": len(fixture["classes"]),
            "attendance_users": len(jobs),
        },
        "environment": {
            "os": platform.platform(),
            "cpu": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "memory_bytes": memory,
            "python": platform.python_version(),
            "server": "Werkzeug threaded localhost development server; MariaDB and Redis on the same host",
        },
        "results": results,
        "foreign_campus_denials": scope_denials,
        "budgets": {
            "read_p95_under_500ms": results["read"]["p95_ms"] < 500,
            "submit_p95_under_1000ms": results["submit"]["p95_ms"] < 1000,
            "all_responses_and_totals_correct": all(r["errors"] == 0 for r in results.values()),
        },
        "limitations": [
            "HTTP timings include local transport, session checks and serialization; no browser rendering time.",
            "Synthetic attendance workload; not a production capacity certification.",
            "Verify native register/ledger counts separately with verify_load.py.",
        ],
    }
    Path(sys.argv[2]).write_text(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
