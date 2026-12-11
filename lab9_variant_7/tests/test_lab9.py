import unittest
from lab9 import (
    students, is_valid_email, build_corrections,
    GROUP_PATTERN, EMAIL_PATTERN
)
import re


class Lab9Variant7Tests(unittest.TestCase):
    def test_valid_email(self):
        self.assertTrue(is_valid_email("student@atu.edu.kz"))

    def test_invalid_email_missing_at(self):
        self.assertFalse(is_valid_email("student_at_atu.kz"))

    def test_invalid_email_missing_domain_dot(self):
        self.assertFalse(is_valid_email("student@atukz"))

    def test_all_supplied_group_codes_are_valid(self):
        self.assertTrue(all(re.fullmatch(GROUP_PATTERN, s["group"]) for s in students))

    def test_only_timur_email_is_invalid_in_source_data(self):
        invalid = [s["name"] for s in students if not is_valid_email(s["email"])]
        self.assertEqual(invalid, ["Timur"])

    def test_correction_is_proposed(self):
        corrections = build_corrections(students)
        self.assertEqual(len(corrections), 1)
        self.assertEqual(corrections[0]["name"], "Timur")
        self.assertEqual(corrections[0]["suggested_email"], "timur@atu.edu.kz")
        self.assertTrue(corrections[0]["valid_after_correction"])

    def test_original_data_is_not_mutated(self):
        original = [dict(s) for s in students]
        build_corrections(students)
        self.assertEqual(students, original)

    def test_empty_records(self):
        self.assertEqual(build_corrections([]), [])

    def test_email_pattern_fullmatch(self):
        self.assertIsNotNone(re.fullmatch(EMAIL_PATTERN, "a.b+1@atu.edu.kz"))
        self.assertIsNone(re.fullmatch(EMAIL_PATTERN, "x@atu"))

    def test_correction_for_non_standard_invalid_address(self):
        data = [{
            "name": "Test", "group": "IS-24-01", "score": 80,
            "attendance": 90, "email": "test_at_atu.kz"
        }]
        result = build_corrections(data)
        self.assertEqual(result[0]["suggested_email"], "test@atu.edu.kz")
        self.assertTrue(result[0]["valid_after_correction"])


if __name__ == "__main__":
    unittest.main()
