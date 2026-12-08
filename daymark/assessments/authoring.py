import frappe
from frappe.utils import get_time, getdate

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.scheduling.services import check_teacher_busy, instructor, validate_teacher
from daymark.students.services import class_roster


def create_policy(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal")

    def action():
        title = data.title + " · " + stable_id(access.campus, data.idempotency_key)[:10]
        scale = frappe.get_doc(
            {
                "doctype": "Grading Scale",
                "grading_scale_name": title,
                "description": "Approved Daymark grading policy. Create a new version for changes.",
                "custom_daymark_campus": access.campus,
                "intervals": [
                    {"grade_code": r.grade, "threshold": r.threshold}
                    for r in sorted(data.bands, key=lambda r: r.threshold, reverse=True)
                ],
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Grade Policy",
            {
                "campus": access.campus,
                "title": data.title,
                "grading_scale": scale.name,
                "absent_handling": data.absent_handling,
                "effective_from": data.effective_from,
                "effective_to": data.effective_to,
                "intervals": frappe.as_json([r.model_dump() for r in data.bands]),
                "promotion_grades": frappe.as_json(data.promotion_grades),
                "approved_by": access.user,
            },
        )
        audit(access, "grade_policy.approved", doc.doctype, doc.name)
        return {"policy": doc.name}

    return execute(
        access, "exam.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )


def create(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        row = authorize_class(access, data.school_class, data.exam_date)
        year = frappe.get_doc("Academic Year", row.academic_year)
        require(
            getdate(year.year_start_date) <= data.exam_date <= getdate(year.year_end_date),
            "The exam must be inside the academic session.",
        )
        require(
            frappe.db.exists(
                "Daymark Grade Policy",
                {
                    "name": data.policy,
                    "campus": access.campus,
                    "effective_from": ["<=", data.exam_date],
                    "effective_to": [">=", data.exam_date],
                },
            ),
            "Choose an approved grading policy covering the exam date.",
        )
        for doctype, name in [("Course", data.course), ("Room", data.room)]:
            require(
                frappe.db.exists(doctype, {"name": name, "custom_daymark_campus": access.campus}),
                "Choose academic records in this campus.",
            )
        validate_teacher(access.campus, data.teacher)
        assignments = frappe.get_all(
            "Daymark Teaching Assignment",
            filters={
                "school_class": data.school_class,
                "teacher": data.teacher,
                "start_date": ["<=", data.exam_date],
            },
            fields=["end_date"],
        )
        require(
            any(not r.end_date or getdate(r.end_date) >= data.exam_date for r in assignments),
            "The examiner must be assigned to this class.",
        )
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.teacher)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        check_teacher_busy(data.teacher, data.exam_date, data.starts_at, data.ends_at)
        require(
            int(frappe.db.get_value("Room", data.room, "seating_capacity") or 0)
            >= len(class_roster(access, data.school_class, data.exam_date)),
            "The room has too few seats.",
        )
        for existing in frappe.get_all(
            "Daymark Exam",
            filters={"teacher": data.teacher, "exam_date": data.exam_date},
            fields=["starts_at", "ends_at"],
        ):
            require(
                not (
                    get_time(existing.starts_at) < data.ends_at
                    and get_time(existing.ends_at) > data.starts_at
                ),
                "This examiner has another exam at that time.",
                "CONFLICT",
                409,
            )
        target = frappe.get_doc("Daymark Class", data.school_class)
        group = frappe.get_doc(
            {
                "doctype": "Assessment Group",
                "assessment_group_name": data.title
                + " · "
                + stable_id(access.campus, data.idempotency_key)[:12],
                "parent_assessment_group": "All Assessment Groups",
                "is_group": 0,
            }
        ).insert(ignore_permissions=True)
        criteria = []
        for value in data.criteria:
            label = value.label + " · " + access.campus[:8]
            if not frappe.db.exists("Assessment Criteria", label):
                frappe.get_doc(
                    {"doctype": "Assessment Criteria", "assessment_criteria": label}
                ).insert(ignore_permissions=True)
            criteria.append({"assessment_criteria": label, "maximum_score": value.maximum})
        plan = frappe.get_doc(
            {
                "doctype": "Assessment Plan",
                "assessment_name": data.title,
                "student_group": target.student_group,
                "assessment_group": group.name,
                "grading_scale": frappe.db.get_value(
                    "Daymark Grade Policy", data.policy, "grading_scale"
                ),
                "course": data.course,
                "program": target.program,
                "academic_year": target.academic_year,
                "schedule_date": data.exam_date,
                "from_time": str(data.starts_at),
                "to_time": str(data.ends_at),
                "room": data.room,
                "examiner": instructor(access.campus, data.teacher),
                "supervisor": instructor(access.campus, data.teacher),
                "maximum_assessment_score": sum(r.maximum for r in data.criteria),
                "assessment_criteria": criteria,
                "custom_daymark_campus": access.campus,
            }
        )
        plan.flags.ignore_permissions = True
        plan.insert()
        plan.submit()
        doc = insert_owned(
            "Daymark Exam",
            {
                "campus": access.campus,
                "school_class": data.school_class,
                "assessment_plan": plan.name,
                "policy": data.policy,
                "title": data.title,
                "teacher": data.teacher,
                "exam_date": data.exam_date,
                "starts_at": str(data.starts_at),
                "ends_at": str(data.ends_at),
                "criteria": frappe.as_json([r.model_dump() for r in data.criteria]),
                "state": "Marking",
                "revision": 1,
            },
        )
        audit(access, "exam.created", doc.doctype, doc.name)
        return {"exam": doc.name, "revision": 1}

    return execute(
        access, "exam.create", data.idempotency_key, data.model_dump(mode="json"), action
    )
