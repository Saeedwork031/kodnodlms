from collections import Counter

from daymark.core.errors import require


def validate_roster(roster_ids, entries):
    ids = [row["student"] for row in entries]
    require(len(ids) == len(set(ids)), "A student appears more than once in this register.")
    require(
        set(ids) == set(roster_ids),
        "The class roster changed. Reload it before saving.",
        "CONFLICT",
        409,
    )


def totals(entries):
    counts = Counter(row["attendance"] for row in entries)
    return {
        "students": len(entries),
        "present": counts["Present"] + counts["Late"],
        "late": counts["Late"],
        "absent": counts["Absent-excused"] + counts["Absent-unexcused"],
        "excused": counts["Absent-excused"],
    }


def reporting_credit(status, late_credit, excused_denominator):
    """Return credited days and eligible denominator separately from physical counts."""
    require(
        status in {"Present", "Late", "Absent-excused", "Absent-unexcused", "Unmarked"},
        "Invalid attendance status.",
    )
    require(
        late_credit in {"Full", "None"} and excused_denominator in {"Include", "Exclude"},
        "Approve an attendance reporting policy first.",
    )
    denominator = int(not (status == "Absent-excused" and excused_denominator == "Exclude"))
    credited = int(status == "Present" or (status == "Late" and late_credit == "Full"))
    return credited, denominator
