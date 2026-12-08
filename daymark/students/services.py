import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit
from daymark.core.context import authorize_class
from daymark.core.documents import insert_owned
from daymark.core.errors import require


def class_roster(access, school_class, day=None):
    day = day or today()
    target = authorize_class(access, school_class, day)
    year = frappe.db.get_value(
        "Academic Year", target.academic_year, ["year_start_date", "year_end_date"], as_dict=True
    )
    if not getdate(year.year_start_date) <= getdate(day) <= getdate(year.year_end_date):
        return []
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": access.campus, "school_class": school_class, "start_date": ["<=", day]},
        fields=["student", "roll_number", "start_date", "end_date"],
        order_by="roll_number asc",
    )
    active = [
        row for row in enrollments if not row.end_date or getdate(row.end_date) >= getdate(day)
    ]
    ids = [row.student for row in active]
    names = dict(
        frappe.get_all(
            "Student",
            filters={"name": ["in", ids or [""]]},
            fields=["name", "student_name"],
            as_list=True,
        )
    )
    return [
        {
            "student": row.student,
            "student_name": names.get(row.student, row.student),
            "roll_number": row.roll_number,
        }
        for row in active
    ]


def enroll_student(access, school_class, values, roll, starts_on):
    require(school_class.campus == access.campus, "This class is unavailable.", "FORBIDDEN", 403)
    frappe.db.sql("SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", school_class.name)
    placements = frappe.get_all(
        "Daymark Enrollment", filters={"school_class": school_class.name}, fields=["end_date"]
    )
    require(
        sum(not row.end_date or getdate(row.end_date) >= getdate(starts_on) for row in placements)
        < school_class.capacity,
        "This class has reached its capacity.",
        "CONFLICT",
        409,
    )
    require(
        not frappe.db.exists(
            "Daymark Register",
            {
                "school_class": school_class.name,
                "school_date": [">=", starts_on],
                "state": "Submitted",
            },
        ),
        "A register already covers this joining date. Choose a later date or arrange a reviewed historical correction.",
        "CONFLICT",
        409,
    )
    if values.get("date_of_birth"):
        require(
            getdate(values["date_of_birth"]) < getdate(starts_on),
            "Date of birth must be before the enrollment date.",
        )
    student = frappe.get_doc(
        {"doctype": "Student", **values, "enabled": 1, "custom_daymark_campus": access.campus}
    ).insert(ignore_permissions=True)
    enrollment = frappe.get_doc(
        {
            "doctype": "Program Enrollment",
            "student": student.name,
            "program": school_class.program,
            "academic_year": school_class.academic_year,
            "enrollment_date": starts_on,
            "fees": [],
            "custom_daymark_campus": access.campus,
        }
    ).insert(ignore_permissions=True)
    enrollment.flags.ignore_permissions = True
    enrollment.submit()
    group = frappe.get_doc("Student Group", school_class.student_group)
    group.append(
        "students",
        {
            "student": student.name,
            "student_name": student.student_name,
            "group_roll_number": roll,
            "active": 1,
        },
    )
    group.save(ignore_permissions=True)
    insert_owned(
        "Daymark Enrollment",
        {
            "campus": access.campus,
            "school_class": school_class.name,
            "student": student.name,
            "program_enrollment": enrollment.name,
            "start_date": starts_on,
            "roll_number": roll,
        },
    )
    audit(access, "student.enrolled", "Student", student.name, {"school_class": school_class.name})
    return student.name
