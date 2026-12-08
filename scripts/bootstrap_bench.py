"""Install or verify an isolated development bench using exact upstream pins.

Prerequisites: Python 3.14, Node 24, pnpm, yarn, uv, Bench 5.31.1, native MariaDB
client/development libraries, Redis. Does not install global OS packages or create
database accounts. Existing application repositories are never reset or overwritten.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(args, cwd=None):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bench", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    target = args.bench.resolve()
    repo = Path(__file__).resolve().parents[1]
    pins = json.loads((repo / "infra/versions.json").read_text())
    if target.is_relative_to(repo):
        raise SystemExit("Keep the dependency bench outside the source repository.")
    cli = shutil.which("bench")
    if not args.verify_only and not cli:
        raise SystemExit("Install the pinned Bench in an isolated tool environment first.")
    if not args.verify_only and not target.exists():
        if sys.version_info[:2] != (3, 14):
            raise SystemExit("Run bootstrap with the pinned Python 3.14 interpreter.")
        run(
            [
                cli,
                "init",
                target,
                "--python",
                sys.executable,
                "--frappe-branch",
                pins["apps"]["frappe"]["tag"],
                "--skip-assets",
                "--no-backups",
            ]
        )
    for name, pin in pins["apps"].items():
        checkout = target / "apps" / name
        if not checkout.exists() and not args.verify_only:
            run([cli, "get-app", "--branch", pin["tag"], "--skip-assets", pin["url"]], cwd=target)
        if not checkout.exists():
            raise SystemExit(f"Missing pinned dependency: {name}")
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=checkout, text=True
        ).strip()
        if commit != pin["commit"]:
            raise SystemExit(
                f"Unexpected {name} commit; review this checkout instead of overwriting it."
            )
        dirty = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=checkout, text=True
        ).strip()
        if dirty:
            raise SystemExit(f"Upstream {name} has local changes; inspect before proceeding.")
        print(f"Verified {name} {pin['tag']} {commit[:12]}")
    if args.verify_only:
        return
    link = target / "apps" / "daymark"
    if not link.exists():
        link.symlink_to(repo, target_is_directory=True)
    elif link.resolve() != repo:
        raise SystemExit("Existing Daymark app points to another checkout.")
    python = target / "env" / "bin" / "python"
    run(["uv", "pip", "install", "--python", python, "-e", repo])
    apps_file = target / "sites" / "apps.txt"
    apps = apps_file.read_text().splitlines()
    if "daymark" not in apps:
        apps_file.write_text("\n".join([*apps, "daymark"]) + "\n")
    run(["pnpm", "install", "--frozen-lockfile"], cwd=repo)
    run(["pnpm", "build"], cwd=repo)
    print(
        "Pinned bench and frontend ready. Start database/cache, then provision the guarded test site."
    )


if __name__ == "__main__":
    main()
