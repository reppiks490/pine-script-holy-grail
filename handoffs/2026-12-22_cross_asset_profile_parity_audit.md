# Cross-asset profile parity audit (2026-12-22)

## What generated the 1,024 cells

`multimarket_atr_r_screen.py` imports `CORE` from `recorded_ablation_sweep.py` (source lines 12–46), then the screen explicitly overrides exit mode to ATR-Based with baseline TP1=0.75 ATR, TP2=2.25 ATR, SL=1.5 ATR (`multimarket_atr_r_screen.py` lines 353–364). It tests 8 assets × 8 timeframes × 4 TP1 multipliers × 4 stop multipliers = 1,024 cells. One contract means TP1 closes the whole position; TP2 is unused. Each bracket candidate replays the frozen baseline entry schedule, so it is not fully endogenous.

Despite the JSON metadata label “Current Evolved standard OHLC core,” its `profile_settings` are the recorded-ablation overrides, not current Pine/`Inputs()` defaults. The source currently describes the profile as a recorded-ablation override.

## Material setting differences from current Pine/Inputs defaults

| Setting | Screen profile | Pine/Inputs default | Effect |
|---|---:|---:|---|
| `conf_min_votes` | 5 | 6 | Active, changes the entry gate threshold. |
| `use_session_bias` | false | true | Active soft directional score modifier; uses overnight/IB context. |
| `rate_atr_len` | 6 | 14 | Active SuperTrend ATR length. |
| `rate_adx_smooth` | 10 | 14 | Active regime / vote inputs. |
| `rate_atr_slow` | 35 | 30 | Active volatility-ratio regime input. |
| `use_cycle` | false | true | Active confluence score modifier. |
| `use_mp` | false | true | Active market-profile score and Kalman CFV input. |
| `use_pe`, `use_cc` | false / false | true / true | Active vote inputs and active-vote count. |
| `use_adaptive_kf_r` | false | true | Active Kalman measurement-noise behavior. |
| `tpsl_mode` | ATR-Based | Fixed Points | Major exit-model change. Screen baseline is 0.75 ATR TP1 / 1.5 ATR SL; default is 15 / 80 points. |
| `fomc_window` | 12:45–15:30 | 13:45–15:00 | Active on listed FOMC dates. |
| `use_real_ohlc` | false | true | Inert here: Evolved + explicit Standard source dispatches to standard OHLC either way. |
| `tp1_pts` / `tp2_pts` | 13 / 39 | 15 / 45 | Inert while ATR-Based is selected; TP2 is also unused at one contract. |
| ATR multipliers | .75 / 2.25 / 1.5 | 3 / 6 / 4.5 | Active only because screen changed to ATR-Based. TP2 multiplier is unused at one contract. |

The screen and defaults match on one contract, Standard source, Evolved mode, 240-minute entry spacing, session/entry window, cooldown, TIDE off, 3-bar arm window and chase guard, default 15/30/60/240/D HTFs, 3-of-5 HTF bias, LTF check on, LTF veto off, LTF arrays on, trail-tighten on at .35/.55, room/volatility/flow gates off, and adaptive threshold off.

## LTF and execution parity notes

- At 10m the screen uses 1m source bars, so it can construct 2m/5m LTF context. Pine’s `f_ltf_combined()` returns `[1]` values and the 10m arrays select their last available element; Python’s `ContextTrack.at(close_ts, offset=1)` appears intended to select the same previous completed source bar.
- `MultiTimeframeContext.at(..., use_ltf_arrays=...)` accepts but does not use the toggle. Thus an LTF-array on/off ablation in Python is not a real toggle test, even though the screen’s `true` profile has data. Inputs also define `ltf_intrabar="first"`, but that field is not referenced in the replay. Verify/clarify this before relying on LTF-toggle comparisons.
- On 20m+ source files, 2m/5m context is unavailable; 15m and 30m HTFs also cannot be reconstructed from a 20m base. Those comparisons do not represent the same Pine context. This is stated in the cross-asset handoff and is material to its 20m+ results.
- Pine header uses $2.00/contract commission and omits slippage (0 default); the screen uses $2.50 per side plus 2 ticks per side. Pine `bar_magnifier` is not enabled in the source header (comment recommends enabling in Properties), while the screen passed `bar_magnifier=True`. Pine initial capital is $500,000 versus the screen’s $100,000. These are separate execution/reporting differences.

## Current-default 10m replay sanity check

I ran `Inputs()` defaults through the current Python PULSE emulator on the report’s 1m Standard OHLC exports, resampled to 10m, using Pine header commission ($2 per side), zero slippage, $500,000 initial capital, and no Bar Magnifier. All three sources span only 2026-08-30 through 2026-09-22 (~23 days); this is a short sanity check, not annual evidence. Same fixed 15/45/80 point inputs are applied to ES and YM, so those rows are not asset-calibrated.

| Asset | 10m bars | trades | win rate | net USD | PF | max DD USD | Last 30% trades |
|---|---:|---:|---:|---:|---:|---:|---:|
| NQ | 2,205 | 2 | 100% | 592 | — | 0 | 1 |
| ES | 2,205 | 2 | 50% | 292 | 1.64 | 454 | 0 |
| YM | 2,205 | 4 | 75% | -191 | 0.53 | 404 | 1 |

The last-30% window is about two weeks, so these win rates have very wide uncertainty and cannot validate a trade-count target. This replay checks config/evaluator behavior; it does not certify exact TradingView parity or current-market performance.
