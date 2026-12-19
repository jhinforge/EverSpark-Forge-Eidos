"""Exercise the installed native adapter without a server or GPU."""

import unittest
from xml.etree import ElementTree

import eidos_native
from body import build, svg


class TestBinding(unittest.TestCase):
    def test_span(self):
        self.assertEqual(eidos_native.symmetric_span(512, 201.5), (411.25, 612.75))

    def test_invalid_width(self):
        with self.assertRaises(ValueError):
            eidos_native.symmetric_span(0, -1)

    def test_projection(self):
        ref = build()
        big = build(width=2048, height=3072)
        self.assertEqual(ref["points_mm"], big["points_mm"])
        for k, (x, y) in ref["points_px"].items():
            self.assertEqual(big["points_px"][k], (2 * x, 2 * y))
        self.assertEqual(ElementTree.fromstring(svg(ref)).get("width"), "1024")

    def test_girth_and_width(self):
        ref = build()
        adjusted = build(factors={"waist_girth": 1.1})
        self.assertEqual(ref["points_px"], adjusted["points_px"])
        self.assertAlmostEqual(adjusted["measurements_mm"]["waist_girth"], 723.69)
        self.assertNotEqual(
            build(factors={"waist_width": 0.9})["points_px"], ref["points_px"]
        )

    def test_invalid_input(self):
        for options in (
            {"width": 10},
            {"heads": 0},
            {"fill": 1.5},
            {"factors": {"shin": float("inf")}},
        ):
            with self.assertRaises(ValueError):
                build(**options)


if __name__ == "__main__":
    unittest.main()
