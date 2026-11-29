"""G1: point-in-time mid-cap low-accruals test (implements PREREGISTRATION_PIT_MIDCAP.md). Research only.
Universe defined from SEC XBRL frames (public float rank 501-1000), so it includes firms that later disappeared."""
import os, sys, json, time, pickle
import numpy as np, pandas as pd, requests
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib_stats import perf, hac_mean, IS, OOS, sub, bh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
CACHE = f"{HERE}/data/sec_frames"; os.makedirs(CACHE, exist_ok=True); RES = f"{HERE}/results"; CH = f"{HERE}/charts"
MINPX = float(os.environ.get("MINPX", "0"))   # 0 = as pre-registered; 1 = data-quality fix (drop sub-$1 prices = ticker mismatches)
SUF = "" if MINPX == 0 else f"_minpx{MINPX:g}"
UA = {"User-Agent": "academic-replication research-contact@example.org"}

def get(url, path):
    if os.path.exists(path): return json.load(open(path))
    for i in range(5):
        r = requests.get(url, headers=UA, timeout=120); time.sleep(0.15)
        if r.status_code == 200: json.dump(r.json(), open(path, "w")); return r.json()
        if r.status_code == 404: json.dump({"data": []}, open(path, "w")); return {"data": []}
        time.sleep(2 + 2 * i)
    raise RuntimeError(url)

def frames(tax, tag, unit, periods):
    out = []
    for p in periods:
        j = get(f"https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/{unit}/{p}.json", f"{CACHE}/{tag}_{p}.json")
        for x in j.get("data", []): out.append(dict(cik=x["cik"], end=pd.Timestamp(x["end"]), start=pd.Timestamp(x["start"]) if "start" in x else pd.NaT, val=x["val"], name=x.get("entityName")))
    return pd.DataFrame(out)

YRS = range(2008, 2027)
inst_p = [f"CY{y}Q{q}I" for y in YRS for q in range(1, 5)]
PF = frames("dei", "EntityPublicFloat", "USD", inst_p).drop_duplicates(["cik", "end"])
NI = frames("us-gaap", "NetIncomeLoss", "USD", [f"CY{y}" for y in YRS]).drop_duplicates(["cik", "end"])
CF = frames("us-gaap", "NetCashProvidedByUsedInOperatingActivities", "USD", [f"CY{y}" for y in YRS]).drop_duplicates(["cik", "end"])
AT = frames("us-gaap", "Assets", "USD", inst_p).drop_duplicates(["cik", "end"])
print("frames rows", len(PF), len(NI), len(CF), len(AT), flush=True)

# accruals per (cik, fiscal-year end)
fl = NI.merge(CF[["cik", "end", "val"]], on=["cik", "end"], suffixes=("_ni", "_cf"))
AT = AT.sort_values(["cik", "end"])
def assets_near(cik_at, e, tol=12):
    k = cik_at[(cik_at.end - e).abs() <= pd.Timedelta(days=tol)]
    return k.val.iloc[0] if len(k) else np.nan
atg = {c: g for c, g in AT.groupby("cik")}
acc = []
for r in fl.itertuples():
    g = atg.get(r.cik)
    if g is None: continue
    a1 = assets_near(g, r.end); a0 = assets_near(g, r.end - pd.DateOffset(years=1))
    if np.isfinite(a1) and np.isfinite(a0) and a1 + a0 > 0:
        acc.append(dict(cik=r.cik, end=r.end, acc=(r.val_ni - r.val_cf) / ((a1 + a0) / 2)))
ACC = pd.DataFrame(acc)

tick = get("https://www.sec.gov/files/company_tickers.json", f"{CACHE}/company_tickers.json")
cik2t = {}
for v in tick.values(): cik2t.setdefault(int(v["cik_str"]), v["ticker"].replace(".", "-"))

form = [pd.Timestamp(y, 7, 1) for y in range(2012, 2027)]
bands = {}
for d in form:
    cut = d - pd.Timedelta(days=120)
    pf = PF[PF.end <= cut].sort_values("end").groupby("cik").tail(1)
    pf = pf[pf.end >= cut - pd.Timedelta(days=550)]
    pf = pf.sort_values("val", ascending=False).reset_index(drop=True)
    band = pf.iloc[500:1000].copy()
    a = ACC[ACC.end <= cut].sort_values("end").groupby("cik").tail(1)
    a = a[a.end >= cut - pd.Timedelta(days=550)]
    band = band.merge(a[["cik", "acc"]], on="cik", how="left")
    band["ticker"] = band.cik.map(cik2t)
    bands[d] = band
allcik = sorted({c for b in bands.values() for c in b.cik})
print("unique band firms", len(allcik), flush=True)

# SIC for band firms
SICP = f"{CACHE}/sic.json"; sic = json.load(open(SICP)) if os.path.exists(SICP) else {}
for i, c in enumerate(allcik):
    if str(c) in sic: continue
    try:
        j = requests.get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", headers=UA, timeout=60).json(); sic[str(c)] = j.get("sic")
    except Exception: sic[str(c)] = None
    time.sleep(0.12)
    if i % 200 == 0: json.dump(sic, open(SICP, "w"))
json.dump(sic, open(SICP, "w"))

# prices
PP = f"{HERE}/data/pit_midcap_prices.parquet"
tks = sorted({t for b in bands.values() for t in b.ticker.dropna()}) + ["SPY", "MDY", "RSP"]
if not os.path.exists(PP):
    import yfinance as yf
    parts = []
    for i in range(0, len(tks), 200):
        x = yf.download(tks[i:i + 200], start="2012-06-01", auto_adjust=True, progress=False, threads=True)["Close"]
        parts.append(x); time.sleep(2)
    pd.concat(parts, axis=1).to_parquet(PP)
P = pd.read_parquet(PP).sort_index(); P = P.loc[:, ~P.columns.duplicated()]
P = P.loc[:, P.notna().sum() > 0]

def is_fin(c):
    s = sic.get(str(c))
    try: s = int(s)
    except Exception: return False
    return 6000 <= s <= 6799

rows_cov = []; pools = {}
for d, b in bands.items():
    b = b[~b.cik.map(is_fin) & b.acc.notna()].copy()
    td = P.index[P.index >= d]
    if not len(td): continue
    d0 = td[0]
    b["priced"] = b.ticker.isin(P.columns) & b.ticker.map(lambda t: t in P.columns and pd.notna(P.at[d0, t]) and P.at[d0, t] >= MINPX)
    b["lowq"] = b.acc.rank(pct=True) <= 0.2   # quintile on ALL band firms incl. unpriced (for the survivorship bound)
    b["lowq_priced"] = False
    b.loc[b.priced, "lowq_priced"] = b.loc[b.priced, "acc"].rank(pct=True) <= 0.2   # G1 portfolio: quintile of priced firms (as pre-registered)
    rows_cov.append(dict(formation=str(d.date()), band_nonfin_with_acc=len(b), priced=int(b.priced.sum()),
                         priced_share_lowq=b[b.lowq].priced.mean(), priced_share_rest=b[~b.lowq].priced.mean()))
    pools[d0] = b
COV = pd.DataFrame(rows_cov); COV.to_csv(f"{RES}/pit_midcap_coverage{SUF}.csv", index=False); print(COV.round(3).to_string(), flush=True)

def backtest(picks, cost=0.001):
    nav = []; idx = []; wprev = None; traded = 0.0; level = 1.0; ds = list(picks)
    for i, d in enumerate(ds):
        end = ds[i + 1] if i + 1 < len(ds) else P.index[-1]
        pk = [t for t in picks[d] if t in P.columns and pd.notna(P.at[d, t])]
        if not pk: continue
        seg = P.loc[d:end, pk].ffill(); rel = seg / seg.iloc[0]; path = rel.mean(1)
        wn = pd.Series(1 / len(pk), index=pk); tr = wn.sub(wprev, fill_value=0).abs().sum() if wprev is not None else 1.0
        traded += tr; level *= (1 - cost * tr); p = level * path
        if idx: p = p.iloc[1:]
        idx += list(p.index); nav += list(p.values); level = p.iloc[-1]; wl = rel.iloc[-1]; wprev = wl / wl.sum()
    e = pd.Series(nav, index=idx); return e.pct_change().dropna(), traded / 2 / ((e.index[-1] - e.index[0]).days / 365.25)

low = {d: b[b.lowq_priced].ticker.tolist() for d, b in pools.items()}
# descriptive: biggest contributors per cohort (top 3 holding-period returns in the low-accrual basket)
_ds = list(pools); _top = []
for _i, _d in enumerate(_ds):
    _e = _ds[_i + 1] if _i + 1 < len(_ds) else P.index[-1]
    _r = (P.loc[_d:_e, low[_d]].ffill().iloc[-1] / P.loc[_d, low[_d]] - 1).dropna().sort_values(ascending=False)
    for _t, _v in _r.head(3).items(): _top.append(dict(formation=str(_d.date()), ticker=_t, ret=_v, n=len(_r), cohort_mean=_r.mean(), cohort_median=_r.median()))
pd.DataFrame(_top).to_csv(f"{RES}/pit_midcap_top_contributors{SUF}.csv", index=False)
allp = {d: b[b.priced].ticker.tolist() for d, b in pools.items()}
rL, tL = backtest(low); rU, tU = backtest(allp); rL25, _ = backtest(low, 0.0025); rU25, _ = backtest(allp, 0.0025)
spy = P["SPY"].pct_change(); mdy = P["MDY"].pct_change()
rows = []
for lab, per in [("IS", IS), ("OOS", OOS), ("Full", ("2012-01-01", "2100-01-01"))]:
    s = sub(rL, per); u = rU.reindex(s.index).fillna(0); d = s - u
    m, t, p, n = hac_mean(d); s25 = sub(rL25, per); m25 = hac_mean(s25 - rU25.reindex(s25.index).fillna(0))[0]
    a = perf(s, 252, bench=u); bu = perf(u, 252); bs = perf(spy.reindex(s.index), 252); bm = perf(mdy.reindex(s.index), 252)
    rows.append(dict(period=lab, start=str(s.index[0].date()), CAGR=a["CAGR"], Sharpe=a["Sharpe"], MaxDD=a["MaxDD"], hit_vs_band=a["hit_rate_vs_bench_monthly"], turnover=tL,
                     band_CAGR=bu["CAGR"], band_Sharpe=bu["Sharpe"], band_MaxDD=bu["MaxDD"], SPY_CAGR=bs["CAGR"], SPY_Sharpe=bs["Sharpe"], SPY_MaxDD=bs["MaxDD"],
                     MDY_CAGR=bm["CAGR"], excess_vs_band_pct=m * 25200, t=t, p=p, excess_25bp_pct=m25 * 25200,
                     excess_vs_SPY_pct=hac_mean(s - spy.reindex(s.index))[0] * 25200, t_vs_SPY=hac_mean(s - spy.reindex(s.index))[1]))
R = pd.DataFrame(rows); R.to_csv(f"{RES}/pit_midcap{SUF}.csv", index=False)

# survivorship break-even: yearly return X for unpriced low-q firms (unpriced rest earn band avg) that kills the OOS edge.
# OOS edge per formation-year cohort, approximate with annual holding-period returns.
yr = []
for i, (d, b) in enumerate(pools.items()):
    end = list(pools)[i + 1] if i + 1 < len(pools) else P.index[-1]
    if end < pd.Timestamp("2019-01-01"): continue
    def hp(ts):
        ts = [t for t in ts if t in P.columns and pd.notna(P.at[d, t])]
        seg = P.loc[d:end, ts].ffill(); return (seg.iloc[-1] / seg.iloc[0] - 1).mean()
    lowp = b[b.lowq & b.priced]; lowu = b[b.lowq & ~b.priced]; allu = b[~b.priced]
    rl = hp(lowp.ticker); ru = hp(b[b.priced].ticker)
    yr.append(dict(formation=str(d.date()), n_low_priced=len(lowp), n_low_unpriced=len(lowu), n_band=len(b), n_unpriced=len(allu), ret_low_priced=rl, ret_band_priced=ru))
Y = pd.DataFrame(yr)
# full-quintile return if unpriced low firms earned X; band return if all unpriced earned band avg except low-unpriced earn X
def edge(X):
    lowr = (Y.ret_low_priced * Y.n_low_priced + X * Y.n_low_unpriced) / (Y.n_low_priced + Y.n_low_unpriced)
    bandr = (Y.ret_band_priced * (Y.n_band - Y.n_low_unpriced) + X * Y.n_low_unpriced) / Y.n_band
    return float((lowr - bandr).mean())
grid = np.linspace(-1, 0.5, 301); ev = np.array([edge(x) for x in grid])
be = float(grid[np.argmin(np.abs(ev))]) if (ev > 0).any() and (ev < 0).any() else (float("nan") if ev.min() > 0 else 0.5)
Y.to_csv(f"{RES}/pit_midcap_cohorts{SUF}.csv", index=False)

# placebo
rng = np.random.default_rng(5); pl = []
for _ in range(300):
    pk = {d: list(rng.choice(b[b.priced].ticker.values, size=max(1, int(round(b.priced.sum() * 0.2))), replace=False)) for d, b in pools.items()}
    r, _ = backtest(pk); pl.append(sub(r - rU.reindex(r.index).fillna(0), OOS).mean() * 25200)
pl = np.array(pl); real = float(R[R.period == "OOS"].excess_vs_band_pct.iloc[0])
extra = dict(breakeven_unpriced_low_return=be, edge_if_unpriced_low_minus100=edge(-1.0), edge_if_unpriced_low_minus50=edge(-0.5), edge_if_unpriced_low_equal_band=edge(float(Y.ret_band_priced.mean())),
             placebo_pctile=float((pl < real).mean()), placebo_p05=float(np.percentile(pl, 5)), placebo_p95=float(np.percentile(pl, 95)))
prev = pd.concat([pd.read_csv(f"{RES}/primary_tests.csv").p, pd.read_csv(f"{RES}/accruals_primary_tests.csv").p])
extra["p_OOS"] = float(R[R.period == "OOS"].p.iloc[0])
try:
    import subprocess, io
    a = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", HERE, "show", "origin/state-signals:results/ALL_HYPOTHESES_ranked.csv"]).decode()))
    v = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", os.environ.get("VSB_REPO", "/home/user/value-screen-backtest"), "show", "origin/main:results/hyp_all_tests.csv"]).decode()))
    allp_ = np.concatenate([[extra["p_OOS"]], prev.values, a.p.values, v.p.values]); extra["q_BH_pooled"] = float(bh(allp_)[0]); extra["pooled_n"] = len(allp_)
except Exception as e:
    print("pooled skipped", e)
json.dump(extra, open(f"{RES}/pit_midcap_extra{SUF}.json", "w"), indent=1)

fig, ax = plt.subplots(2, 1, figsize=(11, 8))
for k, s in [("Low-accrual quintile (PIT mid-cap band)", rL), ("Band equal-weight", rU.reindex(rL.index)), ("SPY", spy.reindex(rL.index)), ("MDY", mdy.reindex(rL.index))]:
    ax[0].plot((1 + s.fillna(0)).cumprod(), label=k, ls="--" if k in ("SPY", "MDY") else "-")
ax[0].set_yscale("log"); ax[0].axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax[0].legend(); ax[0].grid(alpha=.3)
ax[0].set_title("Point-in-time mid-cap band (public-float rank 501-1000, ex-fin), net 10 bp/side")
ax[1].plot((1 + (rL - rU.reindex(rL.index)).dropna()).cumprod(), label="low-accrual minus band EW"); ax[1].axhline(1, color="k", lw=.5)
ax[1].axvline(pd.Timestamp("2019-01-01"), color="gray", ls=":"); ax[1].legend(); ax[1].grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{CH}/pit_midcap{SUF}.png", dpi=120)
pd.set_option("display.width", 250); print(R.round(3).to_string()); print(json.dumps(extra, indent=1)); print(Y.round(3).to_string())
