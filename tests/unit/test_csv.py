import unittest

from daymark.imports.csv_codec import parse, safe_cell


class CsvSafetyTest(unittest.TestCase):
    def test_field_mapping_and_missing_columns(self):
        rows, mapping = parse(
            "id,name,birth,admit,enroll\nA,Synthetic,2014-01-01,2025-01-01,2025-01-01\n",
            {
                "external_id": "id",
                "first_name": "name",
                "date_of_birth": "birth",
                "admission_date": "admit",
                "enrollment_date": "enroll",
            },
        )
        self.assertEqual(rows[0]["values"]["external_id"], "A")
        self.assertFalse(rows[0]["error"])
        with self.assertRaises(ValueError):
            parse("name\nOnly Name\n", {})

    def test_utf8_size_and_null_byte_limits(self):
        for text in ("x\x00", "界" * 700000):
            with self.assertRaises(ValueError):
                parse(text, {})

    def test_formula_injection_and_leading_whitespace(self):
        for value in ("=1+1", "+cmd", "-10+20", "@SUM(A1)", "  =1", "\tvalue", "\rvalue"):
            self.assertTrue(safe_cell(value).startswith("'"))
        self.assertEqual(safe_cell("ordinary text"), "ordinary text")
