# Audit working notes (claude/review)

Reproduction environment: fresh cloud container, Python 3.13, pandas 3.0.5, yfinance (latest), data re-downloaded 2026-11-29 unless the repo commits it.

| repo / branch | reproduction | result |
|---|---|---|
| alt-signal-research `enso-weather` / `main` | `enso_backtest.py 1 0.5` on committed data | all 184 ENSO + 18 hurricane rows identical (max abs t difference 0.0000) |
| alt-signal-research `calendar-anomalies` | `calendar_anomalies.py` on committed data | all 22 rows identical |
| lanina-energy-watch | `backtest.py` with freshly downloaded prices | U1 OOS(2016+) Sharpe 0.263 (repo 0.264), H1 numbers match to 3 dp; 1 extra month |
| bitcoin-risk-review | `scripts/mstr_btc_beta.py` | 1Y β 1.56 (repo 1.53), 2Y 1.50 (1.46), 5Y 1.34 (1.32); window moved by 5 weeks |
| bitcoin-patterns | `scripts/run_analysis.py` | **crashes** (NameError `nxt`, then `end_search`). After a 2-line patch it runs but gives 46.1 months to peak for cycle 3 and a different H14, i.e. the committed script is not the one that produced the README. An independent recomputation of the halving table matches the README exactly. |
| megacap-earnings-drops | `analyze.py` re-downloaded | ≤-8%: n 293 (292), 12m mean vs SPY +17.4% (+17.5%), median +4.7% (+5.0%), beat 56.7% (56.8%) |
| value-screen-backtest | full pipeline re-run (prices, SEC XBRL, baseline) | see RESEARCH_REPORT.md |
