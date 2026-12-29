"""Regression: generate_junit must escape XML special characters.

Platform names containing &, <, > or " produce malformed XML that no
parser can read.
"""
import os
import unittest
import xml.etree.ElementTree as ET

from eosim.artifacts.manager import generate_junit


class TestJUnitXmlEscape(unittest.TestCase):
    def test_special_chars_in_platform_name(self, tmp_path=None):
        """A platform name with XML special chars must produce valid XML."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "junit.xml")
            results = [
                {"platform": 'stm32 <rev-B> & "fast"', "success": True, "duration_s": 1.5},
                {"platform": "normal-board", "success": False, "duration_s": 0.3},
            ]
            generate_junit(results, output=out)

            # Must parse as valid XML
            tree = ET.parse(out)
            root = tree.getroot()
            cases = root.findall("testcase")
            self.assertEqual(len(cases), 2)
            self.assertIn("<rev-B>", cases[0].get("name"))

    def test_ampersand_alone(self):
        """A bare & in platform name must not break XML."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "junit.xml")
            generate_junit(
                [{"platform": "A & B", "success": True, "duration_s": 0.1}],
                output=out,
            )
            tree = ET.parse(out)
            case = tree.getroot().find("testcase")
            self.assertEqual(case.get("name"), "A & B")


if __name__ == "__main__":
    unittest.main()
