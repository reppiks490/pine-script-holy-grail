from pathlib import Path
import math
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "pine" / "icarus_free_1m_supertrend_candidate.pine"
if not SOURCE.exists():
    SOURCE = ROOT / "icarus_free_1m_supertrend_candidate.pine"


class FreePineCandidateStaticTests(unittest.TestCase):
    def test_strategy_sets_simulated_margin_for_both_sides(self):
        declaration = SOURCE.read_text().split("strategy(", 1)[1].split(")", 1)[0]
        for side in ("long", "short"):
            with self.subTest(side=side):
                self.assertRegex(declaration, rf"\bmargin_{side}\s*=\s*10(?:\.0+)?\s*(?:,|$)")

    def test_cooldown_uses_fills_including_entry_bar_round_trips(self):
        pine = SOURCE.read_text()
        timing = pine[pine.index("int lastEntryTs ="):pine.index("bool cooldownOK")]
        self.assertIn("strategy.opentrades.entry_time(0)", timing)
        self.assertIn("strategy.closedtrades.entry_time(strategy.closedtrades - 1)", timing)
        self.assertIn("time_close - lastEntryTs >= cooldownMinutes * 60000", pine)
        self.assertNotRegex(pine, r"\blastEntryTs\s*:=\s*time(?:_close)?\b")

    def test_each_htf_gate_requires_a_ready_supertrend_line(self):
        pine = SOURCE.read_text()
        for period, suffix in ((10, "10Ha"), (20, "20Ha"), (60, "60")):
            with self.subTest(period=period):
                gate = pine.split(f"bool pass{period} =", 1)[1].splitlines()[0]
                self.assertIn(f"not na(st{suffix}Line) and", gate)
                self.assertIn(f"not na(dir{suffix}) and", gate)
                self.assertIn(f"dir{suffix} == dir1m", gate)

    def test_missing_close_bar_uses_order_session_deadline(self):
        pine = SOURCE.read_text()
        self.assertIn("var int orderSessionCloseTs = na", pine)
        self.assertIn("orderSessionCloseTs := effectiveRthCloseTs", pine)
        self.assertRegex(pine, r"\bor\s+\(not na\(orderSessionCloseTs\) and time_close >= orderSessionCloseTs\)")
        self.assertIn("if flip and nextOpenInRTH and not eodBar", pine)
        close_block = pine.split("if barstate.isconfirmed and eodBar", 1)[1].split("// Trail", 1)[0]
        self.assertRegex(close_block, r"strategy\.close_all\([^)]*immediately=true")
        self.assertIn("orderSessionCloseTs := na", close_block)

    def test_stop_tick_rounding_handles_float_boundary(self):
        pine = SOURCE.read_text()
        self.assertIn("math.ceil(risk / syminfo.mintick - 1e-10)", pine)

        # A ratio just above an integer can be float noise; epsilon adjustment
        # keeps the relative loss distance aligned with tick-rounded research.
        ratio = 12 + 5e-11
        self.assertEqual(math.ceil(ratio), 13)
        self.assertEqual(math.ceil(ratio - 1e-10), 12)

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
        self.assertIn('input.string("2026-09-07@13:00;2026-11-26@13:00;2026-11-27@13:15"', pine)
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


if __name__ == "__main__":
    unittest.main()
