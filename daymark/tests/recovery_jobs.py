"""Controlled test-only worker used to verify recovery after a killed process."""

import time

import frappe

from daymark.jobs.outbox import deliver


def held_delivery(event_id, marker):
    if frappe.local.site != "daymark-test.localhost" or not frappe.conf.allow_tests:
        raise RuntimeError("Recovery probes only run on the disposable test site.")
    frappe.cache.set_value(marker, "started", expires_in_sec=120)
    # The test kills the isolated worker after observing this durable handshake.
    # A watchdog makes accidental manual execution bounded.
    time.sleep(45)
    return deliver(event_id)


def held_billing(name, marker):
    """Hold after native posting, before the financial/job completion transaction commits."""
    from unittest.mock import patch

    from daymark.fees import jobs
    from daymark.fees.billing import post_billing

    if frappe.local.site != "daymark-test.localhost" or not frappe.conf.allow_tests:
        raise RuntimeError("Billing recovery probes only run on the disposable test site.")

    def held(data):
        result = post_billing(data)
        frappe.cache.set_value(marker, "posted-uncommitted", expires_in_sec=120)
        time.sleep(45)
        return result

    with patch("daymark.fees.jobs.post_billing", side_effect=held):
        return jobs.process(name)
