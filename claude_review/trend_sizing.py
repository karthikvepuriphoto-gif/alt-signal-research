"""T1 cross-asset trend following (Faber 10-month rule) and T2 MSTR/BTC volatility sizing.
Implements PREREGISTRATION_TREND_SIZING.md exactly. Usage: python claude_review/trend_sizing.py
Prices: claude_review/data/trend_sizing_prices.csv (Yahoo adjusted closes, ~1 MB, committed); refresh with --download."""
import os, sys, json, io, subprocess
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib_stats import hac_mean, sharpe_diff_test, bh, bonf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RES = f"{HERE}/results"; CH = f"{HERE}/charts"; DATA = f"{HERE}/data/trend_sizing_prices.csv"
os.makedirs(RES, exist_ok=True); os.makedirs(CH, exist_ok=True)
TICK = ["SPY", "EFA", "IEF", "GLD", "DBC", "MSTR", "BTC-USD", "^IRX"]
if "--download" in sys.argv or not os.path.exists(DATA):
    import yfinance as yf
    yf.download(TICK, start="2000-01-01", auto_adjust=True, progress=False)["Close"].to_csv(DATA)
PX = pd.read_csv(DATA, index_col=0, parse_dates=True)
IRX = PX["^IRX"].dropna()
ETF = ["SPY", "EFA", "IEF", "GLD", "DBC"]
C_ETF, C_MSTR, C_BTC = 0.0005, 0.0010, 0.0015
rng = np.random.default_rng(2026)


def rf_for(idx):
    """Daily T-bill return for each date in idx: annual ^IRX yield accrued over the calendar days since the prior date."""
    y = IRX.reindex(IRX.index.union(idx)).ffill().reindex(idx) / 100
    gap = pd.Series(idx, index=idx).diff().dt.days.fillna(1).values
    return pd.Series(y.values * gap / 365.0, index=idx)


def simulate(R, rf, targets, cost):
    """R: daily simple returns (dates x assets); targets: dict date -> weight array (rest in T-bills).
    Trades at the close of each target date, cost per side on traded notional. Returns daily net returns and
    risky notional traded (fraction of NAV) per day."""
    A = R.values; F = rf.values; dates = R.index; n, k = A.shape
    h = np.zeros(k); c = 1.0; nav = np.empty(n); trd = np.zeros(n)
    for i in range(n):
        if i > 0:
            h = h * (1 + A[i]); c = c * (1 + F[i])
        if dates[i] in targets:
            v = h.sum() + c; new = np.asarray(targets[dates[i]], float) * v
            tc = np.abs(new - h).sum() * cost; trd[i] = np.abs(new - h).sum() / v
            v -= tc; new = np.asarray(targets[dates[i]], float) * v; c = v - new.sum(); h = new
        nav[i] = h.sum() + c
    s = pd.Series(nav, index=dates)
    r = s.pct_change(); r.iloc[0] = s.iloc[0] - 1
    return r, pd.Series(trd, index=dates)


def stats(r, rf, ppy, cmp=None, trd=None):
    r = r.dropna(); f = rf.reindex(r.index); ex = r - f
    eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25 + 1 / ppy
    m = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    out = dict(start=str(r.index[0].date()), end=str(r.index[-1].date()), CAGR=eq.iloc[-1] ** (1 / yrs) - 1,
               Vol=r.std() * np.sqrt(ppy), Sharpe=ex.mean() / ex.std() * np.sqrt(ppy), MaxDD=(eq / eq.cummax() - 1).min(),
               worst_month=m.min())
    if cmp is not None:
        mc = (1 + cmp.reindex(r.index)).groupby(r.index.to_period("M")).prod() - 1
        out["hit_rate_vs_cmp_monthly"] = float((m > mc).mean())
    if trd is not None:
        out["turnover_per_yr"] = float(trd.reindex(r.index).sum() / yrs)
    return out


rows = []


def report(test, name, r, cmp_r, cmp_name, rf, ppy, periods, trd=None):
    for lab, (a, b) in periods.items():
        s = r.loc[a:b].dropna(); c = cmp_r.reindex(s.index)
        if len(s) < 60: continue
        st = stats(s, rf, ppy, cmp=c, trd=trd); cs = stats(c, rf, ppy)
        f = rf.reindex(s.index)
        sd, sdp, _ = sharpe_diff_test(s - f, c - f, ppy=ppy)
        mm, t, p, n = hac_mean(s - c)
        rows.append(dict(test=test, strategy=name, period=lab, compare=cmp_name, **st,
                         cmp_CAGR=cs["CAGR"], cmp_Sharpe=cs["Sharpe"], cmp_MaxDD=cs["MaxDD"], cmp_worst_month=cs["worst_month"],
                         sharpe_diff=sd, sharpe_diff_p=sdp, mean_diff_ann_pct=mm * ppy * 100, nw_t=t, nw_p=p, n=n))


def get(test, name, period, cmp, col):
    x = [r for r in rows if r["test"] == test and r["strategy"] == name and r["period"] == period and r["compare"] == cmp]
    return x[0][col]


# =============================== T1 cross-asset trend ===============================
P = PX[ETF].dropna()
R1 = P.pct_change().fillna(0.0); rf1 = rf_for(P.index)
me = P.groupby(P.index.to_period("M")).tail(1)                       # month-end closes
me = me[me.index.to_period("M") < P.index[-1].to_period("M")]   # drop the unfinished current month
sma = me.rolling(10).mean()
SIG = (me > sma).astype(float).where(sma.notna())                     # 1 = hold, 0 = T-bills
nxt = {d: P.index[P.index.get_loc(d) + 1] for d in me.index if P.index.get_loc(d) + 1 < len(P.index)}
START1 = min(nxt[d] for d in SIG.dropna().index if nxt.get(d, pd.Timestamp(0)) >= pd.Timestamp("2007-01-01"))
R1s, rf1s = R1.loc[START1:], rf1.loc[START1:]
R1s.iloc[0] = 0.0


def t1_targets(sig):
    return {nxt[d]: 0.2 * sig.loc[d].values for d in sig.dropna().index if d in nxt and nxt[d] >= START1}


ew_t = {d: np.full(5, 0.2) for d in t1_targets(SIG)}
sf_t = {d: np.array([0.6, 0, 0.4, 0, 0]) for d in ew_t}
r_t1, tr_t1 = simulate(R1s, rf1s, t1_targets(SIG), C_ETF)
r_ew, tr_ew = simulate(R1s, rf1s, ew_t, C_ETF)
r_6040, tr_6040 = simulate(R1s, rf1s, sf_t, C_ETF)
r_spy, _ = simulate(R1s, rf1s, {START1: np.array([1.0, 0, 0, 0, 0])}, C_ETF)
PER1 = {"IS": ("2007-01-01", "2018-12-31"), "IS 2012-2018": ("2012-01-01", "2018-12-31"), "OOS": ("2019-01-01", "2100-01-01"),
        "Full": ("2007-01-01", "2100-01-01")}
report("T1", "T1 trend 10-month", r_t1, r_ew, "EW buy&hold", rf1s, 252, PER1, tr_t1)
report("T1", "T1 trend 10-month", r_t1, r_6040, "60/40", rf1s, 252, PER1, tr_t1)
report("T1", "T1 trend 10-month", r_t1, r_spy, "SPY", rf1s, 252, PER1, tr_t1)
report("T1", "EW buy&hold", r_ew, r_spy, "SPY", rf1s, 252, PER1, tr_ew)
report("T1", "60/40", r_6040, r_spy, "SPY", rf1s, 252, PER1, tr_6040)
frac_in = SIG.loc[SIG.index >= "2006-12-01"].mean().to_dict()

# placebo: each asset's monthly signal circularly shifted by 12-120 months
oos1 = R1s.index >= "2019-01-01"
def oos_sharpe(r, rf):
    ex = (r - rf)[oos1]; return ex.mean() / ex.std() * np.sqrt(252)
def oos_dd(r):
    e = (1 + r[oos1]).cumprod(); return (e / e.cummax() - 1).min()
real1 = oos_sharpe(r_t1, rf1s); S0 = SIG.dropna(); pl1 = []; pl1dd = []
for _ in range(1000):
    sh = S0.copy()
    for j, col in enumerate(sh.columns):
        sh[col] = np.roll(S0[col].values, rng.integers(12, 121))
    rp = simulate(R1s, rf1s, t1_targets(sh), C_ETF)[0]; pl1.append(oos_sharpe(rp, rf1s)); pl1dd.append(oos_dd(rp))
pl1 = np.array(pl1)

# =============================== T2 volatility sizing ===============================
def vol_target_sim(px, ppy, cost, start, kind="30d"):
    lr = np.log(px).diff()
    sig = lr.rolling(30).std() * np.sqrt(ppy) if kind == "30d" else np.sqrt((lr ** 2).ewm(alpha=0.06, adjust=False).mean() * ppy)
    tgt = np.minimum(1.0, 0.20 / sig)
    r = px.pct_change(); idx = px.loc[start:].index; rf = rf_for(px.index).reindex(idx)
    A = r.reindex(idx).values; F = rf.values; T = tgt.shift(1).reindex(idx).values   # T[i] = target decided at close i-1
    h = 0.0; c = 1.0; pending = T[0]; nav = np.empty(len(idx)); w = np.empty(len(idx)); trd = np.zeros(len(idx))
    for i in range(len(idx)):
        if i > 0:
            h *= 1 + A[i]; c *= 1 + F[i]
        if pending is not None:                       # execute the order placed at the previous close
            v = h + c; new = pending * v; trd[i] = abs(new - h) / v; v -= abs(new - h) * cost
            h = pending * v; c = v - h; pending = None
        v = h + c; w[i] = h / v; nav[i] = v
        nt = T[i + 1] if i + 1 < len(idx) else np.nan  # target from today's close
        if np.isfinite(nt) and abs(nt - w[i]) > 0.05:
            pending = nt
    s = pd.Series(nav, index=idx); ret = s.pct_change(); ret.iloc[0] = s.iloc[0] - 1
    return ret, pd.Series(w, index=idx), pd.Series(trd, index=idx), rf


def const_sim(px, wc, cost, a, b):
    idx = px.loc[a:b].index; r = px.pct_change().reindex(idx).to_frame(); r.iloc[0] = 0.0; rf = rf_for(px.index).reindex(idx)
    mends = pd.Series(idx, index=idx).groupby(idx.to_period("M")).last().values
    pos = {idx[0]: [wc]}; ii = {d: k for k, d in enumerate(idx)}
    for d in mends:
        if ii[d] + 1 < len(idx): pos[idx[ii[d] + 1]] = [wc]
    return simulate(r, rf, pos, cost)


def filt_sim(px, sigpx, cost, start):
    """200-day rule: hold when the signal asset closes above its 200-day average (signal t, trade close t+1), else T-bills."""
    s = (sigpx > sigpx.rolling(200).mean()).astype(float).where(sigpx.rolling(200).count() >= 200)
    s = s.reindex(s.index.union(px.index)).ffill().reindex(px.index)
    start = max(pd.Timestamp(start), s.shift(1).first_valid_index())
    idx = px.loc[start:].index; r = px.pct_change().reindex(idx).to_frame(); r.iloc[0] = 0.0; rf = rf_for(px.index).reindex(idx)
    lag = s.shift(1).reindex(idx); pos = {}; cur = None
    for d, x in lag.items():
        if np.isfinite(x) and x != cur: pos[d] = [x]; cur = x
    return simulate(r, rf, pos, cost)


def placebo_weights(w, px, rf, cost, oos_start, k_lo=60, k_hi=500, n=1000):
    r = px.pct_change().reindex(w.index).fillna(0); f = rf.reindex(w.index); m = w.index >= oos_start
    def sh(ws):
        ws = pd.Series(ws, index=w.index); ret = ws.shift(1).fillna(ws.iloc[0]) * r + (1 - ws.shift(1).fillna(ws.iloc[0])) * f - ws.diff().abs().fillna(0) * cost
        ex = (ret - f)[m]; return ex.mean() / ex.std() * np.sqrt(ppy_of[px.name])
    real = sh(w.values); d = np.array([sh(np.roll(w.values, rng.integers(k_lo, k_hi + 1))) for _ in range(n)])
    return real, d


ppy_of = {"MSTR": 252, "BTC-USD": 365}
mstr = PX["MSTR"].dropna(); btc = PX["BTC-USD"].dropna()
MSTR_START = "2020-08-11"
extra = {}; curves = {}

# MSTR, OOS only
for kind in ["30d", "ewma"]:
    tag = "" if kind == "30d" else " (EWMA, exploratory)"
    r_v, w_v, tr_v, rf_m = vol_target_sim(mstr, 252, C_MSTR, MSTR_START, kind)
    wbar = float(w_v.mean()); r_c, tr_c = const_sim(mstr, wbar, C_MSTR, MSTR_START, "2100")
    per = {"OOS": (MSTR_START, "2100-01-01")}
    report("T2-MSTR", "MSTR vol-target 20%" + tag, r_v, r_c, f"matched constant {wbar:.3f}", rf_m, 252, per, tr_v)
    extra[f"MSTR_{kind}_avg_weight"] = wbar
    extra[f"MSTR_{kind}_weight_range"] = [float(w_v.min()), float(w_v.max())]
    if kind == "30d":
        r_bh, _ = const_sim(mstr, 1.0, C_MSTR, MSTR_START, "2100")
        r_f1, tr_f1 = filt_sim(mstr, mstr, C_MSTR, MSTR_START); r_f2, tr_f2 = filt_sim(mstr, btc, C_MSTR, MSTR_START)
        report("T2-MSTR", "MSTR vol-target 20%", r_v, r_bh, "MSTR buy&hold", rf_m, 252, per, tr_v)
        report("T2-MSTR", "MSTR 200d filter (own price)", r_f1, r_bh, "MSTR buy&hold", rf_m, 252, per, tr_f1)
        report("T2-MSTR", "MSTR 200d filter (BTC price, H3m)", r_f2, r_bh, "MSTR buy&hold", rf_m, 252, per, tr_f2)
        report("T2-MSTR", "MSTR 200d filter (own price)", r_f1, r_v, "MSTR vol-target 20%", rf_m, 252, per, tr_f1)
        realm, plm = placebo_weights(w_v, mstr, rf_m, C_MSTR, MSTR_START)
        curves["MSTR"] = dict(vt=r_v, const=r_c, bh=r_bh, w=w_v, wbar=wbar)

# BTC, IS 2014-10 -> 2018 and OOS 2019+
for kind in ["30d", "ewma"]:
    tag = "" if kind == "30d" else " (EWMA, exploratory)"
    lr = np.log(btc).diff(); first = lr.rolling(30).std().first_valid_index() + pd.Timedelta(days=1)
    r_v, w_v, tr_v, rf_b = vol_target_sim(btc, 365, C_BTC, first, kind)
    for lab, (a, b) in {"IS": (first, "2018-12-31"), "OOS": ("2019-01-01", "2100-01-01"), "Full": (first, "2100-01-01")}.items():
        wbar = float(w_v.loc[a:b].mean()); r_c, _ = const_sim(btc, wbar, C_BTC, a, b)
        report("T2-BTC", "BTC vol-target 20%" + tag, r_v.loc[a:b], r_c, f"matched constant ({lab})", rf_b, 365, {lab: (a, b)}, tr_v)
        extra[f"BTC_{kind}_avg_weight_{lab}"] = wbar
        if kind == "30d" and lab == "OOS": curves["BTC"] = dict(vt=r_v.loc[a:], const=r_c, w=w_v.loc[a:], wbar=wbar)
    if kind == "30d":
        PERB = {"IS": (first, "2018-12-31"), "OOS": ("2019-01-01", "2100-01-01"), "Full": (first, "2100-01-01")}
        r_bh, _ = const_sim(btc, 1.0, C_BTC, first, "2100"); r_f, tr_f = filt_sim(btc, btc, C_BTC, first)
        report("T2-BTC", "BTC vol-target 20%", r_v, r_bh, "BTC buy&hold", rf_b, 365, PERB, tr_v)
        report("T2-BTC", "BTC 200d filter (H3)", r_f, r_bh, "BTC buy&hold", rf_b, 365, PERB, tr_f)
        report("T2-BTC", "BTC 200d filter (H3)", r_f, r_v, "BTC vol-target 20%", rf_b, 365, PERB, tr_f)
        realb, plb = placebo_weights(w_v, btc, rf_b, C_BTC, "2019-01-01")
        curves["BTC"]["bh"] = r_bh.loc["2019-01-01":]

R = pd.DataFrame(rows); R.to_csv(f"{RES}/trend_sizing.csv", index=False)

# =============================== primaries, BH, Bonferroni, pooled ===============================
def prim(test, name, cmpname, is_cmp=None):
    d = dict(id=test, p=get(test, name, "OOS", cmpname, "sharpe_diff_p"), sharpe_diff_oos=get(test, name, "OOS", cmpname, "sharpe_diff"))
    d["sharpe_diff_is"] = get(test, name, "IS", is_cmp or cmpname, "sharpe_diff") if (is_cmp or test != "T2-MSTR") else np.nan
    return d
mcmp = [r["compare"] for r in rows if r["test"] == "T2-MSTR" and r["strategy"] == "MSTR vol-target 20%" and r["compare"].startswith("matched")][0]
PR = pd.DataFrame([prim("T1", "T1 trend 10-month", "EW buy&hold"), prim("T2-MSTR", "MSTR vol-target 20%", mcmp),
                   dict(id="T2-BTC", p=get("T2-BTC", "BTC vol-target 20%", "OOS", "matched constant (OOS)", "sharpe_diff_p"),
                        sharpe_diff_oos=get("T2-BTC", "BTC vol-target 20%", "OOS", "matched constant (OOS)", "sharpe_diff"),
                        sharpe_diff_is=get("T2-BTC", "BTC vol-target 20%", "IS", "matched constant (IS)", "sharpe_diff"))])
PR["q_BH"] = bh(PR.p); PR["p_Bonferroni"] = bonf(PR.p)
# extra pass criteria
dd_t1 = get("T1", "T1 trend 10-month", "OOS", "EW buy&hold", "MaxDD"); dd_ew = get("T1", "T1 trend 10-month", "OOS", "EW buy&hold", "cmp_MaxDD")
pl_ok = {"T1": real1 > np.percentile(pl1, 95), "T2-MSTR": realm > np.percentile(plm, 95), "T2-BTC": realb > np.percentile(plb, 95)}
PR["placebo_beats_p95"] = PR.id.map(pl_ok)
PR["pass"] = (PR.q_BH < 0.05) & (PR.sharpe_diff_oos > 0) & ((PR.sharpe_diff_is.isna()) | (np.sign(PR.sharpe_diff_is) == np.sign(PR.sharpe_diff_oos)))
PR.loc[PR.id == "T1", "pass"] &= abs(dd_t1) <= abs(dd_ew) * 2 / 3
try:
    git = lambda *a: subprocess.check_output(["git", "-C", os.path.dirname(HERE), *a]).decode()
    a = pd.read_csv(io.StringIO(git("show", "origin/state-signals:results/ALL_HYPOTHESES_ranked.csv"))).p.values
    v = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", os.environ.get("VSB_REPO", "/home/user/value-screen-backtest"),
                                                         "show", "origin/main:results/hyp_all_tests.csv"]).decode())).p.values
    h = pd.read_csv(io.StringIO(git("show", "origin/claude/review:claude_review/results/primary_tests.csv"))).p.values
    f = pd.read_csv(io.StringIO(git("show", "origin/claude/accruals-pit-midcap:claude_review/results/accruals_primary_tests.csv"))).p.values
    g = [json.loads(git("show", "origin/claude/accruals-pit-midcap:claude_review/results/pit_midcap_extra.json"))["p_OOS"]]
    allp = np.concatenate([PR.p.values, h, a, v, f, g]); PR["q_BH_pooled"] = bh(allp)[:3]; PR["pooled_n"] = len(allp)
except Exception as e:
    print("pooled BH skipped:", e)
PR.to_csv(f"{RES}/trend_sizing_primary.csv", index=False)
extra.update(T1_placebo=dict(real_oos_sharpe=real1, p95=float(np.percentile(pl1, 95)), mean=float(pl1.mean()), pctile=float((pl1 < real1).mean()),
                            real_oos_maxdd=float(oos_dd(r_t1)), placebo_maxdd_median=float(np.median(pl1dd)),
                            share_placebos_with_smaller_dd=float((np.array(pl1dd) > oos_dd(r_t1)).mean())),
             MSTR_placebo=dict(real_oos_sharpe=realm, p95=float(np.percentile(plm, 95)), mean=float(plm.mean()), pctile=float((plm < realm).mean())),
             BTC_placebo=dict(real_oos_sharpe=realb, p95=float(np.percentile(plb, 95)), mean=float(plb.mean()), pctile=float((plb < realb).mean())),
             T1_fraction_months_invested=frac_in, T1_start=str(START1.date()), last_close=str(PX.index[-1].date()))
json.dump(extra, open(f"{RES}/trend_sizing_extra.json", "w"), indent=1, default=float)

# =============================== charts ===============================
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]; INK = "#191919"; INK2 = "#666666"
plt.rcParams.update({"axes.edgecolor": "#cccccc", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10, "lines.linewidth": 2})
def eqdd(ax1, ax2, series, title):
    for (lab, r), col in zip(series.items(), C):
        e = (1 + r.fillna(0)).cumprod(); ax1.plot(e, color=col, label=lab); ax2.plot(e / e.cummax() - 1, color=col, lw=1.5)
    ax1.set_yscale("log"); ax1.set_title(title, loc="left", color=INK); ax1.legend(frameon=False); ax1.grid(alpha=.25)
    ax2.set_ylabel("drawdown"); ax2.grid(alpha=.25); ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
eqdd(a1, a2, {"Trend 10-month (5 assets)": r_t1, "Equal-weight buy & hold": r_ew, "60/40 SPY/IEF": r_6040, "SPY": r_spy},
     "T1: growth of $1, net of 5 bp/side (log scale). Dotted line = start of out-of-sample")
for ax in (a1, a2): ax.axvline(pd.Timestamp("2019-01-01"), color=INK2, ls=":", lw=1)
fig.tight_layout(); fig.savefig(f"{CH}/trend_t1.png", dpi=130); plt.close(fig)
fig, ax = plt.subplots(3, 2, figsize=(13, 9), sharex="col", gridspec_kw=dict(height_ratios=[2.2, 1, 1]))
for j, k in enumerate(["MSTR", "BTC"]):
    cv = curves[k]
    eqdd(ax[0, j], ax[1, j], {"Vol-target 20%": cv["vt"], f"Constant {cv['wbar']:.0%} (same average size)": cv["const"], "100% buy & hold": cv["bh"]},
         f"T2 {k} {'2020-08-11' if k == 'MSTR' else '2019'}+ (net of costs, log scale)")
    ax[2, j].plot(cv["w"], color=C[0], lw=1.2); ax[2, j].axhline(cv["wbar"], color=C[1], lw=1.5); ax[2, j].set_ylabel("weight held")
    ax[2, j].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax[2, j].grid(alpha=.25)
fig.tight_layout(); fig.savefig(f"{CH}/sizing_t2.png", dpi=130); plt.close(fig)

pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
print(R[["test", "strategy", "period", "compare", "CAGR", "Sharpe", "MaxDD", "worst_month", "turnover_per_yr", "cmp_CAGR", "cmp_Sharpe",
         "cmp_MaxDD", "cmp_worst_month", "sharpe_diff", "sharpe_diff_p", "hit_rate_vs_cmp_monthly"]].round(3).to_string())
print(PR.round(4).to_string()); print(json.dumps(extra, indent=1, default=float))
