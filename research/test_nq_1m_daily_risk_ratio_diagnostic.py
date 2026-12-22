import unittest

if __package__:
    from .nq_1m_daily_risk_ratio_diagnostic import summarize
else:
    from nq_1m_daily_risk_ratio_diagnostic import summarize


class DailyDrawdownTests(unittest.TestCase):
    def test_largest_percentage_and_cash_drawdowns_can_differ(self):
        days = ["2026-09-14", "2026-09-15", "2026-09-16"]
        # Starting at $100k, the first loss is 10%. The later $15k loss
        # is only 7.5% of the new $200k peak.
        trades = [
            {"entry_et": day + "T10:00:00-04:00", "net_usd": pnl}
            for day, pnl in zip(days, [-10_000, 110_000, -15_000])
        ]
        result = summarize({"rth_sessions_et": days}, {"all": {"trade_rows": trades}}, "all")
        self.assertEqual(result["daily_close_max_drawdown_usd"], 15_000)
        self.assertEqual(result["daily_close_max_drawdown_pct_of_peak_equity"], 10.0)


if __name__ == "__main__":
    unittest.main()
