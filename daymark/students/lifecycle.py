"""Effective enrollment transitions. Historical documents and payer balances stay put."""

from datetime import timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import accessible_campuses, authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def scoped_enrollments(access, student):
    rows = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": access.campus, "student": student},
        fields=[
            "name",
            "school_class",
            "program_enrollment",
            "start_date",
            "end_date",
            "roll_number",
        ],
        order_by="start_date desc",
    )
    require(rows, "This student is unavailable.", "NOT_FOUND", 404)
    if not access.manager and "Admissions" not in access.roles:
        allowed = False
        for row in rows:
            if getdate(row.start_date) <= getdate(today()) and (
                not row.end_date or getdate(row.end_date) >= getdate(today())
            ):
                try:
                    authorize_class(access, row.school_class, today())
                    allowed = True
                except Exception as error:
                    from daymark.core.errors import DomainError

                    if not isinstance(error, DomainError):
                        raise
        require(allowed, "This student is unavailable.", "FORBIDDEN", 403)
    return rows


def profile(campus, student, period=None):
    access = authorize(campus, "students")
    enrollments = scoped_enrollments(access, student)
    from daymark.students.summary import academic

    doc = frappe.get_doc("Student", student)
    result = {
        **academic(access, student, enrollments, period),
        "name": doc.name,
        "student_name": doc.student_name,
        "date_of_birth": doc.date_of_birth,
        "enrollments": enrollments,
        "can_manage": access.manager,
        "can_link": bool(access.roles & {"Owner", "Principal"}),
        "student_email": doc.student_email_id if access.manager else None,
        "events": frappe.get_all(
            "Daymark Student Event",
            filters={"campus": campus, "student": student},
            fields=["name", "event_type", "effective_date", "reason", "actor"],
            order_by="effective_date desc, creation desc",
        ),
        "guardians": [],
        "balances": None,
        "target_classes": [],
        "admissions": frappe.get_all(
            "Daymark Admission", filters={"campus": campus, "student": student}, pluck="name"
        )
        if access.manager or "Admissions" in access.roles
        else [],
        "receipts": None,
        "fee_plans": None,
    }
    if access.manager or "Admissions" in access.roles:
        for guardian in doc.guardians:
            result["guardians"].append(
                {
                    "name": guardian.guardian,
                    "guardian_name": guardian.guardian_name,
                    "relation": guardian.relation,
                    "email": frappe.db.get_value("Guardian", guardian.guardian, "email_address"),
                }
            )
    if access.roles & {"Owner", "Principal", "Accountant", "Cashier"}:
        invoices = frappe.get_all(
            "Sales Invoice",
            filters={
                "custom_daymark_campus": campus,
                "custom_daymark_student": student,
                "docstatus": 1,
            },
            fields=["name", "posting_date", "grand_total", "outstanding_amount"],
            order_by="posting_date desc",
            limit=100,
        )
        result["balances"] = invoices
        result["receipts"] = frappe.get_all(
            "Payment Entry",
            filters={
                "custom_daymark_campus": campus,
                "custom_daymark_student": student,
                "docstatus": 1,
                "payment_type": "Receive",
            },
            fields=["name", "posting_date", "paid_amount", "unallocated_amount"],
            order_by="posting_date desc",
            limit=100,
        )
        result["fee_plans"] = frappe.get_all(
            "Daymark Fee Plan",
            filters={"campus": campus, "student": student},
            fields=[
                "name",
                "policy",
                "effective_from",
                "effective_to",
                "discount_kind",
                "discount_percent",
            ],
            order_by="effective_from desc",
            limit=100,
        )
    if access.manager:
        permitted = accessible_campuses()
        targets = frappe.get_all(
            "Daymark Class",
            filters={"campus": ["in", permitted], "active": 1},
            fields=["name", "class_name", "campus", "academic_year"],
        )
        for row in targets:
            target = authorize(row.campus, "students")
            if not target.manager:
                continue
            row["campus_name"] = frappe.db.get_value("Daymark Campus", row.campus, "campus_name")
            result["target_classes"].append(row)
    return result


def transition(data):
    access = authorize(data.campus, "students")
    require_roles(access, "Owner", "Principal", "Coordinator")
    scoped_enrollments(access, data.student)

    def action():
        require(
            data.effective_date >= getdate(today()),
            "Use today or a future effective date; historical records need a reviewed correction.",
        )
        frappe.db.sql("SELECT name FROM `tabStudent` WHERE name=%s FOR UPDATE", data.student)
        rows = frappe.get_all(
            "Daymark Enrollment",
            filters={"student": data.student},
            fields=["name", "campus", "school_class", "start_date", "end_date"],
        )
        current = next(
            (r for r in rows if r.name == data.current_enrollment and r.campus == access.campus),
            None,
        )
        if data.action == "Readmit":
            require(
                not any(not r.end_date or getdate(r.end_date) >= data.effective_date for r in rows),
                "The student already has a current or future enrollment.",
                "CONFLICT",
                409,
            )
        else:
            require(
                current
                and getdate(current.start_date) < data.effective_date
                and not current.end_date,
                "The current enrollment changed or the effective date overlaps its start. Reload first.",
                "CONFLICT",
                409,
            )
            require(
                not any(
                    r.name != current.name
                    and (not r.end_date or getdate(r.end_date) >= data.effective_date)
                    for r in rows
                ),
                "A future enrollment already exists.",
                "CONFLICT",
                409,
            )
        target = None
        promotion_card = None
        if data.action == "Promote":
            from daymark.assessments.promotion import approved_result

            promotion_card = approved_result(
                access.campus,
                data.student,
                current.school_class,
                data.promotion_exam,
                data.effective_date,
            )
        if data.action != "Leave":
            target_access = authorize(data.target_campus or access.campus, "students")
            require_roles(target_access, "Owner", "Principal", "Coordinator")
            authorize_class(target_access, data.target_class, data.effective_date)
            frappe.db.sql(
                "SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", data.target_class
            )
            target = frappe.get_doc("Daymark Class", data.target_class)
            year = frappe.get_doc("Academic Year", target.academic_year)
            require(
                getdate(year.year_start_date) <= data.effective_date <= getdate(year.year_end_date),
                "Choose a date within the target academic session.",
            )
            require(not current or target.name != current.school_class, "Choose a different class.")
            occupancy = frappe.get_all(
                "Daymark Enrollment",
                filters={"school_class": target.name},
                fields=["start_date", "end_date"],
            )
            require(
                sum(
                    getdate(r.start_date) <= data.effective_date
                    and (not r.end_date or getdate(r.end_date) >= data.effective_date)
                    for r in occupancy
                )
                < target.capacity,
                "The target class is full.",
                "CONFLICT",
                409,
            )
        if current:
            old = frappe.get_doc("Daymark Enrollment", current.name)
            old.end_date = data.effective_date - timedelta(days=1)
            save_owned(old)
            for name in frappe.get_all(
                "Daymark Fee Plan",
                filters={"campus": access.campus, "student": data.student},
                pluck="name",
            ):
                plan = frappe.get_doc("Daymark Fee Plan", name)
                require(
                    getdate(plan.effective_from) < data.effective_date,
                    "Resolve future fee plans before changing enrollment.",
                    "CONFLICT",
                    409,
                )
                if not plan.effective_to or getdate(plan.effective_to) >= data.effective_date:
                    plan.effective_to = old.end_date
                    save_owned(plan)
        enrollment = None
        if target:
            # Education has one Program Enrollment per student/program/session, even across class moves.
            # Reuse it without rewriting its origin; Daymark Enrollment owns campus-effective placement.
            program_name = frappe.db.get_value(
                "Program Enrollment",
                {
                    "student": data.student,
                    "program": target.program,
                    "academic_year": target.academic_year,
                    "docstatus": 1,
                },
                "name",
            )
            if not program_name:
                program = frappe.get_doc(
                    {
                        "doctype": "Program Enrollment",
                        "student": data.student,
                        "program": target.program,
                        "academic_year": target.academic_year,
                        "enrollment_date": data.effective_date,
                        "fees": [],
                        "custom_daymark_campus": target.campus,
                    }
                ).insert(ignore_permissions=True)
                program.flags.ignore_permissions = True
                program.submit()
                program_name = program.name
            roll = (
                max(
                    frappe.get_all(
                        "Daymark Enrollment",
                        filters={"school_class": target.name},
                        pluck="roll_number",
                    )
                    or [0]
                )
                + 1
            )
            group = frappe.get_doc("Student Group", target.student_group)
            existing = next((r for r in group.students if r.student == data.student), None)
            if existing:
                existing.active = 1
            else:
                group.append(
                    "students",
                    {
                        "student": data.student,
                        "student_name": frappe.db.get_value(
                            "Student", data.student, "student_name"
                        ),
                        "group_roll_number": roll,
                        "active": 1,
                    },
                )
            group.save(ignore_permissions=True)
            enrollment = insert_owned(
                "Daymark Enrollment",
                {
                    "campus": target.campus,
                    "school_class": target.name,
                    "student": data.student,
                    "program_enrollment": program_name,
                    "start_date": data.effective_date,
                    "roll_number": roll,
                },
            ).name
        event_type = {
            "Transfer": "Transferred",
            "Promote": "Promoted",
            "Leave": "Left",
            "Readmit": "Readmitted",
        }[data.action]
        for scope in {access.campus, target.campus if target else access.campus}:
            insert_owned(
                "Daymark Student Event",
                {
                    "campus": scope,
                    "student": data.student,
                    "event_type": event_type,
                    "promotion_report_card": promotion_card if scope == access.campus else None,
                    "effective_date": data.effective_date,
                    "target_campus": target.campus if target else None,
                    "target_class": target.name if target else None,
                    "reason": data.reason,
                    "actor": access.user,
                },
            )
            audit(
                authorize(scope),
                "student." + event_type.lower(),
                "Student",
                data.student,
                {
                    "effective_date": str(data.effective_date),
                    "reason": data.reason,
                    "enrollment": enrollment,
                },
            )
        return {"student": data.student, "enrollment": enrollment, "state": event_type}

    return execute(
        access, "student.transition", data.idempotency_key, data.model_dump(mode="json"), action
    )
