"""Exercise the installed native adapter without a server or GPU."""
import unittest

import eidos_native


class TestBinding(unittest.TestCase):
    def test_span(self):
        self.assertEqual(eidos_native.symmetric_span(512, 201.5), (411.25, 612.75))

    def test_invalid_width(self):
        with self.assertRaises(ValueError):
            eidos_native.symmetric_span(0, -1)


if __name__ == "__main__":
    unittest.main()
