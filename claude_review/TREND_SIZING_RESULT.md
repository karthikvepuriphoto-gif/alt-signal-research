# Cross-asset trend following (T1) and MSTR/BTC volatility sizing (T2): results

Branch `claude/trend-and-sizing`. Pre-registration: [`PREREGISTRATION_TREND_SIZING.md`](PREREGISTRATION_TREND_SIZING.md), committed before any return was computed. Code: [`trend_sizing.py`](trend_sizing.py). Data: Yahoo adjusted closes up to 2026-11-27 (BTC 2026-11-28), committed as `data/trend_sizing_prices.csv` (1 MB). Research only.

## Trader takeaway

1. **Trend following is crash insurance, not a better engine.** Moving each of stocks, international stocks, Treasuries, gold and commodities to T-bills when it is below its 10-month average cut the worst drawdown by about two thirds, in 2008 *and* out of sample (2019+: −7 % vs −19 % for holding all five). But since 2019 it earned 8.1 %/yr against 11.2 %/yr for just holding the same five, and its Sharpe ratio was no better (0.73 vs 0.78). The pre-registered test (Sharpe) **fails**. What you buy is a smoother ride; you pay roughly 3 %/yr in a market that keeps going up.
2. **For MSTR, the size of the position is what controls the pain; timing the size by volatility adds nothing.** A rule that scales MSTR down when it gets jumpy (target 20 % annual volatility) held on average 26 % MSTR. Simply holding a *constant* 26 % MSTR and the rest in T-bills gave the same Sharpe (0.76 vs 0.74), the same worst drawdown (−40 % vs −39 %), a slightly better CAGR (21 % vs 19 %) and far less trading. Same for BTC (Sharpe 0.84 constant vs 0.82 rule). Both tests **fail**.
3. **The practical lever for a big MSTR holder is how much you hold.** 100 % MSTR since its first bitcoin purchase (2020-08-11) had a −89 % peak-to-trough fall and a −45 % worst month; at a steady ~26 % the same period's worst fall was −40 % and worst month −12 %. Nothing we tested made the return per unit of risk better than plain buy-and-hold, it only changed how much risk was taken.

None of the three primary tests is close to significant, so there is **nothing new to paper-trade**.

## Primary tests (out of sample)

| test | strategy | comparison | Sharpe | comparison Sharpe | difference | bootstrap p | BH q (3 tests) | pooled BH q (471) | placebo pctile | pass |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 10-month trend, 5 assets | same 5 assets, equal-weight buy-and-hold | 0.73 | 0.78 | −0.06 | 0.80 | 0.91 | 0.97 | 62nd | **no** |
| T2-MSTR | MSTR vol-target 20 % | constant 26 % MSTR | 0.74 | 0.76 | −0.02 | 0.91 | 0.91 | 0.98 | 73rd | **no** |
| T2-BTC | BTC vol-target 20 % | constant 42 % BTC | 0.82 | 0.84 | −0.02 | 0.88 | 0.91 | 0.98 | 58th | **no** |

Sharpe is in excess of T-bills. OOS = 2019-01-01 → last close (MSTR: 2020-08-11 → last close). Bonferroni p = 1.0 for all three. The pooled BH adds these 3 to the 468 earlier tests (repo hypotheses, value-screen hypotheses, H1–H5, F1–F5, G1). In-sample, T1 (+0.12) and T2-BTC (+0.29) had a positive Sharpe difference, but neither was significant (p 0.60 and 0.33) and both turned negative out of sample.

## T1 detail: cross-asset trend

| period | strategy | CAGR | Sharpe | MaxDD | worst month | traded / yr |
|---|---|---|---|---|---|---|
| IS 2007–2018 | **Trend** | 3.8 % | 0.43 | **−13 %** | −5.1 % | 189 % |
| | EW buy-and-hold | 3.8 % | 0.31 | −35 % | −15.9 % | 42 % |
| | 60/40 SPY/IEF | 6.6 % | 0.58 | −32 % | −10.3 % | 33 % |
| | SPY | 7.0 % | 0.40 | −55 % | −16.5 % | – |
| IS 2012–2018 | **Trend** | 1.3 % | 0.17 | −9 % | −5.1 % | 197 % |
| | EW buy-and-hold | 2.0 % | 0.23 | −20 % | −6.4 % | 28 % |
| | 60/40 | 8.4 % | 1.10 | −11 % | −4.3 % | 19 % |
| | SPY | 12.6 % | 0.95 | −19 % | −8.8 % | – |
| OOS 2019+ | **Trend** | 8.1 % | 0.73 | **−7 %** | −4.3 % | 204 % |
| | EW buy-and-hold | 11.2 % | 0.78 | −19 % | −8.0 % | 32 % |
| | 60/40 | 10.2 % | 0.66 | −21 % | −7.4 % | 24 % |
| | SPY | 16.1 % | 0.73 | −34 % | −12.5 % | – |

"Traded / yr" is risky-asset notional bought plus sold per year as a share of the portfolio (includes the monthly rebalance). Costs 5 bp per side. Monthly hit rate of trend vs EW buy-and-hold: 49 % IS, 32 % OOS.

- **Drawdown criterion met, Sharpe criterion not.** The pre-registered pass needed both, plus BH q < 0.05.
- **The drawdown protection is not just "holding less".** Over the whole sample the rule was invested in each asset 56–79 % of months. Under the placebo (each asset's in/out signal shifted by a random 12–120 months, which keeps how often each asset is held but scrambles *when*), the median OOS MaxDD was −15 %, and **none of 1,000 placebos had a drawdown as small as the real −7 %**. The Sharpe of the real rule, however, sat at the 62nd percentile of the placebos (95th percentile needed). So the timing really does dodge the big falls (2008, and 2022 when stocks and bonds fell together while commodities rose), but it gives back that benefit in lag and whipsaw in between. This drawdown observation was not a pre-registered test.
- In 2012–2018 (no crash) trend made 1.3 %/yr and lost to everything; 60/40 had the best Sharpe in both IS windows. Over 2019+ 60/40 was worse than trend on Sharpe (0.66 vs 0.73, p 0.85) and drawdown.

![T1](charts/trend_t1.png)

## T2 detail: volatility sizing

| asset, period | strategy | CAGR | Sharpe | MaxDD | worst month | traded / yr |
|---|---|---|---|---|---|---|
| MSTR 2020-08-11+ | **Vol-target 20 % (avg weight 26 %)** | 18.9 % | 0.74 | −39 % | −14.4 % | 136 % |
| | Constant 26 % | 21.1 % | 0.76 | −40 % | −12.0 % | low |
| | 100 % buy-and-hold | 33.1 % | 0.73 | −89 % | −45.4 % | – |
| | 200-day filter on MSTR's own price (secondary) | 68.0 % | 1.03 | −72 % | −37.5 % | 413 % |
| | 200-day filter on BTC's price (earlier H3m) | 41.6 % | 0.80 | −79 % | −37.5 % | 826 % |
| BTC IS 2014-10 → 2018 | **Vol-target 20 % (avg 39 %)** | 38.2 % | 1.39 | −39 % | −22.7 % | 355 % |
| | Constant 39 % | 34.2 % | 1.11 | −47 % | −14.2 % | low |
| | 100 % buy-and-hold | 71.0 % | 1.08 | −83 % | −36.4 % | – |
| BTC OOS 2019+ | **Vol-target 20 % (avg 42 %)** | 21.5 % | 0.82 | −40 % | −13.9 % | 309 % |
| | Constant 42 % | 23.2 % | 0.84 | −41 % | −15.9 % | low |
| | 100 % buy-and-hold | 41.8 % | 0.84 | −77 % | −37.8 % | – |
| | 200-day filter (H3) | 33.5 % | 0.81 | −54 % | −29.3 % | 784 % |

Costs: MSTR 10 bp, BTC 15 bp per side. The vol-target weight ranged from 8 % to 90 % for MSTR. The "constant" comparison uses the rule's full-period average weight, which is a mild look-ahead in the constant position's favour (disclosed in the pre-registration); it cannot explain a difference of this size because the vol-target rule never beat it.

- **The vol-target rule's lower drawdown versus 100 % MSTR/BTC comes entirely from holding ~¼–½ of the position, not from the timing.** Matched against a constant of the same average size, Sharpe, MaxDD and worst month are within noise, and the placebo (weights shifted 60–500 days) put the real rule at the 73rd (MSTR) and 58th (BTC) percentile.
- **EWMA volatility (exploratory)** was slightly worse: MSTR Sharpe diff −0.04, BTC OOS −0.09.
- **The MSTR own-price 200-day filter** (Sharpe 1.03 vs 0.73 buy-and-hold, p 0.26) is the best number in the table, but it is a secondary comparison, it is not significant, it is one 6-year path of one stock, it was worse than buy-and-hold on drawdown in absolute terms (−72 %), and the same rule on BTC failed both here and in the earlier H3 test. I do not treat it as a lead. If you want to pursue it, it would need its own pre-registration and a test on other high-volatility stocks, not more MSTR history.

![T2](charts/sizing_t2.png)

## Caveats

- One-day signal lag, Yahoo adjusted closes, flat costs; no taxes. T-bill income on cash is included for every strategy. Selling for trend or sizing rules in a taxable account would create realized gains that these numbers ignore, which matters for a large, low-basis MSTR position.
- BTC trades 7 days a week and MSTR 5, so they use √365 and √252 annualisation respectively.
- The 2008 crash is in-sample for T1; without it (2012–2018) trend was the worst strategy. The OOS window contains one real cross-asset bear market (2022).
- Results files: `results/trend_sizing.csv` (all rows), `results/trend_sizing_primary.csv`, `results/trend_sizing_extra.json` (placebos, average weights).
