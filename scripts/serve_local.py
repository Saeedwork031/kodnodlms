"""Run from a development bench's sites directory using its Python environment."""

from pathlib import Path

import frappe.app
from werkzeug.serving import run_simple

if __name__ == "__main__":
    public = Path(__file__).resolve().parents[1] / "daymark" / "public"
    assets = Path.cwd() / "assets"
    if not (Path.cwd().parent / "apps" / "frappe").exists():
        raise SystemExit("Start this server from the development bench's sites directory.")
    assets.mkdir(exist_ok=True)
    link = assets / "daymark"
    if not link.exists():
        link.symlink_to(public, target_is_directory=True)
    elif link.resolve() != public:
        raise SystemExit("The Daymark static link points to a different checkout.")
    run_simple(
        "127.0.0.1",
        8017,
        frappe.app.application_with_statics(),
        use_reloader=True,
        use_debugger=False,
        threaded=True,
    )
