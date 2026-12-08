"""Real root quality commands. Native tests are guarded to the disposable site."""

import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("check", choices=["unit", "integration", "python"])
    parser.add_argument("--bench", default=os.environ.get("DAYMARK_BENCH"))
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    bench = (
        Path(args.bench).resolve() if args.bench else repo.parent.parent / "work" / "frappe-bench"
    )
    python = bench / "env" / "bin" / "python"
    if not python.exists():
        raise SystemExit("Set DAYMARK_BENCH to the pinned bench with all required apps installed.")
    if args.check == "unit":
        raise SystemExit(
            subprocess.call(
                [str(python), "-m", "unittest", "discover", "-s", "tests/unit", "-v"], cwd=repo
            )
        )
    if args.check == "python":
        for command in [
            ["check", "daymark", "scripts", "tests"],
            ["format", "--check", "daymark", "scripts", "tests"],
        ]:
            result = subprocess.call([str(bench / "env" / "bin" / "ruff"), *command], cwd=repo)
            if result:
                raise SystemExit(result)
        return
    import json

    config_path = bench / "sites" / "daymark-test.localhost" / "site_config.json"
    config = json.loads(config_path.read_text())
    if not all(config.get(key) for key in ["allow_tests", "daymark_demo", "mute_emails"]):
        raise SystemExit("Native tests require the explicitly disposable, muted synthetic site.")
    descriptor, log_path = tempfile.mkstemp(prefix="daymark-integration-", suffix=".log")
    with os.fdopen(descriptor, "w") as log:
        result = subprocess.call(
            [
                str(python),
                "-m",
                "frappe.utils.bench_helper",
                "frappe",
                "--site",
                "daymark-test.localhost",
                "run-tests",
                "--app",
                "daymark",
            ],
            cwd=bench / "sites",
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    raw = Path(log_path).read_text()
    summary = re.findall(
        r"^(?:Ran \d+ tests? in .+|OK(?:\s.*)?|FAILED \(.+\)|(?:FAIL|ERROR): .+)$", raw, re.M
    )
    print("\n".join(summary) or "No test result found.")
    print("Private diagnostic log:", log_path)
    # Frappe may exit successfully without discovering tests; that is not a passing run.
    if result or not re.search(r"^Ran [1-9]\d* tests? in ", raw, re.M) or "\nOK" not in raw:
        raise SystemExit(result or 1)


if __name__ == "__main__":
    main()
