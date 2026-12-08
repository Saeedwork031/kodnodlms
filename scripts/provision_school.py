"""Resumable trusted provisioning, run with bench Python from bench/sites.

Usage: provision_school.py /private/input.json /private/job-directory [--stop-after site|apps|owner]
Passwords, invitation links and native diagnostics stay in the private job directory.
Never replaces an existing unowned site or database; checkpoint writes are atomic.
"""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

import frappe
from frappe.installer import _new_site, install_app

from daymark.core.commands import fingerprint
from daymark.onboarding.operator import ServiceChange, change_service, owner_invitation
from daymark.onboarding.schemas import CampusSetup
from daymark.onboarding.services import setup_campus

APPS = ("frappe", "erpnext", "education", "payments", "hrms", "lms", "daymark")


def save(path, value):
    temp = path.with_suffix(".next")
    with temp.open("w") as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temp.chmod(0o600)
    temp.replace(path)


def run(config, directory, stop_after):
    site, key = config["site"], config["job_key"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{2,120}", site) or ".." in site or len(key) < 16:
        raise ValueError("Use a valid site name and a durable job key of at least 16 characters.")
    if not Path("apps.txt").exists():
        raise ValueError("Run from the target bench/sites directory.")
    repo = Path(__file__).resolve().parents[1]
    # Exact commits and clean upstream trees are checked before touching a site.
    subprocess.run(
        [
            sys.executable,
            str(repo / "scripts/bootstrap_bench.py"),
            str(Path.cwd().parent),
            "--verify-only",
        ],
        check=True,
    )
    setup = CampusSetup.model_validate(config["campus"] | {"idempotency_key": key})
    service = ServiceChange.model_validate(
        config["service"] | {"idempotency_key": key, "expected_revision": 0}
    )
    if service.state not in {"Trial", "Active"}:
        raise ValueError("Initial provisioning requires active or trial service.")
    job_path = directory / "job.json"
    digest = fingerprint(config)
    db_name = "dm_" + hashlib.sha256((site + key).encode()).hexdigest()[:24]
    if job_path.exists():
        job = json.loads(job_path.read_text())
        if job["fingerprint"] != digest or job["site"] != site:
            raise ValueError("This job belongs to different input. Do not reuse its directory.")
    else:
        if Path(site).exists():
            raise ValueError("This site already exists and is not owned by this job.")
        job = {
            "site": site,
            "fingerprint": digest,
            "db_name": db_name,
            "stage": "Creating",
            "admin_password": secrets.token_urlsafe(36),
            "db_password": secrets.token_urlsafe(36),
        }
        save(job_path, job)
    if not Path(site).exists():
        if job["stage"] != "Creating":
            raise ValueError(
                "An established site disappeared; restore it instead of recreating it."
            )
        db = config["database"]
        frappe.init(site=site, new_site=True)
        _new_site(
            db_name=db_name,
            site=site,
            db_root_username=db["username"],
            db_root_password=db["password"],
            admin_password=job["admin_password"],
            db_password=job["db_password"],
            db_type="mariadb",
            db_host=db["host"],
            db_port=db["port"],
            mariadb_user_host_login_scope=db.get("login_host", "localhost"),
        )
        frappe.destroy()
    site_config_path = Path(site, "site_config.json")
    site_config = json.loads(site_config_path.read_text())
    if (
        site_config.get("db_name") != db_name
        or site_config.get("db_password") != job["db_password"]
    ):
        raise ValueError("Site ownership does not match this provisioning job.")
    if job["stage"] != "Ready":
        site_config.update(
            daymark_provisioning_job=digest,
            daymark_demo=int(bool(config.get("synthetic", False))),
            mute_emails=1,
            pause_scheduler=1,
            disable_website_cache=1,
        )
        save(site_config_path, site_config)
    frappe.init(site=site)
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        if "frappe" not in frappe.get_installed_apps():
            raise ValueError(
                "Base database installation was interrupted. Operator recovery is required; this tool does not force-reset databases."
            )
        if job["stage"] == "Creating":
            job["stage"] = "Site ready"
            save(job_path, job)
        if stop_after == "site":
            return job["stage"]
        for app in APPS:
            if app not in frappe.get_installed_apps():
                install_app(app, set_as_patched=True)
                frappe.db.commit()
            job["installed_apps"] = list(frappe.get_installed_apps())
            save(job_path, job)
        if job["stage"] in {"Site ready", "Creating"}:
            job["stage"] = "Apps ready"
            save(job_path, job)
        if stop_after == "apps":
            return job["stage"]
        if job["stage"] != "Ready":
            change_service(service)
            campus = setup_campus(setup)["campus"]
            invitation = owner_invitation(
                campus, config["owner"]["email"], config["owner"]["name"], key
            )
            frappe.db.commit()
            # Crash here resumes through stable service/campus/invitation keys.
            job.update(stage="Ready", campus=campus, owner_invitation=invitation)
            save(job_path, job)
        return job["stage"]
    finally:
        frappe.destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("job_directory", type=Path)
    parser.add_argument("--stop-after", choices=["site", "apps", "owner"])
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    directory = args.job_directory.resolve()
    if directory.is_relative_to(repo) or args.input.resolve().is_relative_to(repo):
        raise SystemExit("Keep provisioning inputs and outputs outside the source repository.")
    if args.input.stat().st_mode & 0o077:
        raise SystemExit("Provisioning input must be readable only by its owner (chmod 600).")
    os.umask(0o077)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory.chmod(0o700)
    with (directory / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        config = json.loads(args.input.read_text())
        with (
            (directory / "operator.log").open("a") as log,
            contextlib.redirect_stdout(log),
            contextlib.redirect_stderr(log),
        ):
            stage = run(config, directory, args.stop_after)
    print("Provisioning checkpoint:", stage, "— private job directory:", directory)


if __name__ == "__main__":
    main()
