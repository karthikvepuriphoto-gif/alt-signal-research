# claude_review

Independent review of all six research repos plus five new pre-registered tests. Start with [`../RESEARCH_REPORT.md`](../RESEARCH_REPORT.md).

- `PREREGISTRATION.md`: hypotheses H1–H5 and placebos P1–P3, committed before any result.
- `lib_stats.py`: metrics, Newey–West t, stationary block bootstrap, BH / Bonferroni.
- `factors.py`: H1 gross profitability, H2 accruals, P3 random-quintile placebo (uses value-screen-backtest's point-in-time pipeline).
- `overlays.py`: H3 BTC 200-day trend, H4 vol targeting (BTC and MSTR), H5 SPY overnight, P1 moon placebo, P2 shifted-signal placebo.
- `audit_enso.py`: re-tests the ENSO survivors with HAC and an episode-preserving permutation.
- `primary_tests.py`: the 5 primary p-values with BH, Bonferroni and pooled BH.
- `AUDIT_NOTES.md`: reproduction log.

Research only. No paper or live trading.
