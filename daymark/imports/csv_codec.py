"""Bounded UTF-8 CSV parsing and spreadsheet-safe serialization; no database access."""

import csv
import io
from collections import Counter

from pydantic import ValidationError

from daymark.imports.schemas import ExistingStudent

FIELDS = list(ExistingStudent.model_fields)
REQUIRED = {name for name, field in ExistingStudent.model_fields.items() if field.is_required()}
MAX_ROWS = 5000


def parse(text, mapping, model=ExistingStudent):
    fields = list(model.model_fields)
    required = {name for name, field in model.model_fields.items() if field.is_required()}
    if len(text.encode("utf-8")) > 2_000_000 or "\x00" in text:
        raise ValueError("Use UTF-8 CSV without null bytes, no larger than 2 MB.")
    if set(mapping) - set(fields):
        raise ValueError("The field mapping contains unsupported fields.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    headers = reader.fieldnames or []
    if not headers or len(set(headers)) != len(headers) or len(headers) > 30:
        raise ValueError("Use a unique header for each of at most 30 CSV columns.")
    mapping = mapping or {field: field for field in fields if field in headers}
    if required - set(mapping) or any(v not in headers for v in mapping.values()):
        raise ValueError(
            "Map the required fields to existing columns: " + ", ".join(sorted(required)) + "."
        )
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Map each CSV column to at most one field.")
    rows = []
    for number, raw in enumerate(reader, 2):
        if len(rows) >= MAX_ROWS:
            raise ValueError("Split this file into imports of at most 5,000 rows.")
        values = {field: (raw.get(column) or "").strip() for field, column in mapping.items()}
        values = {k: v for k, v in values.items() if v or k in required}
        error = ""
        if None in raw:
            error = "This row has more cells than its header."
        try:
            parsed = model.model_validate(values).model_dump(mode="json")
        except ValidationError as exc:
            parsed = values
            error = "; ".join(".".join(map(str, e["loc"])) + ": " + e["msg"] for e in exc.errors())[
                :500
            ]
        rows.append({"row_number": number, "values": parsed, "error": error})
    if not rows:
        raise ValueError("The CSV contains no data rows.")
    counts = Counter(r["values"].get("external_id", "") for r in rows)
    for row in rows:
        if counts[row["values"].get("external_id", "")] > 1:
            row["error"] = "Duplicate external ID within this file."
    return rows, mapping


def safe_cell(value):
    text = str(value if value is not None else "")
    # Whitespace before an executable prefix must not bypass the spreadsheet guard.
    return (
        "'" + text
        if text.lstrip(" \t\r\n").startswith(("=", "+", "-", "@"))
        or text.startswith(("\t", "\r", "\n"))
        else text
    )


def serialize(headers, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(headers)
    writer.writerows([[safe_cell(row.get(h)) for h in headers] for row in rows])
    return output.getvalue()
