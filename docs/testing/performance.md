# Measured attendance capacity and report behavior

Measured on macOS 26.5.1 ARM, 8 logical CPUs, 16 GiB RAM, Python 3.14.2, the pinned Frappe stack, local MariaDB/Redis and one threaded Werkzeug development-server process. Timings include loopback HTTP, sessions and serialization, but no browser rendering. This is a declared local environment, not production staging.

| Run | Students / campuses | Concurrent teachers | Read p95 | Submit p95 | Submission errors | Native reconciliation |
| --- | --- | --- | --- | --- | --- | --- |
| Initial small school | 100 / 1 | 4 | 15.47 ms | 1,243.49 ms | 1/4; retry recovered | 4 registers / 100 rows |
| Initial group | 20,000 / 20 | 100 | 361.51 ms | 3,359.42 ms | 97/100; retry still left 94 unsaved | 6 / 240; expected count failed |
| Revised small school | 100 / 1 | 4 | 15.22 ms | 538.04 ms | 0 | 4 / 100; PASS |
| Revised group | 20,000 / 20 | 100 | 381.97 ms | 26,858.09 ms | 0 | 100 / 4,000; PASS |
| Limited local group pilot | 20,000 / 20 | 4 across 4 campuses | 16.38 ms | 554.74 ms | 0 | 4 / 160; PASS |
| Lifecycle/access-check checkpoint | 20,000 / 20 | 4 across 4 campuses | 18.75 ms | 835.64 ms | 0 | 4 / 160; PASS |
| Final release pilot | 20,000 / 20 | 4 across 4 campuses | 19.6 ms | 620.95 ms | 0 | 4 / 160; PASS |

The initial bottleneck was the shared native Student Attendance naming sequence, held throughout each register transaction. The adapter now supplies an opaque name through Frappe's supported `Document.insert(set_name=...)`, while retaining native validation, insert, submit and cancel. It also reuses the exact authorized, locked roster and validated calendar for that transaction. Existing IDs and amendment links are preserved. [Architecture decision](../decisions/007-attendance-concurrency.md).

Every revised 100-user response/replay was correct: 100 foreign-campus denials, 100 completed commands, one audit/event per register, 4,000 submitted native attendance rows and zero cancelled duplicates. Full p50/p95/p99, statuses, dates and native counts are retained:

- [Initial small school](evidence/load-small.json), [initial group failure](evidence/load-group.json).
- [Revised small school](evidence/load-small-optimized.json), [revised group](evidence/load-group-optimized.json).
- [Four-user limit on the complete dataset](evidence/load-group-limited.json), [later lifecycle/access-check run](evidence/load-group-lifecycle.json).

[Final release measurement and exact native reconciliation](evidence/load-release.json) used a fresh unsubmitted working date and the final server access/calendar checks.

**Measured local pilot limit:** four simultaneous 40-student submissions meet the one-second budget with 20,000 students present. The proposed 100-user/one-second group acceptance does not. Do not advertise it. The 100-user workload was durable and correct but queued substantial application work in the single development process. Production process/connection sizing, mixed-role traffic and separate staging hardware require another measured acceptance run before raising the limit.

The aggregate profiler found 420 SQL calls for a 40-student submission: 54.01 ms in database calls and 0.361 seconds overall. Native document/application work dominates this local case. A monthly report across 500 classes produced 10,500 rows with 286 SQL calls in 0.392 seconds. The actual queued job waited 0.144 seconds and ran in 0.783 seconds. [Profile evidence](evidence/workload-profile.json) contains operation/table aggregates, without SQL text, parameters or student rows.

This workload exercises assigned teachers, repeated command keys, reloads and foreign-campus probes. It does not establish a guardian/HR/finance mixed-workload SLO. The profiler rolls back its temporary register; its queued report creates an actual private file.

```sh
# From bench/sites; private resumable checkpoints contain random passwords.
../env/bin/python /path/to/daymark/scripts/seed_performance.py small /private/small.json
../env/bin/python /path/to/daymark/scripts/seed_performance.py group /private/group.json

# With bench Python and live local web; avoid concurrent fixture writers.
../env/bin/python /path/to/daymark/tests/performance/http_load.py /private/group.json /public/result.json

# From bench/sites, reconcile the completed HTTP run and inspect query/queue costs.
../env/bin/python /path/to/daymark/scripts/verify_load.py /private/group.json /public/result.json
../env/bin/python /path/to/daymark/scripts/profile_workloads.py /private/group.json /public/profile.json
```

Use a fresh unsubmitted working date within the fixture's enrollment/calendar for each write benchmark. Keep prior failures rather than overwriting them. Run profiles serially and record competing host load. These are single runs with complete samples, not a repeated statistical capacity study.
