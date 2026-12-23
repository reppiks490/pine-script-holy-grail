import unittest

import massive_nq_2025_rsi2_screen as rsi_screen


class WilderRsiTests(unittest.TestCase):
    def test_rsi_uses_wilder_smoothing_and_first_valid_period(self):
        values = rsi_screen.rsi_wilder([1.0, 2.0, 3.0, 2.0, 1.0], 2)
        self.assertIsNone(values[0])
        self.assertIsNone(values[1])
        self.assertEqual(values[2], 100.0)
        self.assertEqual(values[3], 50.0)
        self.assertEqual(values[4], 25.0)

    def test_flat_series_returns_neutral_rsi_after_initialization(self):
        values = rsi_screen.rsi_wilder([10.0, 10.0, 10.0, 10.0], 2)
        self.assertEqual(values[2:], [50.0, 50.0])


if __name__ == "__main__":
    unittest.main()
