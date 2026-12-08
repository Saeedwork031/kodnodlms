import frappe
from frappe.utils import today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, authorize_class
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError, require
from daymark.courses.policies import course_access
from daymark.integrations.learning import courses as native


def create(data):
    access = authorize(data.campus, "learning")
    authorize_class(access, data.school_class, today())
    require(
        access.manager or "Teacher" in access.roles,
        "Only teaching staff can create courses.",
        "FORBIDDEN",
        403,
    )

    def action():
        course = native.create_course(access, data)
        link = insert_owned(
            "Daymark Course Link",
            {
                "campus": access.campus,
                "school_class": data.school_class,
                "course": course.name,
                "teacher": access.user,
                "revision": 1,
                "sequence_required": int(data.sequence_required),
            },
        )
        audit(access, "course.created", link.doctype, link.name)
        return {"course_link": link.name, "revision": 1}

    return execute(
        access, "course.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def _lock(link, revision):
    frappe.db.sql("SELECT name FROM `tabDaymark Course Link` WHERE name=%s FOR UPDATE", link.name)
    link.reload()
    require(link.revision == revision, "Course changed. Reload before editing.", "CONFLICT", 409)


def outline(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        _lock(link, data.expected_revision)
        course = frappe.get_doc("LMS Course", link.course)
        require(
            not course.published
            and not frappe.db.exists("LMS Enrollment", {"course": course.name}),
            "An enrolled course outline is preserved. Create a new course version for content changes.",
            "CONFLICT",
            409,
        )
        if data.kind == "Chapter":
            doc = frappe.get_doc(
                {
                    "doctype": "Course Chapter",
                    "course": course.name,
                    "title": data.title,
                    "custom_daymark_campus": access.campus,
                }
            ).insert(ignore_permissions=True)
            course.reload()  # Native chapter insertion updates the course lesson-count timestamp.
            course.append("chapters", {"chapter": doc.name})
            course.save(ignore_permissions=True)
        else:
            require(
                data.chapter
                and frappe.db.exists(
                    "Course Chapter", {"name": data.chapter, "course": course.name}
                ),
                "Choose a chapter in this course.",
            )
            require(data.body.strip(), "Lesson content is required.")
            # Plain text content is rendered as text; no macros, remote embeds or HTML execution.
            require(
                "{{" not in data.body and "{%" not in data.body,
                "Embedded executable templates are not supported.",
            )
            doc = frappe.get_doc(
                {
                    "doctype": "Course Lesson",
                    "chapter": data.chapter,
                    "course": course.name,
                    "title": data.title,
                    "body": data.body,
                    "include_in_preview": 0,
                    "custom_daymark_campus": access.campus,
                }
            ).insert(ignore_permissions=True)
            chapter = frappe.get_doc("Course Chapter", data.chapter)
            chapter.append("lessons", {"lesson": doc.name})
            chapter.save(ignore_permissions=True)
        link.revision += 1
        save_owned(link)
        audit(access, "course.outline_added", doc.doctype, doc.name, {"course": link.name})
        return {"name": doc.name, "revision": link.revision}

    return execute(
        access, "course.outline", data.idempotency_key, data.model_dump(mode="json"), action
    )


def publish(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        _lock(link, data.expected_revision)
        course = frappe.get_doc("LMS Course", link.course)
        require(
            not data.published or course.lessons > 0, "Add at least one lesson before publishing."
        )
        course.published = int(data.published)
        course.save(ignore_permissions=True)
        link.revision += 1
        save_owned(link)
        audit(
            access,
            "course.published" if data.published else "course.unpublished",
            course.doctype,
            course.name,
        )
        return {"published": bool(course.published), "revision": link.revision}

    return execute(
        access, "course.publish", data.idempotency_key, data.model_dump(mode="json"), action
    )


def sync(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Course Link` WHERE name=%s FOR UPDATE", link.name
        )
        require(
            frappe.db.get_value("LMS Course", link.course, "published"),
            "Publish the course before enrolling students.",
        )
        from daymark.students.services import class_roster

        roster = class_roster(access, link.school_class)
        eligible = []
        missing = []
        for row in roster:
            member = frappe.db.get_value(
                "Daymark Student User",
                {"campus": access.campus, "student": row["student"], "active": 1},
                "user",
            )
            if not member or not frappe.db.exists(
                "Daymark Campus Membership",
                {"campus": access.campus, "user": member, "school_role": "Student", "active": 1},
            ):
                missing.append(row["student"])
                continue
            enrollment = native.enroll(link, row["student"], member)
            name = frappe.db.get_value(
                "Daymark Course Enrollment",
                {"course_link": link.name, "student": row["student"]},
                "name",
            )
            values = {
                "campus": access.campus,
                "course_link": link.name,
                "student": row["student"],
                "member": member,
                "enrollment": enrollment,
                "active": 1,
            }
            if name:
                doc = frappe.get_doc("Daymark Course Enrollment", name)
                doc.update(values)
                save_owned(doc)
            else:
                insert_owned("Daymark Course Enrollment", values)
            eligible.append(row["student"])
        for old in frappe.get_all(
            "Daymark Course Enrollment",
            filters={"course_link": link.name, "active": 1},
            fields=["name", "student"],
        ):
            if old.student not in eligible:
                doc = frappe.get_doc("Daymark Course Enrollment", old.name)
                doc.active = 0
                save_owned(doc)
        audit(
            access,
            "course.enrollments_synced",
            link.doctype,
            link.name,
            {"enrolled": len(eligible), "missing_accounts": len(missing)},
        )
        return {"enrolled": len(eligible), "missing_student_accounts": missing}

    return execute(
        access, "course.sync", data.idempotency_key, data.model_dump(mode="json"), action
    )


def detail(campus, course_link):
    access, link, student = course_access(campus, course_link)
    course = frappe.get_doc("LMS Course", link.course)
    from lms.lms.permissions import get_locked_lessons

    locked = set(get_locked_lessons(course.name)) if student else set()
    completed = (
        set(
            frappe.get_all(
                "LMS Course Progress",
                filters={"course": course.name, "member": access.user, "status": "Complete"},
                pluck="lesson",
            )
        )
        if student
        else set()
    )
    chapters = []
    for reference in course.chapters:
        chapter = frappe.get_doc("Course Chapter", reference.chapter)
        lessons = []
        for row in chapter.lessons:
            lesson = frappe.get_doc("Course Lesson", row.lesson)
            lessons.append(
                {
                    "name": lesson.name,
                    "title": lesson.title,
                    "body": None if lesson.name in locked else lesson.body,
                    "locked": lesson.name in locked,
                    "complete": lesson.name in completed,
                    "quizzes": []
                    if lesson.name in locked
                    else frappe.get_all(
                        "Daymark Quiz",
                        filters={
                            "lesson": lesson.name,
                            **({"state": "Published"} if student else {}),
                        },
                        fields=["name", "title"],
                    ),
                    "homework": []
                    if lesson.name in locked
                    else frappe.get_all(
                        "Daymark Homework",
                        filters={
                            "lesson": lesson.name,
                            **({"state": "Published"} if student else {}),
                        },
                        fields=["name", "title"],
                    ),
                }
            )
        chapters.append({"name": chapter.name, "title": chapter.title, "lessons": lessons})
    return {
        "name": link.name,
        "title": course.title,
        "introduction": course.short_introduction,
        "published": bool(course.published),
        "revision": link.revision,
        "can_edit": not bool(student),
        "can_complete": bool(student),
        "chapters": chapters,
        "progress": frappe.db.get_value(
            "LMS Enrollment", {"course": course.name, "member": access.user}, "progress"
        )
        if student
        else None,
    }


def progress(data):
    access, link, student = course_access(data.campus, data.course_link)
    require(student, "Only the enrolled learner can complete a lesson.", "FORBIDDEN", 403)

    def action():
        require(
            frappe.db.exists("Course Lesson", {"name": data.lesson, "course": link.course}),
            "This lesson is unavailable.",
            "NOT_FOUND",
            404,
        )
        value = native.complete(data.lesson, link.course)
        require(
            frappe.db.exists(
                "LMS Course Progress",
                {
                    "course": link.course,
                    "lesson": data.lesson,
                    "member": access.user,
                    "status": "Complete",
                },
            ),
            "Finish the required homework and quizzes before completing this lesson.",
            "INCOMPLETE",
            409,
        )
        audit(access, "lesson.completed", "Course Lesson", data.lesson)
        return {"progress": value}

    return execute(
        access, "course.progress", data.idempotency_key, data.model_dump(mode="json"), action
    )


def workspace(campus):
    access = authorize(campus, "learning")
    rows = []
    for link in frappe.get_all(
        "Daymark Course Link",
        filters={"campus": campus},
        fields=["name", "course", "school_class"],
        limit=500,
    ):
        try:
            _, _, student = course_access(campus, link.name)
        except DomainError as error:
            if error.code in {"FORBIDDEN", "NOT_FOUND"}:
                continue
            raise
        row = frappe.db.get_value(
            "LMS Course",
            link.course,
            ["title", "short_introduction", "published", "lessons"],
            as_dict=True,
        )
        row.update(
            name=link.name,
            class_name=frappe.db.get_value("Daymark Class", link.school_class, "class_name"),
        )
        row["progress"] = (
            frappe.db.get_value(
                "LMS Enrollment", {"course": link.course, "member": access.user}, "progress"
            )
            if student
            else None
        )
        rows.append(row)
    return {"courses": rows, "can_create": access.manager or "Teacher" in access.roles}
