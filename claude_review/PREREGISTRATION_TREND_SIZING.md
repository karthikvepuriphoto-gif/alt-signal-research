# Pre-registration: cross-asset trend following and MSTR/BTC volatility sizing (branch `claude/trend-and-sizing`)

Written and committed **before any return below was computed**. Research only, no trading.

Honesty note: the earlier `claude/review` study already showed that a 200-day filter (H3) and a 50 %-vol cap with no leverage (H4) did not raise Sharpe on BTC or MSTR. T2 is a different question (how big a position to hold, at a much lower risk target, judged against a constant position of the *same average size*), but it uses the same assets and period, so it is not fully independent of what I have already seen.

## Common rules
- Data: Yahoo adjusted closes (total return). Cash earns the 13-week T-bill (`^IRX`, daily accrual).
- **Signals use the close of day t; positions change at the close of day t+1.**
- Costs: ETFs 5 bp per side; MSTR 10 bp per side; BTC 15 bp per side, all on traded notional.
- Metrics: CAGR, Sharpe (excess of T-bills), MaxDD, worst month, hit rate vs comparison, turnover; IS / OOS / full.
- Inference: stationary block bootstrap (21-day mean block, 5,000 draws) for Sharpe differences; Newey–West for mean differences.
- Three primary p-values (T1, T2-MSTR, T2-BTC); BH (q = 0.05) and Bonferroni across them; pooled BH with all earlier tests reported.

## T1. Cross-asset trend following (Faber 2007 "10-month rule")
- **Assets (20 % each):** SPY (US stocks), EFA (international stocks), IEF (7–10y Treasuries), GLD (gold), DBC (commodities).
- **Rule:** on the last trading day of each month, each asset is held if its close > its 10-month average of month-end closes, otherwise its 20 % sits in T-bills. Trades on the next day's close.
- **Comparisons:** (a) **primary:** the same 5 assets equal-weight buy-and-hold, rebalanced monthly; (b) 60/40 SPY/IEF rebalanced monthly; (c) SPY.
- **Periods:** sample starts when all five ETFs and 10 months of history exist (≈ 2006-12). IS 2007-01 → 2018-12 (includes 2008); OOS 2019-01 → last close. IS 2012–2018 also shown for consistency with earlier work.
- **Expected:** similar or slightly lower CAGR than buy-and-hold, **Sharpe higher by ≥ 0.15** and **MaxDD at least 1/3 smaller**.
- **Primary test:** OOS Sharpe(T1) − Sharpe(equal-weight buy-and-hold), bootstrap p.
- **Pass:** BH q < 0.05 and IS same sign and the MaxDD criterion met OOS.
- **Placebo:** each asset's in/out signal circularly shifted by a random 12–120 months (1,000 draws). T1 must beat the 95th percentile.

## T2. Volatility-based position sizing for MSTR (primary) and BTC
- **Rule (vol target):** weight_t = min(1, 20 % / σ̂_t), σ̂_t = standard deviation of the last 30 daily log returns, annualised (√252 for MSTR, √365 for BTC). The rest is in T-bills. Trade only when the weight changes by more than 0.05.
- **Primary comparison:** a **constant weight equal to the vol-target strategy's average weight over the same period** (rebalanced monthly back to that weight). This isolates *timing the size by volatility* from *simply holding less*. Note: using the full-period average weight is a mild look-ahead that **favours the constant benchmark's choice of size**, not the strategy, so it is conservative for T2.
- **Also reported:** 100 % buy-and-hold, and the BTC 200-day filter (H3 rule) applied to the same asset.
- **Periods:** MSTR from 2020-08-11 (first BTC purchase), OOS-only. BTC: IS 2014-10 → 2018, OOS 2019+.
- **Expected:** Sharpe higher than the matched constant weight by ≥ 0.1, smaller MaxDD and worst month.
- **Primary tests:** OOS Sharpe(vol target) − Sharpe(matched constant), bootstrap p, separately for MSTR and BTC.
- **Placebo:** the weight series circularly shifted by a random 60–500 trading days (1,000 draws). Must beat the 95th percentile.
- **Secondary (exploratory):** EWMA volatility (λ = 0.94) instead of 30-day.

## Fixed in advance
10-month window, 20 % equal weights, 20 % vol target, 30-day window, 0.05 band, costs and periods. No changes after results.
