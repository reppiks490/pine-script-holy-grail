from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "pine" / "icarus_free_1m_supertrend_candidate.pine"
if not SOURCE.exists():
    SOURCE = ROOT / "icarus_free_1m_supertrend_candidate.pine"


class FreePineCandidateStaticTests(unittest.TestCase):
    def test_strategy_entries_have_fill_alert_messages(self):
        pine = SOURCE.read_text()
        self.assertNotIn("alertcondition(", pine)
        entries = re.findall(r"strategy\.entry\([^\n]+", pine)
        self.assertEqual(len(entries), 2)
        self.assertTrue(all("alert_message=" in entry for entry in entries))

    def test_allowed_reversal_does_not_reissue_old_bracket(self):
        pine = SOURCE.read_text()
        start = pine.index("if (oppositeOpen or flatAndReady) and cooldownOK and gatePass")
        end = pine.index("else if oppositeOpen", start)
        allowed_reversal_branch = pine[start:end]
        self.assertRegex(allowed_reversal_branch, r"if oppositeOpen\s+flipExitQueued := true")
        self.assertIn("not flipExitQueued", pine[pine.index("// Trail from a completed 1m bar only for the next bar."):])

    def test_higher_timeframe_context_uses_extended_session_tickers(self):
        pine = SOURCE.read_text()
        self.assertIn("ticker.modify(syminfo.tickerid, session = session.extended)", pine)
        self.assertIn("ticker.heikinashi(ethTicker)", pine)
        self.assertIn('request.security(ethTicker, "60"', pine)
        self.assertNotIn("ticker.heikinashi(syminfo.tickerid)", pine)


if __name__ == "__main__":
    unittest.main()
