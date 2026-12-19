"""Run with .venv/bin/python runtime/test_panel.py."""

import unittest
from xml.etree import ElementTree

from panel import DEFAULTS, FACTORS, preview


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.values = DEFAULTS | dict.fromkeys(FACTORS, 1)

    def test_preview(self):
        result = preview(self.values | {"shin": 1.1})
        self.assertAlmostEqual(result["data"]["measurements_mm"]["shin"], 396.33)
        self.assertEqual(ElementTree.fromstring(result["svg"]).get("width"), "1024")

    def test_bad_inputs(self):
        for extra in (
            {"heads": None},
            {"fill": 2},
            {"shin": 20},
            {"width": 999.5},
            {"waist_width": False},
            {"height_mm": float("inf")},
            {"unknown": 1},
        ):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                preview(self.values | extra)


if __name__ == "__main__":
    unittest.main()
