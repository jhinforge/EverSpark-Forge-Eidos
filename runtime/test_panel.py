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

    def test_mode_roundtrip(self):
        base = preview(self.values | {"heads": 7.25, "shin": 1.08})
        free = preview(base["free"] | {"mode": "free"})
        longer = preview(
            base["free"] | {"mode": "free", "torso": base["free"]["torso"] + 50}
        )
        self.assertAlmostEqual(longer["data"]["measurements_mm"]["height"], 1645.4)
        self.assertAlmostEqual(longer["free"]["shin"], base["free"]["shin"])
        for original, switched in [(base, free), (longer, preview(longer["linked"]))]:
            for name, point in original["data"]["points_mm"].items():
                for a, b in zip(
                    point, switched["data"]["points_mm"][name], strict=True
                ):
                    self.assertAlmostEqual(a, b)

    def test_head_style(self):
        original = preview(self.values | {"heads": 5})
        adaptive = preview(self.values | {"heads": 5, "adaptive_head": True})
        styled = preview(adaptive["linked"] | {"youth": 100})
        self.assertEqual(
            original["free"]["head_height"], adaptive["free"]["head_height"]
        )
        self.assertLess(
            adaptive["data"]["measurements_mm"]["head_width"],
            original["data"]["measurements_mm"]["head_width"],
        )
        self.assertNotEqual(adaptive["svg"], styled["svg"])
        for key in ("top", "chin", "shoulder_l", "waist_r", "sole_r"):
            self.assertEqual(
                original["data"]["points_mm"][key], styled["data"]["points_mm"][key]
            )
        free = preview(styled["free"] | {"mode": "free"})
        self.assertAlmostEqual(
            free["data"]["measurements_mm"]["head_width"],
            styled["data"]["measurements_mm"]["head_width"],
        )
        self.assertEqual(free["linked"]["youth"], 100)
        self.assertTrue(free["linked"]["adaptive_head"])
        self.assertEqual(
            original["svg"],
            preview(self.values | {"heads": 5, "youth": 0, "adaptive_head": False})[
                "svg"
            ],
        )

    def test_bad_inputs(self):
        for extra in (
            {"heads": None},
            {"youth": None},
            {"adaptive_head": 1},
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
