"""H1 gross profitability and H2 accruals in the point-in-time S&P 500 (implements PREREGISTRATION.md).
Reuses the survivorship-fixed data pipeline of value-screen-backtest (prices, PIT membership, SIC, SEC companyfacts).
Usage: python claude_review/factors.py /path/to/value-screen-backtest   (after its fetch_*.py scripts have run with the
extra tags GrossProfit, CostOfRevenue, CostOfGoodsAndServicesSold, CostOfGoodsSold, Assets added to TAGS)."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib_stats import perf, hac_mean, sharpe_diff_test, IS, OOS, sub
VSB = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "../value-screen-backtest")
os.chdir(VSB); sys.path.insert(0, VSB)
from engine import Data, screen, rebal_dates
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RES = f"{HERE}/results"; CH = f"{HERE}/charts"; os.makedirs(RES, exist_ok=True); os.makedirs(CH, exist_ok=True)
COST = 0.0010

REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"]
COGS = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"]


def annual_flow(j, tags):
    rows = []
    for tg in tags:
        for r in j.get(tg, []):
            if "start" not in r or not r.get("form", "").startswith("10-K"): continue
            dur = (pd.Timestamp(r["end"]) - pd.Timestamp(r["start"])).days
            if 350 <= dur <= 380: rows.append((pd.Timestamp(r["end"]), pd.Timestamp(r["filed"]), r["val"], tags.index(tg)))
    if not rows: return None
    d = pd.DataFrame(rows, columns=["end", "filed", "val", "pri"])
    # first-filed value per fiscal-year end; within the same filing prefer the earlier tag in the list
    return d.sort_values(["filed", "pri"]).drop_duplicates("end", keep="first").set_index("end")[["filed", "val"]]


def fy_instant(j, tag="Assets"):
    rows = [(pd.Timestamp(r["end"]), pd.Timestamp(r["filed"]), r["val"]) for r in j.get(tag, [])
            if "start" not in r and r.get("form", "").startswith("10-K")]
    if not rows: return None
    return pd.DataFrame(rows, columns=["end", "filed", "val"]).sort_values("filed").drop_duplicates("end", keep="first").set_index("end")


def build(t):
    f = f"data/facts/{t}.json"
    if not os.path.exists(f): return None
    j = json.load(open(f))
    gp = annual_flow(j, ["GrossProfit"]); rev = annual_flow(j, REV); cogs = annual_flow(j, COGS)
    ni = annual_flow(j, ["NetIncomeLoss"]); cfo = annual_flow(j, ["NetCashProvidedByUsedInOperatingActivities"]); at = fy_instant(j)
    if at is None: return None
    ends = sorted(set(at.index))
    out = []
    for i, e in enumerate(ends):
        a = at.loc[e]; row = dict(end=e, assets=a.val, f_a=a.filed)
        if gp is not None and e in gp.index:
            row.update(gp=gp.loc[e].val, f_gp=gp.loc[e].filed)
        elif rev is not None and cogs is not None and e in rev.index and e in cogs.index:
            row.update(gp=rev.loc[e].val - cogs.loc[e].val, f_gp=max(rev.loc[e].filed, cogs.loc[e].filed))
        if ni is not None and cfo is not None and e in ni.index and e in cfo.index:
            prev = [x for x in ends if 330 <= (e - x).days <= 400]
            if prev:
                p = at.loc[prev[-1]]
                row.update(acc=(ni.loc[e].val - cfo.loc[e].val) / ((a.val + p.val) / 2),
                           f_acc=max(ni.loc[e].filed, cfo.loc[e].filed, a.filed, p.filed))
        out.append(row)
    return pd.DataFrame(out)


def asof(df, d, col, fcol):
    if df is None or col not in df: return np.nan
    k = df[(df[fcol] <= d) & df[col].notna()]
    if not len(k): return np.nan
    k = k.sort_values("end").iloc[-1]
    if (d - k.end).days > 550: return np.nan
    return k[col]


D = Data()
names = set(D.F.keys())
FX = {t: build(t) for t in names}
print("firms with GP/A or accrual data", sum(x is not None for x in FX.values()), flush=True)
A = D.A
reb = [d for d in rebal_dates(D, 3)]
signals = {}
for d in reb:
    s = screen(D, d, "SP500_PIT")
    s = s[(s.mcap > 5e8) & A.loc[d].reindex(s.index).notna()]
    sic = s.sic.fillna(0)
    s = s[~((sic >= 6000) & (sic <= 6799))]
    g = pd.Series({t: asof(FX.get(t), d, "gp", "f_gp") / asof(FX.get(t), d, "assets", "f_a") if FX.get(t) is not None else np.nan for t in s.index})
    a = pd.Series({t: asof(FX.get(t), d, "acc", "f_acc") for t in s.index})
    signals[d] = pd.DataFrame({"gpa": g, "acc": a})
cov = pd.DataFrame({d: dict(eligible=len(x), gpa=x.gpa.notna().sum(), acc=x.acc.notna().sum()) for d, x in signals.items()}).T
cov.to_csv(f"{RES}/factor_coverage.csv"); print(cov.iloc[::8], flush=True)

Aff = A.copy()


def backtest(picks_by_date):
    """Equal weight at each rebalance, buy-and-hold within the quarter; a name whose price series ends is held at its
    last price (cash). Costs 10 bp per side on traded notional. Returns daily net returns and annual turnover."""
    nav = []; idx = []; wprev = None; traded_total = 0.0; level = 1.0
    dates = list(picks_by_date)
    for i, d in enumerate(dates):
        end = dates[i + 1] if i + 1 < len(dates) else A.index[-1]
        picks = [t for t in picks_by_date[d] if t in A.columns]
        if not picks: continue
        seg = A.loc[d:end, picks].ffill()
        rel = seg / seg.iloc[0]
        path = rel.mean(1)
        wnew = pd.Series(1 / len(picks), index=picks)
        tr = wnew.sub(wprev, fill_value=0).abs().sum() if wprev is not None else 1.0
        traded_total += tr
        level *= (1 - COST * tr)
        p = level * path
        if idx:  # avoid duplicating the rebalance day
            p = p.iloc[1:]
        idx += list(p.index); nav += list(p.values)
        level = p.iloc[-1]
        wl = rel.iloc[-1]; wprev = wl / wl.sum()
    e = pd.Series(nav, index=idx)
    r = e.pct_change().dropna()
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return r, traded_total / 2 / yrs


def quint(col, q, low=False):
    out = {}
    for d, x in signals.items():
        v = x[col].dropna()
        if len(v) < 50: continue
        rk = v.rank(pct=True)
        sel = rk <= q if low else rk > 1 - q
        out[d] = v[sel].index.tolist()
    return out


spy = A["SPY"].pct_change(); rsp = A["RSP"].pct_change()
rows = []; curves = {}
def rep(name, r, turn, bench, bname, family=True):
    for lab, per in [("IS", IS), ("OOS", OOS), ("Full", ("2012-01-01", "2100-01-01"))]:
        s = sub(r, per); b = bench.reindex(s.index)
        m, t, p, n = hac_mean(s - b); sd, sdp, _ = sharpe_diff_test(s, b)
        a = perf(s, 252, bench=b); bb = perf(b, 252); sp = perf(spy.reindex(s.index), 252)
        rows.append(dict(strategy=name, period=lab, compare=bname, CAGR=a["CAGR"], Vol=a["Vol"], Sharpe=a["Sharpe"], MaxDD=a["MaxDD"],
                         hit_rate_vs_bench_monthly=a["hit_rate_vs_bench_monthly"], turnover_per_yr=turn,
                         cmp_CAGR=bb["CAGR"], cmp_Sharpe=bb["Sharpe"], cmp_MaxDD=bb["MaxDD"], SPY_CAGR=sp["CAGR"], SPY_Sharpe=sp["Sharpe"], SPY_MaxDD=sp["MaxDD"],
                         excess_ann_pct=m * 252 * 100, hac_t=t, hac_p=p, sharpe_diff=sd, sharpe_diff_p=sdp, n=n))

top_gpa = quint("gpa", 0.2); bot_gpa = quint("gpa", 0.2, low=True)
low_acc = quint("acc", 0.2, low=True); high_acc = quint("acc", 0.2)
r1, t1 = backtest(top_gpa); r1b, _ = backtest(bot_gpa)
r2, t2 = backtest(low_acc); r2b, _ = backtest(high_acc)
rep("H1 GP/A top quintile EW", r1, t1, spy, "SPY"); rep("H1 GP/A top quintile EW", r1, t1, rsp, "RSP")
rep("H1 spread top-bottom GP/A", r1 - r1b.reindex(r1.index), np.nan, pd.Series(0.0, index=r1.index), "zero")
rep("H2 low-accrual quintile EW", r2, t2, spy, "SPY"); rep("H2 low-accrual quintile EW", r2, t2, rsp, "RSP")
rep("H2 spread low-high accruals", r2 - r2b.reindex(r2.index), np.nan, pd.Series(0.0, index=r2.index), "zero")
curves = {"H1 GP/A top quintile": r1, "H2 low accruals": r2, "SPY": spy.reindex(r1.index), "RSP": rsp.reindex(r1.index)}

# P3 random quintile placebo (OOS excess vs SPY, annualised)
rng = np.random.default_rng(7)
def rand_dist(col, n=500):
    vals = []
    for _ in range(n):
        pk = {}
        for d, x in signals.items():
            v = x[col].dropna()
            if len(v) < 50: continue
            pk[d] = list(rng.choice(v.index.values, size=int(round(len(v) * 0.2)), replace=False))
        r, _ = backtest(pk); o = sub(r - spy.reindex(r.index), OOS)
        vals.append(o.mean() * 252 * 100)
    return np.array(vals)
d1 = rand_dist("gpa"); d2 = rand_dist("acc")
def real_oos(name):
    return [x for x in rows if x["strategy"] == name and x["period"] == "OOS" and x["compare"] == "SPY"][0]["excess_ann_pct"]
p3 = dict(H1_real=real_oos("H1 GP/A top quintile EW"), H1_rand_p05=float(np.percentile(d1, 5)), H1_rand_p95=float(np.percentile(d1, 95)),
          H1_pctile=float((d1 < real_oos("H1 GP/A top quintile EW")).mean()),
          H2_real=real_oos("H2 low-accrual quintile EW"), H2_rand_p05=float(np.percentile(d2, 5)), H2_rand_p95=float(np.percentile(d2, 95)),
          H2_pctile=float((d2 < real_oos("H2 low-accrual quintile EW")).mean()))
json.dump(p3, open(f"{RES}/factors_placebo.json", "w"), indent=1)
R = pd.DataFrame(rows); R.to_csv(f"{RES}/factors.csv", index=False)
fig, ax = plt.subplots(figsize=(11, 5.5))
for k, s in curves.items(): ax.plot((1 + s.fillna(0)).cumprod(), label=k, ls="--" if k in ("SPY", "RSP") else "-")
ax.set_yscale("log"); ax.axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax.legend(); ax.grid(alpha=.3)
ax.set_title("Point-in-time S&P 500 ex-financials: GP/A top quintile and low-accrual quintile (net 10 bp/side)")
fig.tight_layout(); fig.savefig(f"{CH}/factors_equity.png", dpi=120)
pd.set_option("display.width", 250); print(R.round(3).to_string()); print(json.dumps(p3, indent=1))
