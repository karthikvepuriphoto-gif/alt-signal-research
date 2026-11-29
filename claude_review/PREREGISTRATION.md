# Pre-registration: independent review, Phase 3 (branch `claude/review`)

Written and committed **before any return of any of these strategies was computed or looked at**. The git commit timestamp of this file is the evidence; the results commit comes later. Anything not described here is reported as *exploratory (not pre-registered)*.

Author: Claude (independent reviewer). Research only: no paper trading, no live trading, no orders.

## Common rules

| item | rule |
|---|---|
| Periods | In-sample (IS) 2012-01-01 → 2018-12-31. Out-of-sample (OOS) 2019-01-01 → last available close. BTC-USD on Yahoo starts 2014-09-17, so BTC IS is 2014-09-17 → 2018-12-31. MSTR has been a BTC proxy only since its first BTC purchase (2020-08-11), so MSTR rows are **OOS-only** and secondary. |
| Benchmark | SPY buy-and-hold (total return, Yahoo adjusted close) for every strategy. Overlays on BTC / MSTR are additionally compared with buy-and-hold of the same asset (the economically relevant comparison for a holder). |
| Lookahead | Signals use data up to the close of day *t*; positions earn returns from the close of *t+1* onward (one full day of lag). Fundamentals are used only once the 10-K **filing date** is ≤ the rebalance date, first-filed values only (no restatements), reusing `value-screen-backtest/pit.py` logic. |
| Costs | Equities and MSTR: 10 bp per side on traded notional (≈5 bp spread/commission + 5 bp slippage). BTC: 15 bp per side. SPY overnight strategy: 2 bp per side (4 bp per round trip, every day). Cash earns 0 (conservative for the overlays). |
| Metrics | CAGR, annualised Sharpe (rf = 0), max drawdown, hit rate (share of months the strategy beats the comparison), annual turnover (one-way traded notional / NAV per year), for strategy and SPY, IS / OOS / full. |
| Inference | Newey–West HAC t-stat on the daily (or monthly) return difference vs the comparison (lags = ⌊4(T/100)^(2/9)⌋). Stationary block bootstrap (mean block 21 trading days, 5,000 resamples) for the Sharpe difference. |
| Primary p-value | One per hypothesis: two-sided p of the **OOS** test named under "primary test". IS must have the same sign to count. |
| Multiple testing | Benjamini–Hochberg (q = 0.05) **and** Bonferroni (α = 0.05) across the 5 primary p-values (H1–H5). For context I also report the q-value when my 5 are pooled with the 310 + 147 earlier hypotheses. |
| Pass | Survives BH, same sign IS and OOS, and meets the economic criterion stated per hypothesis. |

## H1. Gross profitability (Novy-Marx 2013) in the point-in-time S&P 500

- **Rationale.** Gross profits / total assets is the cleanest accounting measure of economic profitability and predicted returns in 1963–2010 (Novy-Marx 2013, JFE). It is not covered by the value screen, which uses P/E, P/FCF, P/B, ROE and growth.
- **Rule.** Universe = point-in-time S&P 500 members on each rebalance date (the survivorship-fixed `SP500_PIT` universe from `value-screen-backtest`), excluding financials (SIC 6000–6799), requiring market cap > $500m and price data. GP = `GrossProfit`, else `Revenues` (any of the three revenue tags) − (`CostOfRevenue` or `CostOfGoodsAndServicesSold` or `CostOfGoodsSold`). A = `Assets` at the same fiscal-year end. Latest first-filed annual values with filing date ≤ rebalance date and period end within 550 days. Rebalance quarterly on the first trading day of Jan/Apr/Jul/Oct. Hold the **top quintile of GP/A, equal-weighted**.
- **Expected.** Positive excess vs SPY of +1 to +3 %/yr, Sharpe ≥ SPY's.
- **Primary test.** OOS mean daily return difference (strategy − SPY), HAC t.
- **Failure.** OOS excess ≤ 0, or not significant after BH, or IS sign opposite. Secondary (reported, not in the family): vs RSP (equal-weight S&P 500, to separate the factor from the equal-weight tilt) and the top-minus-bottom quintile spread.

## H2. Accruals anomaly (Sloan 1996) in the point-in-time S&P 500

- **Rationale.** Earnings made of accruals rather than cash flow persist less and the market over-weights them. Literature says the effect has decayed since ~2000 (Green, Hand & Soliman 2011), so this is a test of persistence. Not covered by any repo.
- **Rule.** Same universe, exclusions and rebalance dates as H1. Accruals = (NetIncomeLoss − NetCashProvidedByUsedInOperatingActivities) / average of total assets at this and the prior fiscal-year end (both first-filed, both filed ≤ rebalance date). Hold the **lowest-accrual quintile, equal-weighted**.
- **Expected.** Small positive excess vs SPY (0 to +2 %/yr); I expect it to **fail** because of post-publication decay and the large-cap universe.
- **Primary test.** OOS mean daily return difference (strategy − SPY), HAC t.
- **Failure.** Same as H1. Secondary: vs RSP, bottom-minus-top quintile spread.

## H3. BTC 200-day trend filter as a drawdown control (also applied to MSTR)

- **Rationale.** Time-series momentum / trend filters cut exposure in long bear markets (Moskowitz, Ooi & Pedersen 2012; Faber 2007). BTC has had three −75 % to −85 % drawdowns. Karthik holds a lot of MSTR (β ≈ 1.5 to BTC), so a rule that reliably sidesteps deep BTC drawdowns would be a risk-management tool. `bitcoin-patterns` H14 tested the 200-*week* MA as a return predictor, not a daily trading rule with costs.
- **Rule.** Signal on day *t*: BTC-USD close > simple average of the last 200 daily closes (calendar days, BTC trades 7 days a week). Hold BTC from the close of *t+1* if the signal is on, cash otherwise. 15 bp per side. MSTR version: the same BTC signal; MSTR position changes at the MSTR close of the first US trading day after *t+1*; 10 bp per side.
- **Expected.** OOS max drawdown at least 30 % smaller (relative) than BTC buy-and-hold and Sharpe higher by ≥ 0.1. CAGR may be lower than buy-and-hold.
- **Primary test.** OOS Sharpe(strategy) − Sharpe(BTC buy-and-hold), block-bootstrap two-sided p.
- **Failure.** Sharpe difference ≤ 0, or not significant after BH, or the drawdown criterion missed.
- **Placebo control (P2).** The same rule with the signal series circularly shifted by a random offset (≥ 180 days), 1,000 draws. The real rule's Sharpe difference must sit in the top 5 % of the placebo distribution.

## H4. BTC volatility targeting (also applied to MSTR)

- **Rationale.** Volatility-managed exposure (Moreira & Muir 2017) raises Sharpe when volatility is persistent but returns are not proportional to it. Evidence for equities is mixed out of sample (Cederburg et al. 2020). BTC's vol clusters strongly. A no-leverage vol cap is a practical sizing rule for a concentrated holder.
- **Rule.** Weight_t = min(1, 50 % / σ̂_t), σ̂_t = standard deviation of the last 30 daily log returns × √365 (BTC) or × √252 (MSTR, own volatility). Computed at close *t*, applied from close *t+1*. Trade only when |target − current weight| > 0.10. Costs as in H3. No leverage, remainder in cash.
- **Expected.** OOS Sharpe higher than buy-and-hold of the same asset by ≥ 0.1 and a smaller max drawdown.
- **Primary test.** OOS Sharpe difference vs BTC buy-and-hold, block-bootstrap two-sided p.
- **Failure.** Sharpe difference ≤ 0 or not significant after BH.

## H5. SPY overnight-only (close-to-open) after costs

- **Rationale.** Most of the US equity premium has been earned overnight (Cliff, Cooper & Gulen 2008; Lou, Polk & Skouras 2019). Never tested in these repos. The question is whether it survives realistic costs.
- **Rule.** Buy SPY at every close, sell at the next open. Opens are dividend/split adjusted with the ratio Adj Close / Close of the prior day. 2 bp per side, i.e. 4 bp every trading day.
- **Expected.** Gross overnight mean > intraday mean (descriptive). **Net of costs I expect the strategy to lose to SPY buy-and-hold** (≈ 10 %/yr of cost drag).
- **Primary test.** OOS mean daily net return difference (strategy − SPY close-to-close), HAC t.
- **Failure (of the trading idea).** Net difference ≤ 0 or not significant.

## Placebo / null controls

- **P1. Moon phase timing (not in the BH family).** Hold SPY during the 15 days centred on each new moon, cash otherwise, 10 bp per side; same metrics and test as H5. Expected: no significant difference from a random 50 % exposure, i.e. HAC p > 0.05 for the difference vs a 50 % SPY / 50 % cash constant mix.
- **P2.** Circularly shifted signals for H3 and H4 (above).
- **P3.** Random quintiles for H1/H2: 500 draws of a random 20 % of the eligible universe on each rebalance date; the real portfolio's OOS excess must be outside the central 90 % of the random distribution to count as informative.

## Things I will not do

No parameter changes after seeing results (200 days, 50 % vol target, quintiles, quarterly rebalance are fixed). No dropping of years. Any extra cut is labelled exploratory.
