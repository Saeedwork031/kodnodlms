# School provisioning and service access

Use the pinned bench's Python from its `sites/` directory. This is an operator console workflow, with no web shell or database credentials exposed to school accounts. The local drill is recorded in [evidence](../testing/evidence/provisioning-lifecycle.json).

Prepare a mode-0600 JSON input outside the repository. Supply these fields:

- `site`: new validated DNS site name; the exercised target was `daymark-provision.localhost`.
- `job_key`: durable unique key, at least 16 characters. Keep it unchanged when retrying.
- `synthetic`: true only for an isolated demonstration/test school. False disables sample-student APIs.
- `database`: host, port, username, password and login_host for the trusted provisioning account. Hosted TLS, routing and secret management require separate deployment verification.
- `owner`: email and name of the initial intended owner.
- `campus`: school_name, campus_name, abbreviation, academic_year, starts_on, ends_on and working_days (Monday=0). The operator records the initial campus; the owner completes classes and teaching setup.
- `service`: state (Trial/Active), plan_name, trial_ends_on when Trial, export_policy (Owner exports/No access), reason and operator_reference. No SaaS invoice or student fee is produced.

```sh
../env/bin/python /path/to/daymark/scripts/provision_school.py /private/input.json /private/job-directory
```

The tool verifies clean pinned upstream revisions, refuses an existing unowned site, generates independent database/admin secrets, installs all seven apps, and persists a private manifest after each checkpoint. `--stop-after site` and `--stop-after apps` allow controlled handoffs. Repeating the same job after a committed owner transaction returns the same campus and invitation. A completed-job replay preserves runtime site settings.

The private manifest contains the owner link and infrastructure credentials. Deliver the link through an authorized channel; this task sends no messages. The link expires after seven days and is accepted once. The owner receives Daymark Owner capability only on acceptance. The technical Administrator membership represents infrastructure break-glass access; ordinary platform support uses a separate Daymark Operator account and an explicit owner grant.

The initial site is muted and its scheduler is paused. Configure production routing/HTTPS/database TLS, workers, scheduler, monitoring, secret storage and approved provider settings before operational activation. A Ready provisioning checkpoint means the database/app/owner setup completed; it does not certify a hosted release.

If base database creation is interrupted before Frappe has a usable installed-app record, stop and perform operator recovery. The tool never force-resets a partially created database. Resumable app and school-transaction checkpoints were tested; arbitrary failure during every upstream installation stage was not.

To change service access, prepare a ServiceChange JSON containing `idempotency_key`, `expected_revision`, `state`, `plan_name`, `trial_ends_on`, `export_policy`, `reason` and `operator_reference`:

```sh
../env/bin/python /path/to/daymark/scripts/service_access.py SITE /private/service-change.json
```

Only a trusted local Administrator context can run this command. Each change adds an immutable Service Event; conflicting revisions and changed-payload key reuse fail. School owners cannot extend trials through the API. Suspension/restoration retains school records. Export permission is explicit and checked again by report workers/downloads. No access denies exports; Owner exports allows the authorized owner's reports/class CSV.

Owners activate optional campus modules from School service after prerequisites exist. Disabled modules retain historical reads and configuration while denying new commands. Academic setup, admissions, students, timetable, attendance and imports remain foundational during active service.

Provision a distinct enabled User with only Daymark Operator through the trusted operator account. Owners can grant that identity classroom read access for 1–8 hours in one campus, with a reason. Each read is audited; finance, personnel, private files and mutations remain unavailable. Revocation and expiry take effect without relying on the scheduler.
