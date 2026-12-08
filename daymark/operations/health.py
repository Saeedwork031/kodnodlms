import frappe
from frappe.utils import get_datetime, now_datetime
from frappe.utils.background_jobs import get_redis_conn
from frappe.utils.scheduler import is_scheduler_disabled

from daymark.core.context import authorize, require_roles


def tick():
    """Scheduled worker heartbeat; expires rather than falsely retaining healthy state."""
    frappe.cache.set_value("daymark:worker_heartbeat", str(now_datetime()), expires_in_sec=900)


def readiness(campus):
    access = authorize(campus)
    require_roles(access, "Owner", "Principal")
    checks = {}
    for name, probe in (
        ("database", lambda: frappe.db.sql("SELECT 1")),
        ("cache", frappe.cache.ping),
        ("queue", lambda: get_redis_conn().ping()),
    ):
        try:
            checks[name] = bool(probe())
        except Exception:
            checks[name] = False
    try:
        heartbeat = frappe.cache.get_value("daymark:worker_heartbeat", use_local_cache=False)
        age = (
            max(0, (now_datetime() - get_datetime(heartbeat)).total_seconds())
            if heartbeat
            else None
        )
        disabled = bool(is_scheduler_disabled(verbose=False))
    except Exception:
        heartbeat, age, disabled = None, None, True
    checks["scheduled_worker"] = age is not None and age < 600 and not disabled
    return {
        "ready": all(checks.values()),
        "checks": checks,
        "worker_last_seen": heartbeat,
        "worker_age_seconds": age,
        "scheduler_disabled": disabled,
        "checked_at": str(now_datetime()),
        "messaging": "In-app only; external providers are unconfigured",
    }
