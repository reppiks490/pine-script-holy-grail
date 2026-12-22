from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "research" / "mnq_5m_continuation_pullback.py"
LEDGER = ROOT / "research" / "mnq_5m_continuation_trade_ledger.csv"


class ContinuationLedgerFormatTests(unittest.TestCase):
    def test_runner_writes_unix_line_endings(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertIn('lineterminator="\\n"', source)

    def test_committed_ledger_has_no_carriage_returns(self):
        self.assertNotIn(b"\r", LEDGER.read_bytes())


if __name__ == "__main__":
    unittest.main()
