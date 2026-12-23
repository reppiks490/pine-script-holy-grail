import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "pine/icarus_nq_1m_supertrend_screened_lead.pine"


class ScreenedLeadStaticTests(unittest.TestCase):
    def test_screened_parameters_are_present(self):
        pine = SOURCE.read_text()
        self.assertIn('input.int(14, "Supertrend ATR length"', pine)
        self.assertIn('input.float(3.0, "Supertrend factor"', pine)
        self.assertIn('input.float(13.0, "Fixed target', pine)
        self.assertIn('input.float(100.0, "Maximum initial risk (points)"', pine)
        self.assertIn('input.int(480, "Minimum spacing between entries (minutes)"', pine)
        self.assertIn('input.string("10m+20m HA+60m Standard"', pine)

    def test_first_rth_open_signal_is_skipped_for_chart_session_parity(self):
        pine = SOURCE.read_text()
        self.assertIn("time_close > rthOpenTs", pine)
        self.assertNotIn("time_close >= rthOpenTs", pine)

    def test_script_is_marked_as_unqualified_research(self):
        pine = SOURCE.read_text().lower()
        self.assertIn("not forward-qualified", pine)
        self.assertIn("screened lead", pine)


if __name__ == "__main__":
    unittest.main()
