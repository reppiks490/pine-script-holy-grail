# UltraQA report · first execution checkpoint

The eight checks below apply to the initial compact preset and the supporting harness. **The strategy fails its performance gate.** A working order model does not turn a loss into an edge.

| Check | Evidence and result |
|---|---|
| Q1 · Regression | A clean index checkout passed 71 root Python tests and three market source tests. |
| Q2 · Corrupt input | Reordered and duplicate timestamps, a mismatched extracted file and off-tick print prices failed closed in synthetic tests. |
| Q3 · Time alignment | The last completed 10m, 20m and 60m observations change at their boundary. Replacing an unfinished future value kept the earlier mapping unchanged. Four long ledgers matched prefix filtering. |
| Q4 · Fill ordering | Tests cover gaps, relative stops, trade-through and collisions. Ordered transactions placed the target first in seven of ten collisions on [August 24](2026-12-22_tick_execution_audit.md). The Python bar model always charges a stop in a tie. The local Pine runtime can choose either path. |
| Q5 · Weeks | Calendar fixtures retain quiet weeks and flag shortened periods. [The long comparison](2026-12-22_long_baseline.md) also reports coverage. |
| Q6 · Repeatability | Both baseline runs, the tick report and the three export hashes were checked. The 18 prepared price files matched [their recorded hashes](../research/market_sources/outputs.json). Changing the Pine stop rounding and adding a November cutoff changed only the Pine digest in the [local runtime summary](../research/pine_runtime/summary.json). |
| Q7 · Scale and cost | Two contracts evaluated separately, 323 positions each at each of two costs, negative net in all four cases. Across the two short feeds, the local Pine runtime agreed on 22 trades and four trend series using matched histories. |
| Q8 · Transfer | Staged checkout passed the tests with no unresolved relative links in the updated documents. Data, package caches, full captions and tool state remain outside public history. |

## Corrections

Reconciled price file names with actual archive members, measured drawdown against the running peak at the time of loss and made the simulation margin explicit. Incorporated the other workshop branch's tick tolerance and 13:00 ET November 27 cutoff. NQ and ES both printed through 13:14 ET that date. The cutoff is a risk decision.

## Limitations

The script has not passed native TradingView compilation or real broker verification. The provisional portfolio remains unsuitable for live trading. The [search protocol](../docs/superpowers/specs/2026-12-22-intraday-search.md) defines a separate research stage.
