# Low-accruals follow-up: is there a tradable edge?

**Branch:** `alt-signal-research` → `claude/accruals-followup` · 2026-11-29 · Research only, no paper or live trading.
Pre-registration: [`claude_review/PREREGISTRATION_ACCRUALS.md`](claude_review/PREREGISTRATION_ACCRUALS.md), committed as `e17a85a` (16:07 UTC) **before** any of these returns were computed. Code: [`claude_review/accruals_followup.py`](claude_review/accruals_followup.py).

## Trader's verdict

**The pattern is consistent, but it is not yet a proven edge, and it doesn't reliably beat SPY.**

- **What holds up:**
  - Buying the 20 % of companies with the lowest accruals (profits backed by cash, not by accounting entries) beat the average stock in every version I tried, except when I mixed in momentum.
  - It is **not a sector bet**: the sector-neutral version still makes +4.2 %/yr over RSP out of sample.
  - It **shows up in a fresh sample**, today's S&P 400 mid-caps, where it was never looked for: +7.7 %/yr over the mid-cap average out of sample (t 2.6), and it beat all 300 random portfolios.
  - It is **slow and cheap to trade**: a year-old signal still works (+4.3 %/yr), turnover is under 1× a year, and going from 10 to 25 bp per side costs only about 0.3 %/yr.
- **What doesn't:**
  - Against **SPY** none of the versions is significant (best: +2.0 to +2.9 %/yr, t < 1.1).
  - Once you hedge out market beta with SPY, what is left is +2 %/yr, t 0.75. That is too noisy to trade on.
  - Adding **momentum kills it** (+1 %/yr vs RSP).
  - **Monthly rebalancing adds nothing** over quarterly.
- **Strict scorecard:** **0 of 5 pre-registered tests pass.** The mid-cap replication (F5) missed the BH bar by a hair (q = 0.0502 vs 0.05), and the sector-neutral (F1) and monthly (F4) versions have q = 0.062.
- **Biggest open risk:** the mid-cap test uses *today's* S&P 400 list. Firms with clean, cash-backed earnings are more likely to have *survived* into today's index, which could manufacture part of the effect. Ruling that out needs point-in-time S&P 400 membership.

## Primary tests (OOS 2019-01 → 2026-11, net 10 bp/side)

| id | test | vs | IS %/yr | OOS %/yr | OOS t | OOS p | BH q (5) | Bonferroni | pooled q (467) | OOS at 25 bp | pass |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| F1 | Sector-neutral low accruals | RSP | +3.3 | **+4.2** | 2.20 | 0.028 | 0.062 | 0.14 | 0.27 | +3.9 | ❌ (q > 0.05) |
| F2 | SPY-beta-hedged low accruals | zero | +2.0 | +2.0 | 0.75 | 0.46 | 0.57 | 1.00 | 0.84 | +1.8 | ❌ |
| F3 | Low accruals + 12-1 momentum | RSP | +0.0 | +1.0 | 0.30 | 0.76 | 0.76 | 1.00 | 0.96 | +0.6 | ❌ |
| F4 | Monthly rebalance | RSP | +3.8 | **+4.3** | 2.09 | 0.037 | 0.062 | 0.19 | 0.29 | +3.9 | ❌ (q > 0.05) |
| F5 | **Fresh sample: mid-caps** | mid-cap EW | +5.7 | **+7.7** | 2.57 | 0.010 | **0.0502** | 0.050 | 0.16 | +7.5 | ❌ (by 0.0002) |

Reference: Phase-3 H2 (quarterly, large caps) made +5.1 %/yr vs RSP OOS (t 2.5) and +2.9 %/yr vs SPY (t 1.05).

## Performance (net 10 bp/side)

| strategy | period | CAGR | Sharpe | MaxDD | turnover/yr | SPY CAGR / Sharpe / MaxDD |
|---|---|---:|---:|---:|---:|---|
| H2 low accruals (large caps) | OOS | 19.1 % | 0.92 | −36 % | 0.82 | 16.2 % / 0.87 / −34 % |
| F1 sector-neutral | OOS | 18.1 % | 0.89 | −35 % | 0.93 | 16.2 % / 0.87 / −34 % |
| F2 SPY-hedged | OOS | 1.7 % | 0.25 | −23 % | 0.82 | n/a |
| F3 + momentum | OOS | 14.4 % | 0.74 | −36 % | 1.52 | 16.2 % / 0.87 / −34 % |
| F4 monthly | OOS | 18.0 % | 0.87 | −40 % | 1.10 | 16.2 % / 0.87 / −34 % |
| F5 mid-cap low accruals* | OOS | 34.0 % | 1.24 | −40 % | 0.95 | 16.2 % / 0.87 / −34 % |
| F5 mid-cap universe EW* | OOS | 24.8 % | 1.04 | −41 % | 0.38 | 16.2 % / 0.87 / −34 % |

\*The mid-cap CAGRs are inflated by survivorship: the list is today's S&P 400, so the whole universe "beats" SPY by 8 %/yr and MDY by far more. Only the **difference** between F5 and its own universe is meaningful. Full tables: [`results/accruals_followup.csv`](claude_review/results/accruals_followup.csv).

![accruals](claude_review/charts/accruals_followup.png)

## Placebos and descriptives

- **Random portfolios** (300 random 20 % baskets from the same pool, OOS excess): F1 and F4 rank at the 99th percentile, and F5 at the 100th (random range −3.4 % to +3.2 %/yr). F3 ranks at the 56th percentile, i.e. no better than random.
- **Sector tilt** (average weight, H2 vs universe): Tech 27 % vs 18 %, Energy 13 % vs 7 %, Utilities 3 % vs 8 %, Industrials 12 % vs 17 %. The tilt is real, but F1 shows the edge survives without it. ([`accruals_sector_weights.csv`](claude_review/results/accruals_sector_weights.csv))
- **Signal decay.** I used a signal that is *k* quarters stale instead of the hold-month breakdown I pre-registered, which is a simpler way to measure the same thing; this part is descriptive only. Excess vs RSP over 2013+ is +5.2 %/yr with a fresh signal and +4.3 / +3.8 / +3.8 / +4.3 %/yr with one to four quarters of staleness. The signal is slow, so a trader can rebalance rarely and trade patiently. ([`accruals_decay.csv`](claude_review/results/accruals_decay.csv))
- **Market beta of the H2 basket:** median rolling β to SPY is 1.09 (latest 0.83), so long-only it carries slightly more market risk than SPY. ([`accruals_extra.json`](claude_review/results/accruals_extra.json))

## What a trader would do next (in order)

1. **Kill the survivorship doubt on F5.** Rebuild the mid-cap test on point-in-time S&P 400 membership (or all US stocks above $1bn by market cap from XBRL shares × price, which is point-in-time by construction). If F5 holds there, this becomes the strongest result across all the repos.
2. **Run a forward "watch" test from today, with no money.** Freeze the rule now and record the quarterly picks and their returns vs the universe for 4–8 quarters. That is the only truly out-of-sample evidence left, and it is what `lanina-energy-watch` did for ENSO.
3. **Decide what "edge" means for the account.** The pattern beats the *average stock*, not SPY. Held long-only it adds about +2 to +3 %/yr over SPY with no statistical confidence. As a hedged long-short it earns about +4 to +5 %/yr before borrow costs, with drawdowns that are small but real. Hedged with SPY alone it is too weak to bother with.
4. **Don't stack momentum on it**, and don't trade it monthly. Both made it worse or no better.
