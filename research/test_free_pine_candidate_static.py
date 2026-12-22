from pathlib import Path
import math
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "pine" / "icarus_free_1m_supertrend_candidate.pine"
if not SOURCE.exists():
    SOURCE = ROOT / "icarus_free_1m_supertrend_candidate.pine"


class FreePineCandidateStaticTests(unittest.TestCase):
    def test_simulated_one_nq_contract_is_affordable(self):
        declaration = SOURCE.read_text().split(")\n", 1)[0]
        def number(name, default):
            m = re.search(rf"\b{name}\s*=\s*([\d.]+)", declaration)
            return float(m[1]) if m else default

        # Pine v6 defaults to 100% margin. A 30,000 point NQ contract
        # represents $600,000 of exposure, even for a one-contract order.
        capital = number("initial_capital", 0)
        for margin in ("margin_long", "margin_short"):
            required = 30_000 * 20 * number(margin, 100) / 100
            self.assertGreater(required, 0)
            self.assertLess(required, capital, margin)

    def test_strategy_entries_have_fill_alert_messages(self):
        pine = SOURCE.read_text()
        self.assertNotIn("alertcondition(", pine)
        entries = re.findall(r"strategy\.entry\([^\n]+", pine)
        self.assertEqual(len(entries), 2)
        self.assertTrue(all("alert_message=" in entry for entry in entries))

    def test_every_strategy_order_has_a_fill_alert_message(self):
        pine = SOURCE.read_text()
        calls = re.findall(r"strategy\.(?:entry|exit|close_all|close)\(([^)]*)\)", pine, re.S)
        self.assertEqual(len(calls), 9)
        missing = [call for call in calls if "alert_message=" not in call]
        self.assertEqual(missing, [])
        exits = re.findall(r"strategy\.exit\(([^)]*)\)", pine, re.S)
        self.assertEqual(len(exits), 4)
        missing_level_messages = [
            call for call in exits
            if "alert_profit=" not in call or "alert_loss=" not in call
        ]
        self.assertEqual(missing_level_messages, [])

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

    def test_one_minute_supertrend_uses_extended_standard_series(self):
        pine = SOURCE.read_text()
        self.assertIn('request.security(ethTicker, "1", f_current_supertrend()', pine)
        self.assertIn("lookahead=barmerge.lookahead_off", pine)
        self.assertIn("stReady and flip1m", pine)
        self.assertNotIn("[st1mLine, dir1m] = ta.supertrend", pine)

    def test_early_close_flattening_uses_explicit_et_schedule(self):
        pine = SOURCE.read_text()
        self.assertIn('input.string("2026-09-07@13:00;2026-11-27@13:00"', pine)
        self.assertIn("f_rth_close_timestamp(earlyCloseSchedule)", pine)
        self.assertIn("time_close < effectiveRthCloseTs", pine)
        self.assertIn("time_close >= effectiveRthCloseTs", pine)
        self.assertNotIn("session.islastbar_regular", pine)

    def test_early_close_schedule_fails_closed_on_invalid_entries(self):
        pine = SOURCE.read_text()
        self.assertIn("closeScheduleValid", pine)
        self.assertIn("runtime.error(\"Invalid early-close schedule", pine)
        self.assertIn("closeTs := math.min(closeTs, parsedCloseTs)", pine)
        self.assertIn("hourPart == math.floor(hourPart)", pine)
        self.assertIn("minutePart == math.floor(minutePart)", pine)
        self.assertIn("closeHour == 9 and closeMinute >= 30", pine)
        self.assertIn('str.format_time(dateCheckTs, "yyyy-MM-dd", TZ) == dateText', pine)
        self.assertIn('str.format_time(parsedCloseTs, "HH:mm", TZ) == timeText', pine)

    def test_end_of_session_cancels_pending_entries_and_uses_entry_buffer(self):
        pine = SOURCE.read_text()
        self.assertIn("time_close < effectiveRthCloseTs - 60000", pine)
        start = pine.index("if barstate.isconfirmed and eodBar")
        end = pine.index("// Trail from a completed 1m bar", start)
        end_of_day = pine[start:end]
        self.assertLess(end_of_day.index("strategy.cancel_all()"), end_of_day.index("if strategy.position_size != 0"))


    def test_stop_tick_rounding_matches_research_model_at_float_boundary(self):
        pine = SOURCE.read_text()
        model = (ROOT / "research" / "nq_1m_supertrend_ride_research.py").read_text()
        self.assertIn("math.ceil(risk / syminfo.mintick - 1e-10)", pine)
        self.assertIn("math.ceil(risk_points / tick - 1e-10)", model)

        # Treat a ratio less than 1e-10 above an integer as float noise.
        ratio = 12 + 5e-11
        self.assertEqual(math.ceil(ratio), 13)
        self.assertEqual(math.ceil(ratio - 1e-10), 12)


if __name__ == "__main__":
    unittest.main()
