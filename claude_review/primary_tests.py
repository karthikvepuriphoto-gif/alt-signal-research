"""Combine the 5 pre-registered primary OOS p-values; BH + Bonferroni; pooled BH with the 310 + 147 earlier hypotheses."""
import pandas as pd, numpy as np, sys, subprocess, io, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib_stats import bh, bonf
o = pd.read_csv(f"{HERE}/results/overlays.csv"); f = pd.read_csv(f"{HERE}/results/factors.csv")
def g(df, s, per, c, col):
    return float(df[(df["strategy"] == s) & (df["period"] == per) & (df["compare"] == c)][col].iloc[0])
spec = [("H1", "GP/A top quintile EW vs SPY", f, "H1 GP/A top quintile EW", "SPY", "hac_p", "excess_ann_pct", 1, "%/yr vs SPY"),
        ("H2", "Low-accrual quintile EW vs SPY", f, "H2 low-accrual quintile EW", "SPY", "hac_p", "excess_ann_pct", 1, "%/yr vs SPY"),
        ("H3", "BTC 200d trend vs BTC buy&hold", o, "H3 BTC 200d trend", "BTC buy&hold", "sharpe_diff_p", "sharpe_diff", 1, "Sharpe diff"),
        ("H4", "BTC vol-target 50% vs BTC buy&hold", o, "H4 BTC vol-target 50%", "BTC buy&hold", "sharpe_diff_p", "sharpe_diff", 1, "Sharpe diff"),
        ("H5", "SPY overnight-only (net) vs SPY", o, "H5 SPY overnight-only net", "SPY buy&hold", "hac_p", "mean_diff_daily_bp", 2.52, "%/yr vs SPY")]
rows = [dict(id=i, hyp=h, p=g(df, s, "OOS", c, pc), eff_is=g(df, s, "IS", c, ec) * k, eff_oos=g(df, s, "OOS", c, ec) * k, unit=u) for i, h, df, s, c, pc, ec, k, u in spec]
P = pd.DataFrame(rows); P["q_BH"] = bh(P.p); P["p_Bonferroni"] = bonf(P.p)
try:
    a = pd.read_csv(io.StringIO(subprocess.check_output(["git", "show", "origin/state-signals:results/ALL_HYPOTHESES_ranked.csv"]).decode()))
    v = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", os.environ.get("VSB_REPO", "../value-screen-backtest"), "show", "origin/main:results/hyp_all_tests.csv"]).decode()))
    allp = np.concatenate([P.p.values, a.p.values, v.p.values]); P["q_BH_pooled"] = bh(allp)[:5]; P["pooled_n"] = len(allp)
except Exception as e:
    print("pooled BH skipped:", e)
P["pass"] = (P.q_BH < 0.05) & (np.sign(P.eff_is) == np.sign(P.eff_oos)) & (P.eff_oos > 0)
P.to_csv(f"{HERE}/results/primary_tests.csv", index=False); pd.set_option("display.width", 250); print(P.round(4).to_string())
