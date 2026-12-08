# Daymark cost control and next steps

Reviewed on 3 December 2026. This is an operating proposal based on local inspection, not an AWS deployment or a measured monthly cost estimate. The owner confirmed Vercel for the frontend and an AWS backend server with 8 GB RAM, plus an existing domain. Instance type, CPU, free memory, storage, AWS region, other workloads, Vercel plan, and launch concurrency are not yet known. An 8 GB server is a reasonable candidate for a small pilot, not an established capacity guarantee.

## Findings

- The running bench has one registered background worker consuming `short`, `default`, and `long`. There is no worker per school module or per student.
- The worker was idle during inspection. All three main queues had zero waiting, started, and retained failed jobs. Separate recovery-test queues were not changed; their historical entries are not production workload evidence.
- Three local process samples over approximately four seconds reported 0.0% CPU for the background worker. This is an idle snapshot, not a peak-load or memory-capacity measurement.
- The scheduler is enabled for the demo. Daymark schedules recovery drains for notifications, imports, reports, and billing, plus health, quiz expiry, daily followups, and employee exits. Disabling these indiscriminately would change product behavior.
- The saved bench configuration has `gunicorn_workers: 17`; the separate production example specifies four web processes with four threads each. Neither is the currently running development server, and neither has been accepted as the correct size for the owner's AWS server.
- The local backend uses the Werkzeug development server with reload enabled; the frontend uses Vite. A production build and supervised production application server should replace these development processes at deployment.
- The running frontend and backend both use `outputs/daymark` in the Codex workspace. A separate copy exists at `/Users/mab/Documents/LMS/daymark`. Editing that copy does not update the running application automatically.

## Cost model

- Self-hosted Frappe/ERPNext does not require a payment to Frappe for running and managing the open-source software yourself. Optional hosting/support services are paid separately. See [official pricing](https://frappe.io/erpnext/pricing).
- A background worker is a process using server CPU and RAM. Running it on an existing EC2 instance does not itself provision another instance or introduce a per-job Frappe bill.
- Existing hosting does not establish zero incremental cost. Storage, backups, network transfer, and a required instance upgrade can change the bill. Burstable EC2 instances in Unlimited mode may incur surplus CPU-credit charges under sustained load. See [EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/) and [Unlimited mode](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-unlimited-mode.html).
- A domain or static/shared web-hosting account alone cannot run the full Python, MariaDB, Redis, worker, and scheduler stack. Confirm that the existing server allows these processes and has spare capacity.
- Vercel has separate plan and usage costs. Its Hobby plan is for personal, non-commercial use; commercial Daymark hosting needs an appropriate plan. Do not assume free commercial hosting. See [Vercel plans](https://vercel.com/docs/plans/hobby).

## Vercel frontend and AWS backend

- Deploy compiled Vue assets to Vercel. Run Frappe/Daymark, MariaDB, Redis, the worker, and the scheduler on AWS, subject to available capacity. Vercel does not replace the Frappe runtime.
- The current frontend calls relative `/api` routes, uses same-origin session cookies and CSRF tokens, and relies on Vite's development proxy. No `vercel.json` currently configures production routing.
- Configure a same-origin API/private-file proxy to the HTTPS AWS backend, with trusted school-site routing and no shared caching of authenticated responses. Vercel supports [external rewrites](https://vercel.com/docs/routing/rewrites); the application's actual cookie, origin, header, upload, and download behavior must be verified through the deployed route.
- Adapt the frontend output/base path and SPA fallback for Vercel: the existing build currently targets Frappe's `/assets/daymark/frontend/` layout. Deploying the output with default Vercel settings alone is not a verified setup.
- Test login, logout, session expiry, CSRF rejection, campus permissions, file access, deep-link refresh, and queued-job completion through the real frontend domain before cutover.

## Proposed economical pilot

- Evaluate the existing server first. Subject to capacity and isolation checks, co-locate the application, MariaDB, and Redis there. A single-host pilot has shared outage risk; retain restorable off-host backups.
- Start the pilot assessment with one combined background worker and one scheduler. Measure queue waiting time while imports, reports, billing, and notifications run together. One long job can delay other work on a combined worker.
- Choose web-process count from available RAM and mixed-load measurements. Do not copy the saved 17-process value or accept the example's four-process/four-thread choice without testing.
- For the confirmed 8 GB server, two web processes are a candidate starting point for staging measurements if CPU and free memory permit; retain one background worker and one scheduler initially. This is a proposal, not a deployed or load-tested production configuration.
- Serve compiled frontend assets and use a supervised production application server. Seven manually opened terminal tabs are a local development arrangement, not a production requirement.
- Keep independent customer databases and permissions intact. Cost reduction must not remove tenant isolation, approval rules, audit history, transactions, or retry protection.
- Preserve durable jobs and recovery sweeps. Schedule nonurgent bulk work outside busy periods where its deadline allows; review batch sizes and retry limits with behavior tests before changing them.
- Monitor CPU, memory, disk growth, slow requests, queue age, job failures, and backup restoration. Limit operational log retention separately from school-record and audit retention policies.
- Add capacity only when measurements show it is needed. A dedicated long-job worker is a candidate if bulk work delays timely jobs; it does not need to be a separate server if sufficient capacity remains.

## Ordered checklist

- [x] Inspect the existing local worker, queue counts, scheduling hooks, and deployment examples.
- [ ] Open the existing private credentials file and complete owner login. It is at workspace `work/local-credentials.json`, outside the source repository; do not create a replacement in the project.
- [ ] Select one application checkout for ongoing development and reconcile any edits before changing runtime links. Keep the currently running checkout unchanged until that decision.
- [x] Confirm target hosting: Vercel frontend and AWS backend with 8 GB RAM.
- [ ] Record server instance type, CPU/free RAM, free disk, region, current monthly charges, Vercel plan, and other applications on the host.
- [ ] Record first-launch schools, total records, peak simultaneous users, and acceptable request/job completion times.
- [ ] Complete the [manual module checks](../testing/manual-qa.md) and [signoff tracker](../testing/manual-qa-signoff.md). A successful login is not module acceptance.
- [ ] Prepare a production-shaped staging profile on appropriate available capacity; validate settings and backups before any live cutover.
- [ ] Configure and verify the Vercel asset build, SPA routing, API/private-file proxy, and AWS HTTPS origin.
- [ ] Run mixed use cases together: attendance submissions, fee posting, imports, reports, notifications, and permission checks. Reconcile records and detect duplicates after retries.
- [ ] Measure peak CPU/RAM, request latency, queue delay, job duration, storage growth, and recoverability. Test worker restart and large-job interference with urgent work.
- [ ] Compare the measured configuration with the actual AWS bill and set an agreed spending alert.
- [ ] Approve a production deployment only after the relevant [release conditions](release-readiness.md) are met.

The existing [performance evidence](../testing/performance.md) supports a local four-teacher attendance pilot under the documented conditions. The proposed 100-concurrent-user, one-second submission target failed; p95 submission time was approximately 26.9 seconds. These are historical local measurements, not AWS capacity evidence or a result for every module. No new load test, configuration optimization, or deployment was performed for this review.
