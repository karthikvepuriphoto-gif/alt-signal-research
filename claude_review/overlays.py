"""H3 (BTC 200d trend filter), H4 (vol targeting), H5 (SPY overnight), P1 (moon placebo), P2 (shifted-signal placebo).
Implements claude_review/PREREGISTRATION.md. Research only."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from lib_stats import perf, hac_mean, sharpe_diff_test, IS, OOS, sub
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = f"{HERE}/data"; RES = f"{HERE}/results"; CH = f"{HERE}/charts"
for d in (DATA, RES, CH): os.makedirs(d, exist_ok=True)


def load():
    p = f"{DATA}/overlay_prices.csv"
    if not os.path.exists(p):
        import yfinance as yf
        out = {}
        for t in ["BTC-USD", "MSTR", "SPY"]:
            d = yf.download(t, start="2010-01-01", auto_adjust=False, progress=False)
            d.columns = [c[0] if isinstance(c, tuple) else c for c in d.columns]
            for c in ["Open", "Close", "Adj Close"]:
                out[f"{t}|{c}"] = d[c]
        pd.DataFrame(out).to_csv(p)
    return pd.read_csv(p, index_col=0, parse_dates=True)


P = load()
btc = P["BTC-USD|Adj Close"].dropna()
mstr = P["MSTR|Adj Close"].dropna()
spy_c = P["SPY|Adj Close"].dropna()
spy_r = spy_c.pct_change().dropna()
COST_BTC, COST_EQ, COST_ON = 0.0015, 0.0010, 0.0002
MSTR_START = "2020-08-11"


def run_overlay(r, exec_w, cost):
    """r: daily returns; exec_w: weight held from close t (decided with info <= t-1). Returns net strategy return."""
    exec_w = exec_w.reindex(r.index).ffill().fillna(0)
    gross = exec_w.shift(1).fillna(0) * r
    tc = exec_w.diff().abs().fillna(exec_w.abs()) * cost
    return gross - tc, exec_w


def band(target, thr=0.10):
    cur = 0.0; out = []
    for x in target.values:
        if np.isfinite(x) and abs(x - cur) > thr:
            cur = x
        out.append(cur)
    return pd.Series(out, index=target.index)


rows = []; series = {}


def report(name, strat, cmp_r, cmp_name, w, ppy, primary_period=OOS, extra=None):
    for lab, per in [("IS", IS), ("OOS", OOS), ("Full", ("1900-01-01", "2100-01-01"))]:
        s = sub(strat, per); c = sub(cmp_r, per)
        if len(s) < 60: continue
        sp = sub(spy_r, (s.index[0], s.index[-1]))
        d = (s - c.reindex(s.index)).dropna()
        m, t, p, n = hac_mean(d)
        sd, sp_p, _ = sharpe_diff_test(s, c.reindex(s.index), ppy=ppy)
        a = perf(s, ppy, bench=c, w=sub(w, per) if w is not None else None)
        b = perf(c.reindex(s.index), ppy); spyp = perf(sp, 252)
        rows.append(dict(strategy=name, period=lab, start=str(s.index[0].date()), end=str(s.index[-1].date()), compare=cmp_name,
                         **{k: a.get(k) for k in ["CAGR", "Vol", "Sharpe", "MaxDD", "hit_rate_vs_bench_monthly", "turnover_per_yr", "n"]},
                         cmp_CAGR=b["CAGR"], cmp_Sharpe=b["Sharpe"], cmp_MaxDD=b["MaxDD"],
                         SPY_CAGR=spyp["CAGR"], SPY_Sharpe=spyp["Sharpe"], SPY_MaxDD=spyp["MaxDD"],
                         mean_diff_daily_bp=m * 1e4, hac_t=t, hac_p=p, sharpe_diff=sd, sharpe_diff_p=sp_p, **(extra or {})))


# ---------------- H3 BTC 200-day trend
br = btc.pct_change().dropna()
sig3 = (btc > btc.rolling(200).mean()).astype(float).where(btc.rolling(200).count() >= 200)
w3 = sig3.shift(1)  # signal at t -> held from close t+1
s3, w3e = run_overlay(br, w3, COST_BTC)
s3 = s3[s3.index >= sig3.first_valid_index() + pd.Timedelta(days=2)]
br3 = br.reindex(s3.index)
report("H3 BTC 200d trend", s3, br3, "BTC buy&hold", w3e, 365)
series["H3 BTC 200d trend"] = s3; series["BTC buy&hold"] = br3

# MSTR with BTC signal: trade at MSTR close d using BTC signal dated <= d-2 calendar days
mr = mstr.pct_change().dropna(); mr = mr[mr.index >= MSTR_START]
sigd = sig3.copy(); sigd.index = sigd.index + pd.Timedelta(days=2)
w3m = sigd.reindex(sigd.index.union(mr.index)).ffill().reindex(mr.index)
s3m, w3me = run_overlay(mr, w3m, COST_EQ)
report("H3m MSTR with BTC 200d trend", s3m, mr, "MSTR buy&hold", w3me, 252)
series["H3m MSTR with BTC 200d trend"] = s3m; series["MSTR buy&hold"] = mr

# ---------------- H4 vol targeting
lr = np.log(btc).diff()
vol = lr.rolling(30).std() * np.sqrt(365)
w4 = band(np.minimum(1, 0.50 / vol).shift(1))
s4, w4e = run_overlay(br, w4, COST_BTC); s4 = s4[s4.index >= vol.first_valid_index() + pd.Timedelta(days=2)]
report("H4 BTC vol-target 50%", s4, br.reindex(s4.index), "BTC buy&hold", w4e, 365)
series["H4 BTC vol-target 50%"] = s4
lm = np.log(mstr).diff(); volm = lm.rolling(30).std() * np.sqrt(252)
w4m = band(np.minimum(1, 0.50 / volm).shift(1))
s4m, w4me = run_overlay(mstr.pct_change().dropna(), w4m, COST_EQ); s4m = s4m[s4m.index >= MSTR_START]
report("H4m MSTR vol-target 50%", s4m, mr, "MSTR buy&hold", w4me, 252)
series["H4m MSTR vol-target 50%"] = s4m

# ---------------- H5 SPY overnight
fac = P["SPY|Adj Close"] / P["SPY|Close"]
adj_open = (P["SPY|Open"] * fac).dropna()
on = (adj_open / spy_c.shift(1) - 1).dropna()          # close(t-1) -> open(t)
intra = (spy_c / adj_open - 1).dropna()                 # open(t) -> close(t)
on_net = on - 2 * COST_ON
w5 = pd.Series(1.0, index=on_net.index)
report("H5 SPY overnight-only net", on_net[on_net.index >= "2012-01-01"], spy_r, "SPY buy&hold", None, 252,
       extra=dict(turnover_per_yr_note="2 trades/day = ~504x/yr"))
series["H5 SPY overnight-only net"] = on_net[on_net.index >= "2012-01-01"]
desc5 = {lab: dict(overnight_gross_mean_bp=sub(on, per).mean() * 1e4, intraday_mean_bp=sub(intra, per).mean() * 1e4,
                   overnight_t=hac_mean(sub(on, per))[1], intraday_t=hac_mean(sub(intra, per))[1])
         for lab, per in [("IS", IS), ("OOS", OOS)]}

# ---------------- P1 moon placebo
ref = pd.Timestamp("2000-01-06 18:14")
age = ((spy_r.index + pd.Timedelta(hours=21) - ref) / pd.Timedelta(days=1)) % 29.530589
near_new = pd.Series(((age <= 7.38) | (age >= 29.530589 - 7.38)).astype(float), index=spy_r.index)
sP1, wP1 = run_overlay(spy_r, near_new.shift(1), COST_EQ)
sP1 = sP1[sP1.index >= "2012-01-01"]
half = 0.5 * spy_r.reindex(sP1.index)
report("P1 moon placebo (SPY near new moon)", sP1, half, "50% SPY constant", wP1, 252)
series["P1 moon placebo"] = sP1

# ---------------- P2 shifted-signal placebo for H3 / H4 (OOS Sharpe diff)
rng = np.random.default_rng(2026)
def placebo(sig_w, base_r, cost, n=1000, minshift=180):
    o = sub(base_r, OOS); vals = []
    v = sig_w.reindex(base_r.index).values
    for _ in range(n):
        k = int(rng.integers(minshift, len(v) - minshift))
        ww = pd.Series(np.roll(v, k), index=base_r.index)
        s, _ = run_overlay(base_r, ww, cost)
        s = sub(s, OOS)
        vals.append(s.mean() / s.std() * np.sqrt(365) - o.mean() / o.std() * np.sqrt(365))
    return np.array(vals)
v3 = placebo(w3, br, COST_BTC); v4 = placebo(w4, br, COST_BTC)
real3 = [r for r in rows if r["strategy"].startswith("H3 BTC") and r["period"] == "OOS"][0]["sharpe_diff"]
real4 = [r for r in rows if r["strategy"].startswith("H4 BTC") and r["period"] == "OOS"][0]["sharpe_diff"]
p2 = dict(H3_real=real3, H3_placebo_pctile=float((v3 < real3).mean()), H3_placebo_p95=float(np.nanpercentile(v3, 95)), H3_placebo_mean=float(np.nanmean(v3)),
          H4_real=real4, H4_placebo_pctile=float((v4 < real4).mean()), H4_placebo_p95=float(np.nanpercentile(v4, 95)), H4_placebo_mean=float(np.nanmean(v4)))

R = pd.DataFrame(rows); R.to_csv(f"{RES}/overlays.csv", index=False)
json.dump(dict(H5_descriptive=desc5, P2_shifted_signal=p2), open(f"{RES}/overlays_extra.json", "w"), indent=1, default=float)

# drawdown criterion
for r in rows:
    if r["period"] == "OOS" and r["strategy"].startswith(("H3", "H4")):
        r["maxdd_reduction_rel"] = 1 - r["MaxDD"] / r["cmp_MaxDD"]
pd.DataFrame(rows).to_csv(f"{RES}/overlays.csv", index=False)

# charts
fig, ax = plt.subplots(2, 1, figsize=(11, 8))
for k in ["BTC buy&hold", "H3 BTC 200d trend", "H4 BTC vol-target 50%"]:
    s = series[k]; ax[0].plot((1 + s).cumprod(), label=k)
ax[0].set_yscale("log"); ax[0].axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax[0].legend(); ax[0].set_title("BTC overlays (net of 15 bp/side), growth of $1")
for k in ["MSTR buy&hold", "H3m MSTR with BTC 200d trend", "H4m MSTR vol-target 50%"]:
    s = series[k]; ax[1].plot((1 + s).cumprod(), label=k)
ax[1].set_yscale("log"); ax[1].legend(); ax[1].set_title("MSTR overlays since 2020-08-11 (net of 10 bp/side) — OOS only")
fig.tight_layout(); fig.savefig(f"{CH}/btc_mstr_overlays.png", dpi=120)
fig, ax = plt.subplots(figsize=(11, 4.5))
for k, s in [("SPY buy&hold", spy_r[spy_r.index >= "2012-01-01"]), ("H5 overnight net 4bp/day", series["H5 SPY overnight-only net"]),
             ("overnight gross", on[on.index >= "2012-01-01"]), ("P1 moon placebo", series["P1 moon placebo"])]:
    ax.plot((1 + s).cumprod(), label=k)
ax.set_yscale("log"); ax.axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax.legend(); ax.set_title("SPY overnight-only and moon placebo, growth of $1")
fig.tight_layout(); fig.savefig(f"{CH}/spy_overnight_moon.png", dpi=120)
pd.set_option("display.width", 250)
print(pd.DataFrame(rows)[["strategy", "period", "CAGR", "Sharpe", "MaxDD", "cmp_CAGR", "cmp_Sharpe", "cmp_MaxDD", "hac_t", "sharpe_diff", "sharpe_diff_p", "turnover_per_yr"]].round(3).to_string())
print(json.dumps(dict(desc5=desc5, p2=p2), indent=1, default=float))
