# Independent review and extension: research report

**Branch:** `alt-signal-research` → `claude/review` · **Date:** 2026-11-29 · **Author:** Claude (independent reviewer) for Karthik Vepuri
**Research only. No paper or live trading, no orders.** Everything here can be re-run from the scripts in `claude_review/`.

## Bottom line

1. **All six repos reproduce.** ENSO and calendar results match to the last digit; the value screen, La Niña watcher, MSTR beta and mega-cap drop numbers match within the drift you expect from five more weeks of data. One repo (`bitcoin-patterns`) has a committed script that crashes and, once patched, is not the code that produced its README, but the README's halving table is correct when recomputed independently.
2. **No serious lookahead bug was found.** The most consequential problems are selection biases the authors already partly flag: the mega-cap drop universe is picked with hindsight (half the average edge comes from NFLX/TSLA/NVDA-type names that were not mega-caps when they dropped), and the alt-signal stock universe is today's S&P 900.
3. **None of my 5 pre-registered hypotheses passes.** Gross profitability lost to SPY out of sample, the BTC trend filter and BTC/MSTR volatility targeting did not raise Sharpe, and SPY overnight-only was destroyed by costs, as predicted. The moon-phase placebo came out null, as it should.
4. **Paper-trading candidates: none qualify.** The closest thing to a signal is the **low-accruals quintile** (H2). It failed its pre-registered test against SPY (+2.9 %/yr OOS, p = 0.30) but beat equal-weight RSP by +5.1 %/yr OOS (t = 2.5) and beat all 500 random-quintile placebo portfolios. That deserves a fresh pre-registered replication, not money.

---

## 1. Audit

Reproduction was done in a fresh container with freshly downloaded data (Yahoo, SEC EDGAR XBRL) wherever the repo does not commit its data. Details: [`claude_review/AUDIT_NOTES.md`](claude_review/AUDIT_NOTES.md).

### 1.1 value-screen-backtest

All nine branches share the same engine (`engine.py`, `pit.py`). The `hyp-*` branches differ only in which slice of the 147-test pool their README shows.

| branch | question · method · data · result |
|---|---|
| `main` | Phase-3 summary. Bottom line: with point-in-time S&P 500 the screen makes 13.2 % CAGR vs SPY 14.8 %. None of 147 hypotheses survives BH or Bonferroni. No paper-trading candidate. |
| `survivorship-fix` | Rebuilds the universe from point-in-time S&P 500 membership (fja05680) with delisted names from yfinance and SEC CIKs. The biased S&P 900 run showed 16.0 %; the fixed one 13.2 %. |
| `hyp-segments` | Sector, size, score, metric and pick-level slices of the Top-20 picks (quarterly excess vs SPY), bootstrap p. Nothing survives. |
| `hyp-election` | Presidential cycle, party, months around elections; ~3.5 cycles. One IS-only effect. |
| `hyp-seasonality` | Month, quarter, Halloween, January. Nothing survives. |
| `hyp-weather` | NOAA temperature anomaly, ENSO, hurricane season on sector sleeves. Energy-in-La-Niña p = 0.011 but q = 0.69. |
| `hyp-macro` | Fed cycle, curve, VIX, oil trend, CPI, NBER, 200-day; macro proxies from yfinance because FRED was unreachable. Nothing survives. |
| `hyp-combos-regime-switch` | 42 filter/combination/gate variants through the full engine. No variant beats SPY significantly. |
| `hyp-robustness` | N, rebalance frequency, thresholds, subperiods. Nothing beats the base or SPY. |

**Reproduction.** Full pipeline re-run (`fetch_prices`, `fetch_removed_prices`, `fetch_sec`, `fetch_removed`, `run_baseline`): PIT Top-20 **13.0 % CAGR, Sharpe 0.67, MaxDD −46 %** (repo: 13.2 %, 0.68, −46 %). SPY 14.3 % (repo 14.8 %; five more weeks including the November 2026 sell-off). The SEC re-download matched 191 of 213 removed-name CIKs (the repo had 213), which explains the small gap. ✅

**Bugs and bias found**
- *Residual survivorship (acknowledged).* Only 24 % of delisted names and 4 % of acquired names have prices. Unpriced removed names silently drop out of the universe, so it is still partly a survivor universe, and acquired targets (which carry takeover premia) are mostly missing. Direction of the bias is unclear.
- *Delisting exit at last close.* Fine for cash takeovers; would overstate returns for bankruptcies. None of the priced names was a bankruptcy, so no effect today.
- *Stop-loss executes at the same close that triggers it.* Slightly optimistic, not lookahead.
- *Tag mixing in XBRL.* Revenue and debt use the first-filed value across several tags per period end, so `rev` and `rev1` can come from different tags if a filer switched tags (e.g. ASC 606 in 2018). Small effect on the growth score.
- *Weather sleeve alignment.* The agriculture sleeve uses month-end returns that include one trading day before the rebalance. Negligible.
- Point-in-time fundamentals (first-filed values keyed by filing date), 10 bp/side costs, circular-shift permutation p-values that keep regime persistence, and BH + Bonferroni over the whole 147-test pool are all **done correctly**. This is the most careful repo of the six.

### 1.2 alt-signal-research

| branch | question · method · data · result |
|---|---|
| `enso-weather` | ENSO (ONI, released-date lag) and hurricane season vs commodities, FF industries, country ETFs. HAC t for regressions, IS/OOS split at 2000. 9 ENSO survivors (wheat and fertilizer down after El Niño; crude and coal up in La Niña). Hurricanes 0/18. |
| `calendar-anomalies` | FOMC, turn-of-month, pre-holiday, OpEx, DST, moon, Monday, Halloween on CRSP, SPY, IWM, with the original paper's publication year as the OOS split. Strong in CRSP history, mostly gone in SPY since publication. |
| `event-signals` | Form-4 insider clusters, PEAD, S&P 500 adds/deletes, House PTRs; calendar-time portfolios. Only "short PEAD losers" survives, and it is likely survivorship-inflated. |
| `social-media` | WSB attention spikes (Tradestie top-50), Trump company tweets, Musk DOGE posts. Fading WSB spikes is the one survivor; Musk→DOGE is only on the untradeable tweet day. |
| `state-signals` | Pre-registered 27 state-level tests (drought, politics, claims, FEMA, USAspending); BH over 310. DR8 and LB2 survive but **in the opposite direction** to the pre-registration. |
| `main` | Combined ranking of 283 (state-signals is not merged into main, so main says 283, not 310), literature review, charts. |

**Reproduction.** `enso_backtest.py 1 0.5` and `calendar_anomalies.py` on the committed data: all 184 ENSO, 18 hurricane and 22 calendar rows are **identical** (max |Δt| = 0.0000). ✅ The event, social and state tests need gitignored inputs (Form-4 zips, the WSB JSON, `eq_adj.parquet`) that were not re-downloaded; they were reviewed by reading the code only.

**Bugs and bias found**
- *The regime-difference test is not the HAC test the README describes.* `lib/common.diff_test` uses HC1 standard errors on a re-indexed pooled sample, so it ignores autocorrelation in monthly-average (IMF/PPI) commodity returns (lag-1 autocorrelation 0.19–0.27) and the persistence of ENSO regimes. **I re-tested the top survivors** ([`claude_review/audit_enso.py`](claude_review/audit_enso.py), [`results/audit_enso.csv`](claude_review/results/audit_enso.csv)) with Newey–West (12 lags) and an episode-preserving circular-shift permutation. The conclusions hold: IMF wheat after El Niño t −4.25 (perm p 0.005), coal in La Niña t 3.49 (0.002), PPI crude t 3.00 (0.003), CF+MOS t −3.69 (0.003), maize t 2.45 (0.016). The investable checks are weaker but the same sign: ZW=F t −2.38 (p 0.04), CL=F t 1.97 (p 0.045). **The bug is real, but immaterial to the conclusions.**
- *Revised ONI.* `oni.txt` is today's ONI, which CPC revises (ERSST updates, sliding base periods). Months near the ±0.5 threshold can flip. Real-time vintages were not used (also noted by the authors).
- *Monthly-average commodity "returns" are not investable* and, because a month-*m* average-to-average change contains price moves from the second half of month *m−1*, part of each "next-month" return is already in the past at signal time. The futures checks above are the honest version.
- *Survivorship in all stock tests* (current S&P 500/400). The authors flag it; it most likely inflates "short PEAD losers" and biases index-deletion rebounds.
- *DR8/LB2/PO1 are state-cluster bets and only PO1 was industry-neutralised.* With TX ≈ energy and CA ≈ tech, a state-level long-short is largely an industry bet; DR8 also breaks many ΔD2+ = 0 ties at random. These two "reverse-sign survivors" should not be treated as anomalies until they are industry-neutral.
- *Pre-registration timing.* `PREREGISTRATION.md` was committed 10 minutes before the results commit (09:01 vs 09:11 on 2026-10-23). That shows order, not that no test was run beforehand; fine, but weak evidence.
- Correct: ONI release-date lag, Form-4 filing-date timing, PTR filing-date +2 days, PEAD entry after the reaction day with trailing-365-day deciles, calendar-time portfolios for overlapping events, BH over all hypotheses jointly.

### 1.3 lanina-energy-watch (`main`)

Question: does a pre-registered La Niña energy sleeve (ETFs + coal, cash otherwise; oil-hedged variant) work out of sample? Monthly, NW t, 10 bp costs. **Result: fails** its own kill criteria (OOS Sharpe 0.26 < 0.30; nothing left without 2021–22).

**Reproduction:** U1 OOS (2016+) Sharpe 0.263 vs repo 0.264; all rows match to three decimals with one extra month. ✅
**Issues:** `CL=F` continuous front-month has roll jumps and a negative price in April 2020 (masked by the |r| > 50 % glitch filter, which silently drops real days); the hedge ratio uses those returns. The decision ("not even watch") is correct and conservative. The authors correctly treat this as a selected follow-up of a q≈0.15 result, not a new discovery.

### 1.4 bitcoin-risk-review (`master`)

Question: what are the main BTC and MSTR risks for a heavy MSTR holder; is quantum a threat today; what is MSTR's beta to BTC? Notes plus one beta script. **Result:** β ≈ 1.5 (1Y), vol ratio ≈ 1.9; quantum is not a current threat.

**Reproduction:** 1Y β **1.56** (repo 1.53), 2Y 1.50 (1.46), 5Y 1.34 (1.32). ✅
**Issue found:** BTC-USD's daily "close" is 00:00 UTC (≈ 7–8 pm New York) while MSTR closes at 4 pm, so daily returns are non-synchronous, which can bias β. I checked with Dimson (lead/lag) and weekly betas: 1Y 1.47 / 1.45, 2Y 1.43 / 1.39, 5Y 1.40 / 1.44. **The 1.3–1.5 range is robust;** the 1Y daily number is slightly high, the 5Y slightly low. Company figures (BTC held, debt, preferred, mNAV) were not re-verified against 8-Ks.

### 1.5 bitcoin-patterns (`main`)

Question: are halving timing, seasonality, 200-week MA, stock-to-flow and other BTC lore real? 16 claims, Welch t, BH at 10 %. **Result:** only BTC–equity co-movement (H9) survives; halving peaks at 525/546/534 days for cycles 2–4 are descriptive (n = 4).

**Reproduction:** **`scripts/run_analysis.py` crashes** (`NameError: nxt`, then `end_search`). After a two-line patch it runs, but it then reports **46.1 months** to peak for cycle 3 and a full-sample H14 that *does* reject (p 0.003, in the opposite direction to the claim), so the committed script is not the one that produced the README. An independent recomputation from `data/btc_close_merged.csv` reproduces the README's halving table exactly (371/525/546/534 days; +9,103 % / +2,895 % / +685 % / +92 %; −84/−83/−77/−53 %). ✅ for the numbers, ❌ for the code.
**Other issues:** H1 compares arithmetic means of 12-month returns that are hugely skewed (n = 4 vs overlapping 60-day-spaced windows); log returns and non-overlapping windows would be the right test. H13/H14 use overlapping forward windows with plain Welch t (H14's note admits it). BH at 10 % rather than 5 %. None of this changes the "mostly myths" verdict, which errs on the side of caution.

### 1.6 megacap-earnings-drops (`master`)

Question: after a mega-cap falls ≥ 8 % on earnings, does buying beat SPY? 58 names, yfinance earnings dates (~2002+), forward returns, stock-clustered bootstrap. **Result:** 292 events, 12-month mean +17.5 % vs SPY but median +5 % and 57 % beat SPY; record drops are weakest.

**Reproduction:** 293 events, mean +17.4 %, median +4.7 %, hit 56.7 %, CI [+7.4 %, +28.3 %]. ✅
**Bias found (material):** the universe is chosen with hindsight ("today's and former mega-caps"). NFLX (26 events, mean +62 % vs SPY), TSLA (13, +74 %), NVDA (11, +36 %) were not mega-caps at most of their drop dates. Dropping nine late mega-caps (NVDA, TSLA, AMD, NFLX, AVGO, CRM, ADBE, PYPL, META) halves the edge: **184 events, mean +9.0 %, median +5.3 %, hit 60 %**. The mean of *log* excess returns on the full set is only +3.4 %. Events cluster in time (2008, 2022); a calendar-year block bootstrap gives a CI of [+9.6 %, +26.6 %], similar to the stock bootstrap, so clustering matters less than selection. No costs are charged (small for a 12-month hold). The README's conclusion ("roughly a coin flip, record drops worst") stands and is, if anything, generous.

---

## 2. Pre-registered hypotheses and results

Pre-registration: [`claude_review/PREREGISTRATION.md`](claude_review/PREREGISTRATION.md), committed as `b4d139f` at 2026-11-29 13:45:59 UTC, **before any strategy return was computed**. Results came later in the same branch. The only deviation: the pre-registration text said the SPY open should be adjusted with the *prior* day's Adj Close / Close ratio; the code uses the *same* day's ratio, which is the correct total-return adjustment (the prior-day ratio would drop the dividend on ex-dates). This was fixed before the first run.

Common rules: IS 2012–2018, OOS 2019 → 2026-11-27, 10 bp/side on stocks and MSTR, 15 bp/side on BTC, 2 bp/side on the overnight trade, one full day of signal lag, fundamentals by 10-K filing date (first-filed values), Newey–West t and stationary block bootstrap (21-day blocks, 5,000 draws).

### 2.1 Primary tests (one OOS p-value each)

| id | hypothesis | IS effect | OOS effect | OOS p | BH q (5) | Bonferroni | pooled BH q (462) | pass? |
|---|---|---:|---:|---:|---:|---:|---:|---|
| H1 | Gross profitability (GP/A) top quintile, PIT S&P 500 ex-fin, vs SPY | +0.6 %/yr | **−3.3 %/yr** | 0.23 | 0.49 | 1.00 | 0.68 | ❌ |
| H2 | Low-accrual quintile (Sloan), same universe, vs SPY | +4.2 %/yr | +2.9 %/yr | 0.30 | 0.49 | 1.00 | 0.74 | ❌ |
| H3 | BTC 200-day trend filter vs BTC buy&hold (Sharpe diff) | +0.33 | −0.04 | 0.89 | 0.94 | 1.00 | 0.99 | ❌ |
| H4 | BTC vol-target 50 % (no leverage) vs BTC buy&hold (Sharpe diff) | +0.02 | −0.00 | 0.94 | 0.94 | 1.00 | 0.99 | ❌ |
| H5 | SPY overnight-only, net 4 bp/day, vs SPY | −14.4 %/yr | **−16.3 %/yr** | 0.0002 | 0.0008 | 0.0008 | 0.012 | ❌ (significant, but negative: as predicted) |

"Pooled" adds my 5 p-values to the 310 alt-signal and 147 value-screen hypotheses. Source: [`results/primary_tests.csv`](claude_review/results/primary_tests.csv).

### 2.2 Performance vs SPY (net of costs)

| strategy | period | CAGR | Sharpe | MaxDD | hit rate* | turnover/yr | SPY CAGR | SPY Sharpe | SPY MaxDD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 GP/A top quintile | IS | 12.8 % | 0.94 | −22 % | 51 % | 0.47 | 12.4 % | 0.97 | −19 % |
| H1 GP/A top quintile | OOS | 12.2 % | 0.67 | −35 % | 48 % | 0.47 | 16.2 % | 0.87 | −34 % |
| H2 low accruals | IS | 16.7 % | 1.07 | −23 % | 54 % | 0.82 | 12.4 % | 0.97 | −19 % |
| H2 low accruals | OOS | 19.1 % | 0.92 | −36 % | 53 % | 0.82 | 16.2 % | 0.87 | −34 % |
| H3 BTC 200d trend | IS (2015-04→2018) | 141.7 % | 1.67 | −64 % | 22 % | 3.7 | 7.4 % | 0.59 | −19 % |
| H3 BTC 200d trend | OOS | 32.1 % | 0.85 | −55 % | 23 % | 7.8 | 16.2 % | 0.87 | −34 % |
| BTC buy&hold | OOS | 41.9 % | 0.88 | −77 % | | | | | |
| H3m MSTR + BTC trend | OOS (2020-08→) | 35.0 % | 0.77 | −80 % | 25 % | 7.1 | 14.6 % | 0.89 | −25 % |
| MSTR buy&hold | OOS (2020-08→) | 35.0 % | 0.78 | −89 % | | | | | |
| H4 BTC vol-target | OOS | 36.4 % | 0.88 | −71 % | 38 % | 1.9 | 16.2 % | 0.87 | −34 % |
| H4m MSTR vol-target | OOS (2020-08→) | 31.1 % | 0.76 | −74 % | 46 % | 1.7 | 14.6 % | 0.89 | −25 % |
| H5 SPY overnight net | IS | −2.0 % | −0.22 | −24 % | 29 % | ~504 trades | 12.6 % | 0.99 | −19 % |
| H5 SPY overnight net | OOS | −0.2 % | 0.05 | −30 % | 33 % | ~504 trades | 16.2 % | 0.87 | −34 % |

\*Hit rate = share of months the strategy beat its comparison (SPY for H1/H2/H5; buy-and-hold of the same asset for H3/H4). For the overlays, months spent fully invested tie with buy-and-hold and count as "not beaten", so their hit rate understates. Turnover for H1/H2 is one-way per year; for the overlays it is the sum of |Δweight| per year. Full tables: [`results/factors.csv`](claude_review/results/factors.csv), [`results/overlays.csv`](claude_review/results/overlays.csv).

![factors](claude_review/charts/factors_equity.png)
![btc/mstr](claude_review/charts/btc_mstr_overlays.png)
![overnight](claude_review/charts/spy_overnight_moon.png)

### 2.3 What each result means

- **H1 gross profitability: fails.** Flat IS (+0.6 %/yr), −3.3 %/yr OOS vs SPY, −1.1 %/yr vs RSP, and the top-minus-bottom spread is ≈ 0 (t −0.4). The OOS excess sits at the 5th percentile of 500 random quintiles, i.e. *worse* than random picks. Inside the S&P 500 since 2012, GP/A carried no premium.
- **H2 low accruals: fails the pre-registered test, but is the one interesting result.** Against SPY: +2.9 %/yr OOS, t 1.05, p 0.30. Against RSP (secondary, not in the family): +4.7 %/yr IS (t 2.4) and **+5.1 %/yr OOS (t 2.5, p 0.013)**; the low-minus-high spread is +4.9 %/yr IS (t 2.0) and +3.4 %/yr OOS (t 1.3). It beat **all 500** random-quintile placebo portfolios OOS (random 5–95 % range: −3.4 % to +0.7 %/yr vs SPY). The universe has its own handicap against SPY (random equal-weight picks lose roughly 1–1.5 %/yr to cap-weighted SPY in a mega-cap-led market), so the right reading is: a real tilt relative to the equal-weight universe that was not big enough to beat SPY with confidence. I have not checked whether it is a hidden sector tilt (low accruals = high cash conversion, often tech/asset-light).
- **H3 BTC 200-day trend: fails.** OOS Sharpe 0.85 vs 0.88 buy-and-hold, CAGR 32 % vs 42 %. MaxDD −55 % vs −77 %, a 28 % relative cut, just short of the 30 % bar. Whipsaw costs about 7.8 round trips a year. Shifted-signal placebo: the real rule ranks at the 80th percentile, so it times better than random but not better than staying in. On MSTR (2020-08→) it gave identical CAGR (35 %) with a smaller drawdown (−80 % vs −89 %), but that is OOS-only and not significant.
- **H4 vol targeting: fails.** Sharpe unchanged (0.88 vs 0.88), drawdown barely changed (−71 % vs −77 %), CAGR lower. For MSTR: Sharpe 0.76 vs 0.78, MaxDD −74 % vs −89 %. Vol caps reduce *size*, not risk-adjusted return.
- **H5 SPY overnight: fails, as predicted.** Gross overnight returns are real (+4.2 bp/day OOS, t 2.4, vs intraday +2.4 bp, t 1.4) but 4 bp of daily round-trip cost wipes them out: −0.2 % CAGR OOS vs SPY 16.2 %.
- **P1 moon-phase placebo: null, as it should be.** OOS difference vs a 50 % SPY constant mix t −1.27, p 0.20. Full-sample p is 0.048, a useful reminder that a single "significant" p in 460+ tests means little. (Its Sharpe-difference p is low only because in-and-out exposure mechanically has a lower Sharpe than a constant half-position, so I do not use that test for P1.)
- **P2/P3 placebos** behaved sensibly: random-timing BTC rules average a Sharpe *loss* of −0.28 vs buy-and-hold (so H3 is better than random, but not better than holding), and random quintiles put H1 at the bottom and H2 at the top of their distributions.

### 2.4 For an MSTR holder specifically

- MSTR's beta to BTC is about **1.4–1.5** however you measure it (daily, Dimson, weekly), with about twice BTC's volatility.
- In this sample, neither simple overlay improved risk-adjusted return on BTC or MSTR. Both cut the worst drawdown somewhat (MSTR −89 % → −80 % or −74 %) at the cost of lower or equal CAGR. If the goal is a smaller worst case rather than a better Sharpe, plain position sizing (holding less MSTR, or some of it as spot BTC, which has ~half the volatility) does the same job without timing risk. This is a description of the backtest, not advice.

---

## 3. Paper-trading candidates

**None qualifies.** No pre-registered hypothesis passed BH plus the economic criterion, and none of the earlier 457 hypotheses produced a survivor that also passes an investable, cost-adjusted, out-of-sample test vs SPY.

Ranked list of what is closest, for further *research* only:

1. **Low accruals in the PIT S&P 500 (H2).** OOS +5.1 %/yr vs RSP (t 2.5), top of the random-portfolio placebo, but not significant vs SPY. Needs a fresh pre-registered replication before anything else.
2. **ENSO → wheat (short after El Niño) and La Niña → crude/coal (alt-signal).** Survives my HAC and episode-permutation re-test, and the futures versions are the same sign (t −2.4 / +2.0), but there are only ~7–13 independent episodes, the ONI is revised data, and `lanina-energy-watch` showed the energy version disappears without 2021–22.
3. **Fade WSB attention spikes (alt-signal).** Survives BH and is stronger OOS, but 5 years of data, and shorting meme names carries borrow costs and squeeze risk that the backtest does not model.

## 4. Suggested next experiments

1. **H2 replication, pre-registered:** sector-neutral low-accrual quintile; the S&P 400 (needs point-in-time membership) and 2002–2011 as new samples; cash-flow accruals (Hribar–Collins) instead of balance-sheet accruals.
2. **ENSO with real-time ONI vintages** (CPC archive) and investable futures only, with roll-adjusted contracts instead of Yahoo `=F` series.
3. **DR8 / LB2 / PO1 industry-neutral** (SIC-2 demeaned) before treating them as anomalies.
4. **Mega-cap drops with a point-in-time top-50 by market cap** (shares outstanding from XBRL × price), and a calendar-time portfolio test.
5. **MSTR-specific risk measures** that are not just BTC: mNAV premium (needs BTC-holdings history from 8-Ks) as a predictor of MSTR-minus-1.5×BTC returns, and the effect of ATM issuance weeks.
6. Fix `bitcoin-patterns/scripts/run_analysis.py` so the committed code reproduces its README.

## 5. Branches pushed

- `alt-signal-research` → [`claude/review`](https://github.com/karthikvepuriphoto-gif/alt-signal-research/tree/claude/review): this report, `claude_review/PREREGISTRATION.md`, all code (`lib_stats.py`, `factors.py`, `overlays.py`, `audit_enso.py`, `primary_tests.py`), results CSVs and charts.
- `bitcoin-risk-review` → [`claude/risk-overlays`](https://github.com/karthikvepuriphoto-gif/bitcoin-risk-review/tree/claude/risk-overlays): the BTC/MSTR overlay study (H3, H4) and the beta robustness check, with a README.

No existing branch was modified or force-pushed. Nothing was pushed to `main`/`master`.

## Reproduce

```bash
# value-screen data (needed for H1/H2): run value-screen-backtest's fetch_prices, fetch_removed_prices,
# fetch_sec, fetch_removed with these extra XBRL tags added to TAGS:
#   GrossProfit, CostOfRevenue, CostOfGoodsAndServicesSold, CostOfGoodsSold, Assets
pip install yfinance pandas numpy statsmodels matplotlib pyarrow tabulate
python claude_review/overlays.py                       # H3, H4, H5, P1, P2 (downloads BTC/MSTR/SPY)
python claude_review/factors.py ../value-screen-backtest   # H1, H2, P3 (~8 min)
python claude_review/audit_enso.py                     # ENSO HAC / permutation re-test (committed data)
VSB_REPO=../value-screen-backtest python claude_review/primary_tests.py
```
