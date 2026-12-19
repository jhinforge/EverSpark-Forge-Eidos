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

    def test_unbounded_controls(self):
        for extra in (
            {"width": 100000},
            {"height_mm": 100000},
            {"fill": 2},
            {"heads": 12},
            {"waist_width": 0.05},
            {"hip_width": 1.8},
        ):
            with self.subTest(extra=extra):
                preview(self.values | extra)
        cropped = preview(self.values | {"fill": 1.5})["data"]
        self.assertLess(cropped["points_px"]["top"][1], 0)

    def test_bad_inputs(self):
        for extra in (
            {"heads": None},
            {"fill": -1},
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
