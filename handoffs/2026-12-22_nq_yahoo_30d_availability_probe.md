# NQ 1m 30-day feed probe — 2026-12-22

One unauthenticated, read-only Yahoo chart request for NQ=F 1-minute bars over 2026-11-23 through 2026-12-22 returned HTTP 429, `text/html`, with body prefix `Edge: Too Many Requests`. It was not retried. No OHLC rows, CSV, or new RTH dates were returned. The response cannot be attributed to Yahoo upstream versus an egress edge from the captured headers, so it does not establish that Yahoo lacks the history or entitlement.

The frozen replay and the predeclared 10-cell TP/risk sensitivity were skipped. The existing six-session Yahoo snapshot is preserved separately: 5/6 wins (83.33%), PF 1.223, +$360, and $1,615 trade-close drawdown. Its only complete five-session week had 4/5 winning trades and -$35 net; the next observed week is partial with one session and one trade. This short sample still fails the candidate's desired accuracy and drawdown profile.

The one-shot attempt used no credentials, cookies, paid endpoint, or retry. No raw bars were uploaded. The response and request metadata are in [the derived JSON record](../research/nq_yahoo_1m_30d_followup_2026-12-22.json). The private local runner is retained outside this repository; it refuses a repeated `--fetch` when the prior request record exists.
