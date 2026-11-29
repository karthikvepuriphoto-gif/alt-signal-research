"""Audit of the ENSO regime survivors in enso_backtest.py.
The original diff_test() uses HC1 (heteroskedasticity-only) standard errors on a pooled, re-indexed sample, so it
ignores (a) autocorrelation of monthly-average (IMF/PPI) commodity returns and (b) the persistence of ENSO regimes.
Here the same regime differences are re-tested with Newey-West (12 lags) and with a circular-shift permutation of the
regime series, which keeps episode length (~7 independent El Nino / La Nina episodes since 2000).
Run from the repo root: python claude_review/audit_enso.py"""
import sys, os
sys.path.insert(0, "lib"); sys.path.insert(0, os.path.dirname(__file__))
from common import *
import statsmodels.api as sm

o = pd.read_csv("oni.txt", sep=r"\s+")
cen = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}
o["cm"] = [pd.Timestamp(int(y), cen[s], 1) for s, y in zip(o.SEAS, o.YR)]
o["known"] = [(c + pd.DateOffset(months=2)) + pd.offsets.MonthEnd(0) for c in o.cm]
oni = o.set_index("known").ANOM.sort_index(); oni = oni[~oni.index.duplicated(keep="last")].asfreq("ME").ffill()

ff = ff_monthly(); fac = ff_factors(); mkt = fac.Mkt
P = prices().resample("ME").last(); R = P.pct_change(fill_method=None); R = R.mask(R.abs() > 1.5)
A = {}
def fred(s):
    x = pd.read_csv(f"data/fred_{s}.csv", index_col=0, parse_dates=True).iloc[:, 0]; x.index = x.index + pd.offsets.MonthEnd(0)
    return pd.to_numeric(x, errors="coerce").pct_change()
A["IMF wheat | ElNino"] = (fred("PWHEAMTUSDM"), 1)
A["FF:Coal-Mkt | LaNina"] = (ff["Coal"] - mkt, -1)
A["PPI crude | LaNina"] = (fred("WPU0561"), -1)
A["Fert CF+MOS-SPY | ElNino"] = (R[["CF", "MOS"]].mean(1, skipna=True) - R["SPY"], 1)
A["IMF maize | LaNina"] = (fred("PMAIZMTUSDM"), -1)
A["Fut ZW=F | ElNino (investable check)"] = (R["ZW=F"], 1)
A["Fut CL=F | LaNina (investable check)"] = (R["CL=F"], -1)
rng = np.random.default_rng(0)
rows = []
for name, (r, side) in A.items():
    r = r.dropna(); r = r[r.index >= "1950-01-01"]
    s = oni.reindex(r.index - pd.offsets.MonthEnd(1)).values
    d = pd.DataFrame({"r": r.values, "s": s}, index=r.index).dropna()
    f = (d.s >= 0.5) if side == 1 else (d.s <= -0.5)
    X = sm.add_constant(f.astype(float).values)
    hc1 = sm.OLS(d.r.values, X).fit(cov_type="HC1")
    nw12 = sm.OLS(d.r.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    obs = hc1.params[1]; fv = f.values; n = len(fv)
    shifts = [np.roll(fv, k) for k in range(24, n - 24)]
    null = np.array([d.r.values[z].mean() - d.r.values[~z].mean() for z in shifts if 0 < z.sum() < n])
    p_perm = ((np.abs(null) >= abs(obs)).sum() + 1) / (len(null) + 1)
    ac1 = d.r.autocorr(1)
    # count independent episodes (runs of the regime flag)
    runs = int(((f.astype(int).diff() == 1).sum()) + int(f.iloc[0]))
    rows.append(dict(hyp=name, n_months=n, months_in=int(f.sum()), episodes=runs, effect_pct=obs * 100, ret_autocorr1=ac1,
                     t_HC1_original=hc1.tvalues[1], t_NW12=nw12.tvalues[1], p_NW12=nw12.pvalues[1], p_circular_shift=p_perm))
out = pd.DataFrame(rows)
os.makedirs("claude_review/results", exist_ok=True); out.to_csv("claude_review/results/audit_enso.csv", index=False)
pd.set_option("display.width", 250); print(out.round(3).to_string())
