# Local Pine runtime cross-check — 2026-12-23

## Scope

Run the current Pine source through a local PineTS runtime and line-based Pine v6 validator. This is an additional implementation check; it is not a TradingView compile or broker-emulator certification.

## Source and environment

- Pine source: `pine/icarus_free_1m_supertrend_candidate.pine`, SHA-256 `71253d427d8f20b3a38ecdb50475946b508a0f653f14ea5285505cb049b59dc2`.
- Runtime harness: `research/pine_runtime/` on `origin/codex/pine-order-tick-parity-20261222` at `f82d3d6f77ce57fa37ac7fa90045f1551f830bbf`.
- Runtime versions: PineTS 0.13.1, `pinescript-v6-validator` 0.4.3, Node 24.22.3, npm 11.19.1, Python 3.12.
- Input bars came from the user-owned `reppiks490/multi-level-csv` archive commit `a441ec1fab7f50ce9ea5e8a0f58818a855fc102a`; raw CSVs remain outside this repository.

| Input | Role | SHA-256 |
|---|---|---|
| `CME_MINI_DL_NQ1!, 1 3.csv` | Standard 1m NQ1! chart bars | `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` |
| `CME_MINI_DL_NQ1!, 9.csv` | Exported 20m Heikin Ashi context | `791b48fbe0c50397537d39c25a91fd509093fb722ba4835cc3abc739c8f6817c` |
| `CME_MINI_DL_NQ1!, 60.csv` | Exported 60m standard context | `0d78edafee6ed71b5ecb8b6b72179531deb4447755f15cb3d77ad9631c9326e5` |

## Results

- The deterministic no-data check exercised 5,520 synthetic 1m bars and six broker-control cases. The validator reported zero diagnostics and PineTS reported zero warnings.
- On the archived September input, PineTS returned 22,068 chart bars. All 88,272 plot slots across 1m, 10m, 20m, and 60m matched the checker’s Python reference within 0.000001 NQ points.
- The 16 closed-trade ledger matched both the checker’s extended-session and RTH-session Python modes exactly for entry/exit times, direction, prices, and P&L.
- This sample was already used in earlier screening and is not a new holdout.

## Limits

TradingView compilation remains unverified. The source validator is line-based, and PineTS is a separate runtime. Synthetic same-bar tests expose different collision handling: PineTS chooses the target or stop according to the bar path heuristic, while the Python research replay conservatively chooses the stop. Exact historical agreement does not establish future fills, queue priority, or TradingView broker-emulator parity.

## Reproduction note

The current branch does not duplicate the runtime harness. Fetch `research/pine_runtime/` and its matching `nq_1m_supertrend_ride_research.py` from `codex/pine-order-tick-parity-20261222` at the commit above, supply the three user-owned archive members, and run its `check.py`. For an exact source-hash match, point the harness at the Pine file from this branch. Do not add raw archive bars to the repository.
