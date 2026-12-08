import ast
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
# Generate endpoint metadata from actual decorators and parameter signatures.
rows = []
for f in sorted((root / "daymark/api/v1").glob("*.py")):
    tree = ast.parse(f.read_text())
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        decorators = " ".join(ast.unparse(d) for d in node.decorator_list)
        if "whitelist" not in decorators:
            continue
        methods = "POST" if "'POST'" in decorators else "GET"
        schema = sorted(
            {
                ast.unparse(n.func.value)
                for n in ast.walk(node)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr == "model_validate"
            }
        )
        params = ", ".join(
            a.arg + (": " + ast.unparse(a.annotation) if a.annotation else "")
            for a in node.args.args
        )
        rows.append(
            f"| {f.stem} | `{node.name}` | {methods} | `{params}` | "
            + (", ".join(f"`{v}`" for v in schema) or "Scoped query")
            + " |"
        )
(root / "docs/api/catalog.md").write_text(
    """# Current API catalog\n\nMethods use `/api/method/daymark.api.v1.<module>.<method>`. Mutations require the session CSRF token; domain commands accept a strict `payload`, while explicitly listed download/export commands use their named scoped parameters. JSON success is `{message:{ok:true,data:...}}`; errors include code, message, fields and request_id. `assignments.download` returns a private JPEG; `reporting.download` is an audited POST returning private CSV with no-store caching. Public invitation methods are explicitly decorated and rate-limited.\n\n| Module | Function | Transport | Parameters | Input model |\n| --- | --- | --- | --- | --- |\n"""
    + "\n".join(rows)
    + """\n\nGenerated from implemented endpoint signatures, not a claim of complete HTTP coverage. Mutation models are colocated with their modules. Two native schema/extension contract checks passed against pinned apps; real HTTP tests check representative response/error/download shapes. Fully generated response schemas and exhaustive per-endpoint contracts remain pending.\n"""
)
# Update actual custom records and composite constraints without claiming future native modules are implemented.
install = ast.parse((root / "daymark/setup/install.py").read_text())
constraints = {}
for n in ast.walk(install):
    if isinstance(n, ast.For) and isinstance(n.iter, ast.List):
        try:
            for name, cols in ast.literal_eval(n.iter):
                if isinstance(cols, list):
                    constraints.setdefault(name, []).append(", ".join(cols))
        except (ValueError, TypeError):
            pass
rows = []
for f in sorted((root / "daymark/daymark_school/doctype").glob("*/*.json")):
    d = json.loads(f.read_text())
    unique = [x["fieldname"] for x in d["fields"] if x.get("unique")] + constraints.get(
        d["name"], []
    )
    links = [x["fieldname"] + " → " + x["options"] for x in d["fields"] if x["fieldtype"] == "Link"]
    scope = "Parent" if d.get("istable") else "Site" if d["name"] == "Daymark Campus" else "campus"
    if d["name"] in {"Daymark Catalog Item", "Daymark Study Pack"}:
        scope = "Company catalog; originating campus retained"
    rows.append(
        "| "
        + d["name"]
        + " | "
        + scope
        + " | "
        + ("; ".join(unique) or "name primary key; service invariants")
        + " | "
        + ", ".join(links)
        + " |"
    )
(root / "docs/architecture/entity-ownership.md").write_text(
    """# Entity ownership and scope\n\nIndependent schools have separate Frappe databases. Shared-site campuses use explicit current membership and effective enrollments; a cost center does not authorize access. All custom records have a stable name primary key; transaction identity includes site, actor, campus, command and idempotency key.\n\n| Native domain | Authoritative records and current adapter |\n| --- | --- |\n| Academic identity | Education Student, Guardian, Student Applicant, Program Enrollment and Student Group. Permanent identity/origin campus remains unchanged; Daymark Enrollment owns effective placement. |\n| Attendance and timetable | Education Student Attendance for daily/period; Course Schedule, Instructor, Course and Room for timetable. Exam registers are custom, linked to official exam identity. |\n| Financial | ERPNext Company, Account, Customer, service Item, Sales Invoice, Payment Entry and native ledgers. Each payer mapping and allocation retains campus and student. |\n| Learning | Learning LMS Course, Course Chapter, Course Lesson, LMS Enrollment, LMS Course Progress, LMS Assignment and LMS Assignment Submission. Daymark owns scope, policy and version history. |\n| Official results | Education Grading Scale, Assessment Plan and Assessment Result; correction uses cancel/amend/submit. Daymark owns review state and immutable released snapshots. |\n| Stock and commerce | ERPNext stock Items, Warehouse, Bin, Stock Entry, Stock Reconciliation, Purchase Order/Receipt/Invoice, Delivery Note, Sales Invoice, Payment Entry and Credit Note Journal Entry. Native SLE/GL/PLE remain authoritative. Daymark owns approvals and immutable component snapshots. |\n| People and leave | HRMS Employee, Holiday List Assignment, Attendance, Leave Type, Leave Allocation, Leave Application and Leave Ledger Entry. Daymark owns contract/policy approval, exact hourly fractions, effective access, reservations and staff-month snapshots. |\n| Payroll | HRMS Salary Structure, Salary Structure Assignment, Additional Salary and Salary Slip; ERPNext Journal Entry and GL. Daymark Payroll Run owns frozen school inputs, independent approval and native reference orchestration. No parallel payroll ledger. |\n| Fleet and transport | ERPNext Vehicle and HRMS Vehicle Log; Daymark dated driver/route/service/rider/fare records and frozen transport invoices. Native Sales Invoice and Salary Slip/GL own financial effects. |\n\n| Daymark entity | Scope | Unique constraints | Relationships |\n| --- | --- | --- | --- |\n"""
    + "\n".join(rows)
    + """\n\n- Schema definitions: `scripts/generate_schema.py`; actual registered module: Daymark School. Migration hooks create native extension fields and composite indexes; no upstream source is edited.\n- Billing batches may repeat a month for supplemental charges; unique charge keys prevent duplicate business charges. Admission source IDs are hashed with campus/session and database-unique when supplied.\n- Invitation secrets are encrypted Password fields; raw invitation tokens are excluded from version logs and command results.\n- Audit events, submission versions, feedback and released report snapshots are immutable. Transfer, leave and correction preserve original history.\n- Private images are canonicalized and stored as native private Files linked to homework/submission. Every download rechecks current relationship and scope.\n"""
)
