"""Low-accruals follow-up F1-F5 (implements PREREGISTRATION_ACCRUALS.md). Research only.
Usage: python claude_review/accruals_followup.py /path/to/value-screen-backtest  (same data prerequisites as factors.py)."""
import os, sys, json, pickle
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib_stats import perf, hac_mean, sharpe_diff_test, IS, OOS, sub, bh, bonf
VSB = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "../value-screen-backtest")
os.chdir(VSB); sys.path.insert(0, VSB)
import warnings; warnings.filterwarnings("ignore")
from engine import Data, screen, rebal_dates
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RES = f"{HERE}/results"; CH = f"{HERE}/charts"

# ---- fundamentals (same definitions as factors.py)
def annual_flow(j, tags):
    rows = []
    for tg in tags:
        for r in j.get(tg, []):
            if "start" not in r or not r.get("form", "").startswith("10-K"): continue
            dur = (pd.Timestamp(r["end"]) - pd.Timestamp(r["start"])).days
            if 350 <= dur <= 380: rows.append((pd.Timestamp(r["end"]), pd.Timestamp(r["filed"]), r["val"], tags.index(tg)))
    if not rows: return None
    d = pd.DataFrame(rows, columns=["end", "filed", "val", "pri"])
    return d.sort_values(["filed", "pri"]).drop_duplicates("end", keep="first").set_index("end")[["filed", "val"]]

def fy_instant(j, tag="Assets"):
    rows = [(pd.Timestamp(r["end"]), pd.Timestamp(r["filed"]), r["val"]) for r in j.get(tag, []) if "start" not in r and r.get("form", "").startswith("10-K")]
    if not rows: return None
    return pd.DataFrame(rows, columns=["end", "filed", "val"]).sort_values("filed").drop_duplicates("end", keep="first").set_index("end")

def build(t):
    f = f"data/facts/{t}.json"
    if not os.path.exists(f): return None
    j = json.load(open(f)); ni = annual_flow(j, ["NetIncomeLoss"]); cfo = annual_flow(j, ["NetCashProvidedByUsedInOperatingActivities"]); at = fy_instant(j)
    if at is None or ni is None or cfo is None: return None
    ends = sorted(at.index); out = []
    for e in ends:
        if e in ni.index and e in cfo.index:
            prev = [x for x in ends if 330 <= (e - x).days <= 400]
            if prev:
                a, p = at.loc[e], at.loc[prev[-1]]
                out.append(dict(end=e, acc=(ni.loc[e].val - cfo.loc[e].val) / ((a.val + p.val) / 2), f=max(ni.loc[e].filed, cfo.loc[e].filed, a.filed, p.filed)))
    return pd.DataFrame(out) if out else None

def asof(df, d):
    if df is None: return np.nan
    k = df[df.f <= d]
    if not len(k): return np.nan
    k = k.sort_values("end").iloc[-1]
    return np.nan if (d - k.end).days > 550 else k.acc

D = Data(); A = D.A
FX = {t: build(t) for t in D.F}
spy = A["SPY"].pct_change(); rsp = A["RSP"].pct_change()
mdy = None
try:
    import yfinance as yf
    m = yf.download("MDY", start="2011-01-01", auto_adjust=True, progress=False)["Close"]; mdy = (m.iloc[:, 0] if m.ndim > 1 else m).pct_change()
except Exception as e:
    print("MDY download failed", e)

def panel(dates, universe):
    out = {}
    for d in dates:
        s = screen(D, d, "SP900_current" if universe == "MID" else "SP500_PIT")
        if universe == "MID":
            pit = set(D.members(d, "SP500_PIT")); s = s[~s.index.isin(pit)]
        s = s[(s.mcap > 5e8) & A.loc[d].reindex(s.index).notna()]
        sic = s.sic.fillna(0); s = s[~((sic >= 6000) & (sic <= 6799))]
        h = A.loc[:d]
        mom = (h.iloc[-22] / h.iloc[-253] - 1).reindex(s.index) if len(h) > 253 else pd.Series(np.nan, index=s.index)
        out[d] = pd.DataFrame({"acc": pd.Series({t: asof(FX.get(t), d) for t in s.index}), "sector": s.sector, "mom": mom, "mcap": s.mcap})
    return out

cache = f"{HERE}/data/accruals_panels.pkl"
if os.path.exists(cache):
    PQ, PM, PMID = pickle.load(open(cache, "rb"))
else:
    PQ = panel(rebal_dates(D, 3), "PIT"); PM = panel(rebal_dates(D, 1), "PIT"); PMID = panel(rebal_dates(D, 3), "MID")
    os.makedirs(f"{HERE}/data", exist_ok=True); pickle.dump((PQ, PM, PMID), open(cache, "wb"))
print("mid-cap eligible w/ accruals:", {str(d.date()): int(x.acc.notna().sum()) for d, x in list(PMID.items())[::12]}, flush=True)

def backtest(picks_by_date, cost=0.001):
    nav = []; idx = []; wprev = None; traded = 0.0; level = 1.0; dates = list(picks_by_date)
    for i, d in enumerate(dates):
        end = dates[i + 1] if i + 1 < len(dates) else A.index[-1]
        picks = [t for t in picks_by_date[d] if t in A.columns]
        if not picks: continue
        seg = A.loc[d:end, picks].ffill(); rel = seg / seg.iloc[0]; path = rel.mean(1)
        wnew = pd.Series(1 / len(picks), index=picks)
        tr = wnew.sub(wprev, fill_value=0).abs().sum() if wprev is not None else 1.0
        traded += tr; level *= (1 - cost * tr); p = level * path
        if idx: p = p.iloc[1:]
        idx += list(p.index); nav += list(p.values); level = p.iloc[-1]
        wl = rel.iloc[-1]; wprev = wl / wl.sum()
    e = pd.Series(nav, index=idx); yrs = (e.index[-1] - e.index[0]).days / 365.25
    return e.pct_change().dropna(), traded / 2 / yrs

def lowq(P, q=0.2, sector_neutral=False, combo=False, lag=0):
    out = {}; ds = list(P)
    for i, d in enumerate(ds):
        if i - lag < 0: continue
        x = P[ds[i - lag]].dropna(subset=["acc"])
        x = x[x.index.isin(P[d].index)] if lag else x
        if len(x) < 30: continue
        if combo:
            x = x.dropna(subset=["mom"]); sc = (x.acc.rank(pct=True, ascending=False) + x.mom.rank(pct=True)) / 2
            out[d] = sc[sc.rank(pct=True) > 1 - q].index.tolist()
        elif sector_neutral:
            pk = []
            for s, g in x.groupby("sector"):
                if len(g) >= 5: pk += g.acc[g.acc.rank(pct=True) <= q].index.tolist()
            out[d] = pk
        else:
            out[d] = x.acc[x.acc.rank(pct=True) <= q].index.tolist()
    return out

def allnames(P):
    return {d: x.dropna(subset=["acc"]).index.tolist() for d, x in P.items() if x.acc.notna().sum() >= 30}

rows = []
def rep(name, r, turn, bench, bname, r25=None):
    for lab, per in [("IS", IS), ("OOS", OOS), ("Full", ("2012-01-01", "2100-01-01"))]:
        s = sub(r, per); b = bench.reindex(s.index).fillna(0)
        m, t, p, n = hac_mean(s - b); a = perf(s, 252, bench=b); bb = perf(b, 252); sp = perf(spy.reindex(s.index), 252)
        row = dict(strategy=name, period=lab, compare=bname, CAGR=a["CAGR"], Sharpe=a["Sharpe"], MaxDD=a["MaxDD"], hit_rate_vs_bench_monthly=a["hit_rate_vs_bench_monthly"],
                   turnover_per_yr=turn, cmp_CAGR=bb["CAGR"], cmp_Sharpe=bb["Sharpe"], cmp_MaxDD=bb["MaxDD"], SPY_CAGR=sp["CAGR"], SPY_Sharpe=sp["Sharpe"], SPY_MaxDD=sp["MaxDD"],
                   excess_ann_pct=m * 252 * 100, hac_t=t, hac_p=p)
        if r25 is not None:
            s25 = sub(r25, per); row["excess_ann_pct_25bp"] = hac_mean(s25 - bench.reindex(s25.index).fillna(0))[0] * 252 * 100
        rows.append(row)

zero = pd.Series(0.0, index=A.index)
# H2 reference (quarterly, same as Phase 3)
h2 = lowq(PQ); r_h2, t_h2 = backtest(h2); r_h2_25, _ = backtest(h2, 0.0025)
rep("H2 reference (quarterly low-accrual quintile)", r_h2, t_h2, rsp, "RSP", r_h2_25)
rep("H2 reference (quarterly low-accrual quintile)", r_h2, t_h2, spy, "SPY", r_h2_25)
# F1
f1 = lowq(PQ, sector_neutral=True); r1, t1 = backtest(f1); r1_25, _ = backtest(f1, 0.0025)
rep("F1 sector-neutral low accruals", r1, t1, rsp, "RSP", r1_25); rep("F1 sector-neutral low accruals", r1, t1, spy, "SPY", r1_25)
# F2 beta hedge
def hedge(r, cost_h=0.0002):
    df = pd.concat([r, spy], axis=1).dropna(); df.columns = ["p", "m"]
    me = df.index.to_series().groupby(df.index.to_period("M")).last()
    beta = {}
    for d in me:
        w = df.loc[:d].iloc[-252:]
        if len(w) >= 126: beta[d] = w.p.cov(w.m) / w.m.var()
    b = pd.Series(beta).reindex(df.index).ffill().shift(1)
    hr = df.p - b * df.m - b.diff().abs().fillna(0) * cost_h
    return hr.dropna(), b
r2, beta2 = hedge(r_h2); r2_25, _ = hedge(r_h2_25)
rep("F2 SPY-beta-hedged low accruals", r2, t_h2, zero, "zero (hedged)", r2_25)
# F3 combo
f3 = lowq(PQ, combo=True); r3, t3 = backtest(f3); r3_25, _ = backtest(f3, 0.0025)
rep("F3 low accruals + 12-1 momentum", r3, t3, rsp, "RSP", r3_25); rep("F3 low accruals + 12-1 momentum", r3, t3, spy, "SPY", r3_25)
# F4 monthly
f4 = lowq(PM); r4, t4 = backtest(f4); r4_25, _ = backtest(f4, 0.0025)
rep("F4 monthly-rebalanced low accruals", r4, t4, rsp, "RSP", r4_25); rep("F4 monthly-rebalanced low accruals", r4, t4, spy, "SPY", r4_25)
# F5 mid-caps
f5 = lowq(PMID); r5, t5 = backtest(f5); r5_25, _ = backtest(f5, 0.0025)
uni5, tu5 = backtest(allnames(PMID)); uni5_25, _ = backtest(allnames(PMID), 0.0025)
rows_before = len(rows)
rep("F5 mid-cap low accruals", r5, t5, uni5, "mid-cap universe EW", None)
for rr in rows[rows_before:]:
    s25 = sub(r5_25, IS if rr["period"] == "IS" else OOS if rr["period"] == "OOS" else ("2012-01-01", "2100-01-01"))
    rr["excess_ann_pct_25bp"] = hac_mean(s25 - uni5_25.reindex(s25.index))[0] * 252 * 100
rep("F5 mid-cap low accruals", r5, t5, spy, "SPY", r5_25)
if mdy is not None: rep("F5 mid-cap low accruals", r5, t5, mdy, "MDY", r5_25)
rep("F5 mid-cap universe EW (benchmark)", uni5, tu5, spy, "SPY")

# placebos: random 20% from the same pool (300 draws)
rng = np.random.default_rng(99)
def rand_oos(P, bench, n=300):
    v = []
    for _ in range(n):
        pk = {d: list(rng.choice(x.dropna(subset=["acc"]).index.values, size=max(1, int(round(x.acc.notna().sum() * 0.2))), replace=False)) for d, x in P.items() if x.acc.notna().sum() >= 30}
        r, _ = backtest(pk); v.append(sub(r - bench.reindex(r.index).fillna(0), OOS).mean() * 252 * 100)
    return np.array(v)
def real(name, cmp):
    return [r for r in rows if r["strategy"] == name and r["compare"] == cmp and r["period"] == "OOS"][0]["excess_ann_pct"]
pl_pit = rand_oos(PQ, rsp); pl_mid = rand_oos(PMID, uni5)
placebo = {k: dict(real=real(n, c), pctile=float((pl < real(n, c)).mean()), p05=float(np.percentile(pl, 5)), p95=float(np.percentile(pl, 95)))
           for k, n, c, pl in [("F1", "F1 sector-neutral low accruals", "RSP", pl_pit), ("F3", "F3 low accruals + 12-1 momentum", "RSP", pl_pit),
                               ("F4", "F4 monthly-rebalanced low accruals", "RSP", pl_pit), ("F5", "F5 mid-cap low accruals", "mid-cap universe EW", pl_mid)]}

# descriptive: sector weights and signal decay (lagged signal, k quarters)
secw = pd.DataFrame({d: PQ[d].loc[[t for t in h2[d] if t in PQ[d].index], "sector"].value_counts(normalize=True) for d in h2}).T.fillna(0)
uniw = pd.DataFrame({d: PQ[d].dropna(subset=["acc"]).sector.value_counts(normalize=True) for d in h2}).T.fillna(0)
sect = pd.DataFrame({"H2_weight_avg": secw.mean(), "universe_weight_avg": uniw.reindex(columns=secw.columns).mean()}).sort_values("H2_weight_avg", ascending=False)
sect.to_csv(f"{RES}/accruals_sector_weights.csv")
decay = []
for k in range(0, 5):
    rk, _ = backtest(lowq(PQ, lag=k))
    decay.append(dict(signal_lag_quarters=k, full_excess_vs_RSP_pct=hac_mean(sub(rk - rsp.reindex(rk.index), ("2013-01-01", "2100-01-01")))[0] * 25200,
                      t=hac_mean(sub(rk - rsp.reindex(rk.index), ("2013-01-01", "2100-01-01")))[1]))
pd.DataFrame(decay).to_csv(f"{RES}/accruals_decay.csv", index=False)

R = pd.DataFrame(rows); R.to_csv(f"{RES}/accruals_followup.csv", index=False)
# primary tests
def g(name, cmp, per, col):
    return float(R[(R["strategy"] == name) & (R["compare"] == cmp) & (R["period"] == per)][col].iloc[0])
spec = [("F1", "F1 sector-neutral low accruals", "RSP"), ("F2", "F2 SPY-beta-hedged low accruals", "zero (hedged)"), ("F3", "F3 low accruals + 12-1 momentum", "RSP"),
        ("F4", "F4 monthly-rebalanced low accruals", "RSP"), ("F5", "F5 mid-cap low accruals", "mid-cap universe EW")]
PT = pd.DataFrame([dict(id=i, hyp=n, compare=c, p=g(n, c, "OOS", "hac_p"), t=g(n, c, "OOS", "hac_t"), eff_is=g(n, c, "IS", "excess_ann_pct"),
                        eff_oos=g(n, c, "OOS", "excess_ann_pct"), eff_oos_25bp=g(n, c, "OOS", "excess_ann_pct_25bp")) for i, n, c in spec])
PT["q_BH"] = bh(PT.p); PT["p_Bonferroni"] = bonf(PT.p)
prev = pd.read_csv(f"{RES}/primary_tests.csv")
try:
    import subprocess, io
    a = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", HERE, "show", "origin/state-signals:results/ALL_HYPOTHESES_ranked.csv"]).decode()))
    v = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", VSB, "show", "HEAD:results/hyp_all_tests.csv"]).decode()))
    allp = np.concatenate([PT.p.values, prev.p.values, a.p.values, v.p.values]); PT["q_BH_pooled"] = bh(allp)[:5]; PT["pooled_n"] = len(allp)
except Exception as e:
    print("pooled skipped", e)
PT["pass"] = (PT.q_BH < 0.05) & (np.sign(PT.eff_is) == np.sign(PT.eff_oos)) & (PT.eff_oos > 0) & (PT.eff_oos_25bp > 0)
PT.to_csv(f"{RES}/accruals_primary_tests.csv", index=False)
json.dump(dict(placebo=placebo, beta_median=float(beta2.median()), beta_last=float(beta2.dropna().iloc[-1])), open(f"{RES}/accruals_extra.json", "w"), indent=1)

fig, ax = plt.subplots(2, 1, figsize=(11, 9))
for k, s in [("H2 low accruals", r_h2), ("F1 sector-neutral", r1), ("F3 + momentum", r3), ("F4 monthly", r4), ("RSP", rsp.reindex(r_h2.index)), ("SPY", spy.reindex(r_h2.index))]:
    ax[0].plot((1 + s.fillna(0)).cumprod(), label=k, ls="--" if k in ("RSP", "SPY") else "-")
ax[0].set_yscale("log"); ax[0].axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax[0].legend(); ax[0].grid(alpha=.3); ax[0].set_title("PIT S&P 500 ex-financials, net 10 bp/side")
for k, s in [("F2 SPY-hedged low accruals", r2), ("F5 mid-cap low accruals minus mid-cap EW", (r5 - uni5.reindex(r5.index)).dropna()), ("H2 minus RSP", (r_h2 - rsp.reindex(r_h2.index)).dropna())]:
    ax[1].plot((1 + s).cumprod(), label=k)
ax[1].axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax[1].axhline(1, color="k", lw=.5); ax[1].legend(); ax[1].grid(alpha=.3); ax[1].set_title("Long-short / hedged versions, growth of $1")
fig.tight_layout(); fig.savefig(f"{CH}/accruals_followup.png", dpi=120)
pd.set_option("display.width", 260)
print(R[R.period != "Full"].round(3).to_string()); print(PT.round(4).to_string()); print(json.dumps(placebo, indent=1)); print(sect.round(3).to_string()); print(pd.DataFrame(decay).round(3).to_string())
