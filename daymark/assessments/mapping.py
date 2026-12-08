"""Explicit, approved conversion of formative scores into reviewable official marks."""

from decimal import Decimal

import frappe

from daymark.assessments.policies import exam_access
from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.students.services import class_roster


def approve(data):
    from daymark.assessments.marking import lock

    access, exam = exam_access(data.campus, data.exam)
    require_roles(access, "Owner", "Principal")

    def action():
        lock(exam, data.expected_revision)
        require(
            exam.state == "Marking" and not exam.release_version,
            "Approve score mappings before the first release, while marks are being prepared.",
            "CONFLICT",
            409,
        )
        require(
            data.criterion_index < len(frappe.parse_json(exam.criteria)),
            "Choose a valid criterion.",
        )
        source_type = "Daymark Homework" if data.source_type == "Homework" else "Daymark Quiz"
        source = frappe.db.get_value(
            source_type,
            {"name": data.source_name, "campus": access.campus, "state": "Published"},
            ["course_link", "name"],
            as_dict=True,
        )
        require(
            source
            and frappe.db.exists(
                "Daymark Course Link",
                {
                    "name": source.course_link,
                    "campus": access.campus,
                    "school_class": exam.school_class,
                },
            ),
            "Choose published learning work for this exam’s class.",
        )
        require(
            not frappe.db.exists(
                "Daymark Mark Mapping",
                {
                    "exam": exam.name,
                    "criterion_index": data.criterion_index,
                },
            ),
            "This criterion already has an approved mapping.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Mark Mapping",
            {
                "campus": access.campus,
                "exam": exam.name,
                "criterion_index": data.criterion_index,
                "source_type": data.source_type,
                "source_name": source.name,
                "course_link": source.course_link,
                "approved_by": access.user,
            },
        )
        exam.revision += 1
        save_owned(exam)
        audit(
            access,
            "exam.mapping_approved",
            doc.doctype,
            doc.name,
            {
                "exam": exam.name,
                "criterion_index": data.criterion_index,
                "rule": "Latest completed score / source maximum * criterion maximum; round half up to 2 places",
            },
        )
        return {"mapping": doc.name, "revision": exam.revision}

    return execute(
        access, "exam.mapping", data.idempotency_key, data.model_dump(mode="json"), action
    )


def source_score(mapping, student, *, lock=False):
    # Static SQL branches and bound parameters; never accept a client-provided DocType.
    if mapping.source_type == "Homework":
        query = """SELECT name, revision, version, score, max_score AS maximum_score,
                    native_submission FROM `tabDaymark Submission`
                    WHERE homework=%s AND student=%s AND state='Graded' LIMIT 1"""
    else:
        query = """SELECT name, revision, attempt_number AS version, score, maximum_score,
                    native_submission FROM `tabDaymark Quiz Attempt`
                    WHERE quiz_link=%s AND student=%s AND state='Submitted'
                    ORDER BY attempt_number DESC LIMIT 1"""
    rows = frappe.db.sql(
        query + (" FOR UPDATE" if lock else ""), (mapping.source_name, student), as_dict=True
    )
    if not rows:
        return None
    row = rows[0]
    if not row.maximum_score or not row.native_submission:
        return None
    result = {
        "source": row.name,
        "source_type": mapping.source_type,
        "revision": row.revision,
        "version": row.version,
        "score": str(money(row.score)),
        "maximum": str(money(row.maximum_score)),
        "native_submission": row.native_submission,
    }
    result["fingerprint"] = stable_id(frappe.as_json(result))
    return result


def transfer(data):
    from daymark.assessments.marking import lock

    access, exam = exam_access(data.campus, data.exam)

    def action():
        lock(exam, data.expected_revision)
        require(
            exam.state == "Marking",
            "Return the exam to marking before importing scores.",
            "CONFLICT",
            409,
        )
        require(
            frappe.db.exists("Daymark Mark Mapping", {"name": data.mapping, "exam": exam.name}),
            "Mapping unavailable.",
            "NOT_FOUND",
            404,
        )
        mapping = frappe.get_doc("Daymark Mark Mapping", data.mapping)
        roster = {r["student"] for r in class_roster(access, exam.school_class, exam.exam_date)}
        require(
            len(set(data.students)) == len(data.students) and set(data.students) <= roster,
            "Select distinct students from this exam’s roster.",
        )
        criteria = frappe.parse_json(exam.criteria)
        index = mapping.criterion_index
        results = []
        for student in sorted(data.students):
            source = source_score(mapping, student, lock=True)
            if not source:
                results.append({"student": student, "status": "Missing completed score"})
                continue
            score = money(
                Decimal(source["score"]) / Decimal(source["maximum"]) * criteria[index]["maximum"]
            )
            filters = {
                "mapping": mapping.name,
                "student": student,
                "source_fingerprint": source["fingerprint"],
            }
            import_name = frappe.db.get_value("Daymark Mark Import", filters, "name")
            if not import_name:
                import_name = insert_owned(
                    "Daymark Mark Import",
                    {
                        **filters,
                        "campus": access.campus,
                        "snapshot": frappe.as_json(
                            {
                                **source,
                                "converted_score": str(score),
                                "criterion_maximum": criteria[index]["maximum"],
                            }
                        ),
                        "prepared_by": access.user,
                    },
                ).name
            name = frappe.db.get_value(
                "Daymark Exam Mark", {"exam": exam.name, "student": student}, "name"
            )
            row = frappe.get_doc("Daymark Exam Mark", name) if name else None
            marks = frappe.parse_json(row.marks) if row else [None] * len(criteria)
            provenance = frappe.parse_json(row.provenance or "{}") if row else {}
            if provenance.get(str(index), {}).get("import") == import_name:
                results.append(
                    {"student": student, "status": "Already imported", "score": str(score)}
                )
                continue
            # An explicit re-import is visible and audited, including a previous manual override.
            marks[index] = str(score)
            provenance[str(index)] = {
                "import": import_name,
                "mapping": mapping.name,
                "fingerprint": source["fingerprint"],
            }
            values = {
                "campus": access.campus,
                "exam": exam.name,
                "student": student,
                "marks": frappe.as_json(marks),
                "provenance": frappe.as_json(provenance),
                "marked_by": access.user,
            }
            if row:
                row.update(values)
                save_owned(row)
            else:
                insert_owned("Daymark Exam Mark", values)
            results.append(
                {"student": student, "status": "Imported for review", "score": str(score)}
            )
        exam.marked_by = access.user
        exam.revision += 1
        save_owned(exam)
        audit(
            access,
            "exam.scores_imported",
            exam.doctype,
            exam.name,
            {"mapping": mapping.name, "rows": results},
        )
        return {"revision": exam.revision, "rows": results}

    return execute(
        access, "exam.import", data.idempotency_key, data.model_dump(mode="json"), action
    )


def validate_provenance(row):
    for value in frappe.parse_json(row.provenance or "{}").values():
        if not value.get("import"):
            continue  # An explicit, reasoned manual override is independently reviewed.
        mapping = frappe.get_doc("Daymark Mark Mapping", value["mapping"])
        current = source_score(mapping, row.student, lock=True)
        require(
            current and current["fingerprint"] == value["fingerprint"],
            "A mapped learning score changed. Return to marking and re-import or record a reasoned override.",
            "CONFLICT",
            409,
        )


def options(exam):
    courses = frappe.get_all(
        "Daymark Course Link",
        filters={"campus": exam.campus, "school_class": exam.school_class},
        pluck="name",
    )
    sources = []
    if courses:
        for kind, doctype in (("Homework", "Daymark Homework"), ("Quiz", "Daymark Quiz")):
            sources.extend(
                {**r, "source_type": kind}
                for r in frappe.get_all(
                    doctype,
                    filters={"course_link": ["in", courses], "state": "Published"},
                    fields=["name", "title"],
                )
            )
    return {
        "mappings": frappe.get_all(
            "Daymark Mark Mapping",
            filters={"exam": exam.name},
            fields=["name", "criterion_index", "source_type", "source_name", "approved_by"],
        ),
        "sources": sources,
    }
