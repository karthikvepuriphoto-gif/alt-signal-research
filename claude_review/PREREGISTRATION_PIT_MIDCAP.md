# Pre-registration: point-in-time mid-cap test of low accruals (branch `claude/accruals-pit-midcap`)

Written and committed **before any return below was computed**. Context: in `claude/accruals-followup`, F5 (low-accrual quintile in *today's* S&P 400 names) beat its own universe by +7.7 %/yr OOS (q = 0.0502). The worry: firms with cash-backed earnings were more likely to survive into today's index, which would manufacture part of that result.

## Data problem, stated honestly
There is no free point-in-time S&P 400 membership list, and Yahoo has no prices for most delisted stocks. So I define the universe **from SEC filings alone, as of each date**, which includes firms that later died or were acquired, and then measure exactly how many of them I can price.

## Universe (G-universe)
- **Formation dates:** first trading day of July, 2012 … 2026 (annual; holding period July→June).
- **Size:** `dei:EntityPublicFloat` from SEC XBRL frames (reported on every 10-K cover, so it exists for firms that later disappear). For each firm use the latest frame with period end ≤ formation date − 120 days.
- **Mid-cap band:** firms ranked **501st to 1,000th** by public float among all SEC filers with a float value on that date (rank-based, so no inflation adjustment). Roughly the S&P 400 size range.
- **Exclusions:** financials (SEC SIC 6000–6799) and firms without accrual data.
- **Accruals:** (NetIncomeLoss − NetCashProvidedByUsedInOperatingActivities) / average of Assets at this and the prior fiscal-year end, from SEC XBRL **frames** (calendar-aligned annual and year-end instant values). Use a fiscal year only if its period end ≤ formation date − 120 days. Caveat: frames carry the latest-filed value, so restatements leak in (small for these items).
- **Prices:** Yahoo adjusted close under the firm's *current* ticker from SEC's ticker map. Firms with no current ticker or no Yahoo history are **unpriced**; that is the survivorship gap, and it is measured, not hidden.

## G1 (primary)
- **Rule:** at each July formation, hold the lowest-accrual 20 % of priced band firms, equal weight, until next July. A name whose price stops is held at its last price (cash). 10 bp per side; 25 bp reported.
- **Benchmark:** equal-weight of all priced band firms (same rules and costs).
- **Primary test:** OOS (2019-01-01 → last close) mean daily return difference, Newey–West t.
- **Expected:** +2 to +5 %/yr (smaller than F5's +7.7 %, because part of F5 should be survivorship).
- **Pass:** p < 0.05 (single primary test; pooled BH reported too), IS same sign, OOS > 0 at 25 bp, **and** the survivorship bound below is passed.

## Survivorship bound (part of the pass rule)
- Report the **priced share** of band firms for the low-accrual quintile vs the rest, by formation year.
- **Break-even loss:** the yearly return that the *unpriced* low-accrual firms would have had to earn (with unpriced firms in the rest of the band assumed to earn the band average) for the OOS edge to fall to zero. **Pass requires a break-even loss worse than −50 % per year**, i.e. the edge survives unless the missing low-accrual firms were close to wipe-outs.

## Placebo
300 random 20 % baskets from the same priced band; G1 must sit above the 95th percentile.

## If G1 passes: frozen rule for a no-money forward watch
Written in the report, with the exact rule, the date of the first formation, what gets recorded each quarter, and the stop / go criteria, fixed in advance. No trading.
