# Low accruals in a point-in-time mid-cap universe: the lead does not survive

**Branch:** `alt-signal-research` → `claude/accruals-pit-midcap` · 2026-11-29 · Research only, no paper or live trading.
Pre-registration: [`claude_review/PREREGISTRATION_PIT_MIDCAP.md`](claude_review/PREREGISTRATION_PIT_MIDCAP.md), committed before any result. Code: [`claude_review/pit_midcap.py`](claude_review/pit_midcap.py).

## Verdict

**G1 fails.** Once the universe is built as it stood at each date, the low-accrual edge in mid-caps mostly disappears.
- **In sample:** +0.1 %/yr. **Out of sample:** +3.1 %/yr, t 1.0, p 0.32.
- The +7.7 %/yr seen in today's S&P 400 names (F5) was mostly a product of picking stocks that survived into today's index.
- **Recommendation: do not start the forward tracking test.** The pre-registered condition for it (G1 passing) was not met.

## What I built

- **Universe.** At each July from 2012 to 2026: every SEC filer ranked 501st–1,000th by public float, as reported on its 10-K. This includes firms that later went bust, were acquired or delisted.
  - 1,670 different firms passed through the band.
  - Financials were excluded, and only firms with accrual data from SEC XBRL frames were kept.
- **Portfolio.** The lowest-accrual 20 % of priced band firms, equal weight, held July→June. It is compared with all priced band firms, equal weight. Costs are 10 bp per side, with 25 bp also reported.

## Results

| version | period | low-accrual CAGR | band EW CAGR | excess vs band | t | p | excess at 25 bp | vs SPY |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **As pre-registered** | IS (2012-07→2018) | 13.0 % | 13.2 % | +0.2 %/yr | 0.08 | 0.94 | +0.1 % | +1.6 %/yr |
| | OOS (2019→) | 24.3 % | 15.9 % | +9.7 %/yr | 1.51 | 0.13 | +9.6 % | +10.3 %/yr (t 1.1) |
| **Data fix: drop sub-$1 prices** | IS | 13.0 % | 13.3 % | +0.1 %/yr | 0.05 | 0.96 | +0.0 % | +1.6 %/yr |
| | OOS | 16.3 % | 13.6 % | **+3.1 %/yr** | **1.00** | **0.32** | +3.0 % | +1.6 %/yr (t 0.3) |

**Why there is a "data fix" row.** The as-registered run is inflated by one bad data point. One 2025 holding (ticker ZPTA) mapped to a sub-penny Yahoo series that went from $0.02 to $1.58, a +6,350 % "return". That one stock lifted the whole 2025 cohort's mean from +34 % to +125 %. A mid-cap by public float cannot trade at $0.02, so this is a ticker mismatch, not a real holding. The fix drops any name priced under $1 on the formation date. That filter was not pre-registered, but **both versions fail the pre-registered test** (p 0.13 and p 0.32), so the conclusion does not depend on it.

Other measures (data-fix version, OOS): Sharpe 0.72 vs 0.68 for the band and 0.87 for SPY; MaxDD −42 % vs −40 %; the strategy beat the band in 50 % of months; turnover 0.73× a year. The random-basket placebo puts it at the 98th percentile, but its absolute size is small and IS is zero.

## Survivorship: measured, and it cuts against the lead

- **Low-accrual firms are the ones most often missing.** Share of band firms I could price, by formation year ([`pit_midcap_coverage.csv`](claude_review/results/pit_midcap_coverage.csv)):

  | formation | low-accrual quintile | rest of band |
  |---|---:|---:|
  | 2012 | 37 % | 57 % |
  | 2016 | 40 % | 62 % |
  | 2020 | 63 % | 82 % |
  | 2024 | 91 % | 91 % |

  Low-accrual mid-caps more often lack a current ticker (delisted, acquired or renamed). So any "today's index" universe over-represents the low-accrual firms that *did* survive.
- **Break-even (data-fix version, OOS cohorts).** The edge falls to zero if the unpriced low-accrual firms returned **−2.5 % a year**. It is −8.5 %/yr if they lost 50 %. The pre-registered bar required the edge to survive anything better than −50 %. **Fails by a wide margin.**

![pit midcap](claude_review/charts/pit_midcap_minpx1.png)

## Where this leaves the low-accruals lead

| test | universe | excess | verdict |
|---|---|---:|---|
| H2 | PIT S&P 500 (survivorship-fixed, 72–98 % coverage) | +5.1 %/yr vs RSP OOS (t 2.5, found after the pre-registered test) | lead |
| F5 | Today's S&P 400 names | +7.7 %/yr vs own universe OOS (q 0.0502) | near-miss |
| **G1** | **Point-in-time mid-cap band from SEC filings** | **+3.1 %/yr OOS (t 1.0), IS +0.1 %** | **fails** |

The more carefully the universe is built, the smaller the effect gets. That is the classic signature of a backtest artefact rather than an edge. My read: there may be a small large-cap version (H2), but **nothing here is strong enough to justify a forward watch or money**. I would close this lead.

## If you still want to keep an eye on it (optional, no money)
A zero-cost check would be to re-run `factors.py` and `pit_midcap.py` once a year (each July, after 10-K season) with the rules frozen, and only revisit if the cumulative out-of-sample edge vs the band since July 2026 exceeds +3 %/yr with t > 2. I am not setting this up unless you ask.

## Data notes
SEC XBRL frames carry the latest-filed value (restatements leak in slightly). Prices are Yahoo adjusted closes under each firm's current ticker. Raw SEC frames (109 MB) and prices (22 MB) are not committed; `pit_midcap.py` re-downloads them.
