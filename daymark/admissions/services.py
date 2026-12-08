from datetime import timedelta

import frappe
from frappe.utils import getdate, today, validate_email_address

from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.students.services import enroll_student


def create_guardian(data):
    access = authorize(data.campus, "school")

    def action():
        if data.email:
            validate_email_address(data.email, throw=True)
        doc = frappe.get_doc(
            {
                "doctype": "Guardian",
                "guardian_name": data.guardian_name,
                "email_address": data.email,
                "mobile_number": data.mobile,
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        audit(access, "guardian.created", doc.doctype, doc.name)
        return {"guardian": doc.name}

    return execute(
        access, "guardian.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def apply(data):
    access = authorize(data.campus, "school")

    def action():
        authorize_class(access, data.school_class, data.joining_date)
        require(
            data.application_date <= getdate(today()), "Application date cannot be in the future."
        )
        school_class = frappe.get_doc("Daymark Class", data.school_class)
        year = frappe.get_doc("Academic Year", school_class.academic_year)
        require(
            getdate(year.year_start_date) <= data.joining_date <= getdate(year.year_end_date),
            "Enrollment date must be within the academic session.",
        )
        if data.guardian:
            require(
                frappe.db.exists(
                    "Guardian", {"name": data.guardian, "custom_daymark_campus": access.campus}
                ),
                "Choose a guardian from this campus.",
                "FORBIDDEN",
                403,
            )
        source_key = (
            stable_id(access.campus, school_class.academic_year, data.source_id)
            if data.source_id
            else None
        )
        if source_key:
            require(
                not frappe.db.exists("Daymark Admission", {"source_id": source_key}),
                "This external student reference already has an application.",
                "CONFLICT",
                409,
            )
        applicant = frappe.get_doc(
            {
                "doctype": "Student Applicant",
                "naming_series": "EDU-APP-.YYYY.-",
                "first_name": data.first_name,
                "last_name": data.last_name,
                "date_of_birth": data.date_of_birth,
                "program": school_class.program,
                "academic_year": school_class.academic_year,
                "application_date": data.application_date,
                "application_status": "Applied",
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Admission",
            {
                "campus": access.campus,
                "applicant": applicant.name,
                "school_class": school_class.name,
                "application_date": data.application_date,
                "joining_date": data.joining_date,
                "kind": data.kind,
                "state": "Applied",
                "guardian": data.guardian,
                "relation": data.relation,
                "b_form_status": data.b_form_status,
                "documents": frappe.as_json([row.model_dump() for row in data.documents]),
                "source_id": source_key,
                "revision": 1,
            },
        )
        if data.b_form_status == "Pending":
            task = insert_owned(
                "Daymark Followup",
                {
                    "campus": access.campus,
                    "title": f"B-Form · {applicant.title}",
                    "reference_type": doc.doctype,
                    "reference_name": doc.name,
                    "due_date": data.application_date + timedelta(days=7),
                    "assigned_to": access.user,
                    "state": "Open",
                },
            )
            enqueue(
                access,
                "admission.b_form_followup",
                f"bform:{doc.name}",
                {
                    "recipients": [access.user],
                    "title": task.title,
                    "body": f"Follow up by {task.due_date}",
                    "route": "/students/admissions",
                },
            )
        audit(
            access,
            "admission.applied",
            doc.doctype,
            doc.name,
            {"kind": doc.kind, "class": school_class.name},
        )
        return {"application": doc.name, "revision": 1}

    return execute(
        access, "admission.apply", data.idempotency_key, data.model_dump(mode="json"), action
    )


def decide(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        require(
            frappe.db.exists(
                "Daymark Admission", {"name": data.application, "campus": access.campus}
            ),
            "This application is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Admission` WHERE name=%s FOR UPDATE", data.application
        )
        doc = frappe.get_doc("Daymark Admission", data.application)
        require(
            doc.revision == data.expected_revision and doc.state == "Applied",
            "The application has changed. Reload it first.",
            "CONFLICT",
            409,
        )
        applicant = frappe.get_doc("Student Applicant", doc.applicant)
        if data.decision == "Reject":
            require(len(data.reason) >= 5, "Explain the rejection for the application history.")
            doc.state = "Rejected"
            applicant.application_status = "Rejected"
        else:
            from daymark.admissions.policies import validate_application

            admission_policy = validate_application(access, doc)
            school_class = frappe.get_doc("Daymark Class", doc.school_class)
            frappe.db.sql(
                "SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", school_class.name
            )
            roll = (
                max(
                    frappe.get_all(
                        "Daymark Enrollment",
                        filters={"school_class": school_class.name},
                        pluck="roll_number",
                    )
                    or [0]
                )
                + 1
            )
            values = {
                "first_name": applicant.first_name,
                "last_name": applicant.last_name,
                "date_of_birth": applicant.date_of_birth,
                "joining_date": doc.joining_date,
            }
            if doc.guardian:
                values["guardians"] = [
                    {
                        "guardian": doc.guardian,
                        "relation": doc.relation,
                        "guardian_name": frappe.db.get_value(
                            "Guardian", doc.guardian, "guardian_name"
                        ),
                    }
                ]
            doc.student = enroll_student(access, school_class, values, roll, doc.joining_date)
            doc.state = "Approved"
            applicant.application_status = "Admitted"
            insert_owned(
                "Daymark Student Event",
                {
                    "campus": access.campus,
                    "student": doc.student,
                    "event_type": "Imported" if doc.kind == "Existing" else "Admitted",
                    "effective_date": doc.joining_date,
                    "actor": access.user,
                    "target_class": school_class.name,
                    "reason": data.reason,
                },
            )
        doc.revision += 1
        doc.approved_by = access.user
        doc.decision_reason = data.reason
        save_owned(doc)
        if data.decision == "Approve":
            from daymark.admissions.policies import assign_admission_plan

            # Save approval within the same outer transaction so the fee module
            # can distinguish a genuine new admission from an existing import.
            if doc.kind == "New":
                doc.fee_plan = assign_admission_plan(access, doc, admission_policy, data)
                doc.admission_policy = admission_policy.name if admission_policy else None
                save_owned(doc)
        applicant.save(ignore_permissions=True)
        audit(
            access,
            "admission." + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"student": doc.student, "reason": data.reason},
        )
        return {
            "application": doc.name,
            "student": doc.student,
            "state": doc.state,
            "revision": doc.revision,
        }

    return execute(
        access, "admission.decide", data.idempotency_key, data.model_dump(mode="json"), action
    )


def enroll(data):
    """Create and approve one student atomically using the existing validations."""
    from daymark.admissions.schemas import DecisionCommand

    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        application = apply(
            data.model_copy(update={"idempotency_key": stable_id("apply", data.idempotency_key)})
        )
        result = decide(
            DecisionCommand(
                campus=data.campus,
                idempotency_key=stable_id("approve", data.idempotency_key),
                application=application["application"],
                expected_revision=application["revision"],
                decision="Approve",
                reason="Reviewed and enrolled from Add student.",
            )
        )
        return result | {"school_class": data.school_class, "joining_date": str(data.joining_date)}

    return execute(
        access, "admission.enroll", data.idempotency_key, data.model_dump(mode="json"), action
    )


def workspace(campus):
    access = authorize(campus, "school")
    from daymark.admissions.policies import on_date

    policy = on_date(campus, today())
    applications = frappe.get_all(
        "Daymark Admission",
        filters={"campus": campus},
        fields=[
            "name",
            "applicant",
            "school_class",
            "application_date",
            "joining_date",
            "kind",
            "state",
            "guardian",
            "b_form_status",
            "student",
            "revision",
        ],
        order_by="creation desc",
        limit=100,
    )
    applicants = {
        row.name: row
        for row in frappe.get_all(
            "Student Applicant",
            filters={"name": ["in", [r.applicant for r in applications] or [""]]},
            fields=["name", "title", "date_of_birth"],
        )
    }
    for row in applications:
        applicant = applicants.get(row.applicant)
        row["student_name"] = applicant.title if applicant else row.applicant
        row["date_of_birth"] = (
            str(applicant.date_of_birth) if applicant and applicant.date_of_birth else None
        )
    return {
        "policy": {
            "name": policy.name,
            "version": policy.version,
            "fee_plan_mode": policy.fee_plan_mode,
            "required_documents": frappe.parse_json(policy.required_documents),
            "effective_from": str(policy.effective_from),
        }
        if policy
        else None,
        "latest_policy_version": max(
            frappe.get_all("Daymark Admission Policy", filters={"campus": campus}, pluck="version"),
            default=0,
        ),
        "can_configure": "Owner" in access.roles,
        "applications": applications,
        "can_approve": access.manager and not access.support_read_only,
        "documents_optional": True,
        "classes": frappe.get_all(
            "Daymark Class",
            filters={"campus": campus, "active": 1},
            fields=["name", "class_name"],
            order_by="class_name asc",
        ),
        "guardians": frappe.get_all(
            "Guardian",
            filters={"custom_daymark_campus": campus},
            fields=["name", "guardian_name", "email_address", "mobile_number"],
            order_by="guardian_name asc",
            limit=500,
        ),
        "followups": frappe.get_all(
            "Daymark Followup",
            filters={"campus": campus, "state": "Open"},
            fields=["name", "title", "due_date", "assigned_to"],
            order_by="due_date asc",
            limit=100,
        ),
    }


def complete_followup(data):
    access = authorize(data.campus, "school")

    def action():
        require(
            frappe.db.exists("Daymark Followup", {"name": data.followup, "campus": data.campus}),
            "This follow-up is unavailable.",
            "NOT_FOUND",
            404,
        )
        task = frappe.get_doc("Daymark Followup", data.followup)
        require(
            task.assigned_to == access.user or access.manager,
            "This follow-up is assigned to another colleague.",
            "FORBIDDEN",
            403,
        )
        task.state = "Done"
        task.notes = data.notes
        save_owned(task)
        if task.reference_type == "Daymark Admission":
            admission = frappe.get_doc(task.reference_type, task.reference_name)
            require(
                admission.campus == access.campus,
                "The application is unavailable.",
                "FORBIDDEN",
                403,
            )
            admission.b_form_status = "Received"
            admission.revision += 1
            save_owned(admission)
        audit(access, "followup.completed", task.doctype, task.name, {"notes": data.notes})
        return {"state": task.state}

    return execute(
        access, "followup.complete", data.idempotency_key, data.model_dump(mode="json"), action
    )
