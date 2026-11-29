# Pre-registration: follow-up on the low-accruals lead (branch `claude/accruals-followup`)

Written and committed **before any of the returns below were computed**. Context: in Phase 3 (`claude/review`) the low-accrual quintile (H2) failed its pre-registered test vs SPY (OOS +2.9 %/yr, p 0.30) but beat equal-weight RSP by +5.1 %/yr OOS (t 2.5) and beat all 500 random-quintile placebos. That RSP result was *found after* the pre-registered test, so it is a lead, not evidence.

**Honest limit stated up front.** F1–F4 re-use the same stocks and the same 2012–2026 period that produced the lead, so they can tell us *what the effect is* (sector bet? beta? timing?), not *whether it is real*. Only **F5** uses a cross-section the lead has never touched (mid-caps). A trader should weight F5 most.

## Common rules (same as Phase 3 unless stated)
- Accruals = (NetIncomeLoss − CFO) / average total assets (this and prior fiscal-year end), first-filed 10-K values, usable only once the filing date ≤ rebalance date, period end within 550 days.
- Eligible: market cap > $500m, price available, non-financial (SIC outside 6000–6799).
- Equal weight, buy-and-hold within the rebalance period, delisted names held at last price; **10 bp per side**; robustness at **25 bp per side** reported for every strategy.
- IS 2012–2018, OOS 2019 → last close. Newey–West t on daily return differences; random-portfolio placebos as in Phase 3.
- Five primary OOS p-values (F1–F5), BH (q = 0.05) and Bonferroni, also pooled with the 462 earlier p-values.
- **Pass** = survives BH, IS same sign, OOS effect > 0, and OOS effect still > 0 at 25 bp/side.

## F1. Sector-neutral low accruals (PIT S&P 500)
- **Why a trader cares:** low accruals = high cash conversion, which could just be a tilt to tech/asset-light sectors that happened to win. If the edge is a sector bet, it is not an accruals edge.
- **Rule:** quarterly; within each SIC sector group (engine's `sic_sector`) with ≥ 5 eligible names, take the lowest-accrual 20 %; pool and equal-weight.
- **Primary test:** OOS mean daily return vs RSP. **Expected:** positive but smaller than unconstrained H2 (≈ +2 to +4 %/yr).

## F2. SPY-beta-hedged low accruals (PIT S&P 500)
- **Why:** a trader can hedge market risk with SPY. Is there alpha after removing beta to the benchmark Karthik actually cares about?
- **Rule:** long the H2 portfolio (quarterly low-accrual quintile), short β̂·SPY. β̂ = OLS beta of the portfolio's daily returns on SPY over the previous 252 trading days, re-estimated at each month-end, applied from the next day; 2 bp per side on hedge changes; short-sale proceeds earn nothing (conservative).
- **Primary test:** OOS mean daily hedged return > 0. **Expected:** +1 to +3 %/yr.

## F3. Low accruals + momentum combo (PIT S&P 500)
- **Why:** accruals and price momentum are close to uncorrelated in the literature, and momentum filters out "cheap for a reason" names.
- **Rule:** quarterly; score = average of the percentile rank of −accruals and the percentile rank of 12-1 month momentum (price 21 trading days ago / price 252 trading days ago − 1); hold the top 20 % by score.
- **Primary test:** OOS mean daily return vs RSP. **Expected:** ≥ H2's +5 %/yr vs RSP, with lower drawdown.

## F4. Monthly rebalance (PIT S&P 500)
- **Why:** 10-Ks arrive all year; quarterly rebalancing waits up to 3 months to act on new filings. Faster could capture more, at higher cost.
- **Rule:** H2 rule, rebalanced on the first trading day of every month.
- **Primary test:** OOS mean daily return vs RSP. **Expected:** similar to or slightly above quarterly before costs; turnover roughly 2× higher.

## F5. Fresh-sample replication in mid-caps (current S&P 400 names)
- **Why:** this is the only genuinely new evidence available. If the effect is real it should show up in a cross-section the lead was not found in.
- **Rule:** universe on each date = names in today's S&P 400 list (`universe.csv` minus S&P 500 point-in-time members on that date), same eligibility; quarterly lowest-accrual quintile, equal weight.
- **Benchmark:** equal-weight portfolio of *all* eligible names in the same universe, same rebalance and costs. (The universe is today's constituents, so it is survivorship-biased; comparing against the same biased universe cancels most of that bias. SPY and the S&P 400 ETF MDY are reported for context.)
- **Primary test:** OOS mean daily return vs the universe EW portfolio. **Expected:** +2 to +4 %/yr. **Placebo:** 300 random quintiles from the same universe.

## Descriptive (not tested)
- Sector weights of the H2 portfolio over time vs the eligible universe.
- Return by holding month after formation (months 1–3 vs 4–6 vs 7–12, using a 12-month hold with annual formation) to see how fast the signal decays.

## Not allowed
No changes to quintile size, cost levels, periods, or definitions after results are seen. Anything else is labelled exploratory.
