"""Shared statistics for the claude/review study: performance metrics, HAC t, block bootstrap, BH/Bonferroni."""
import numpy as np, pandas as pd, statsmodels.api as sm

IS = ("2012-01-01", "2018-12-31")
OOS = ("2019-01-01", "2100-01-01")


def perf(r, ppy=252, bench=None, w=None):
    """r: periodic simple returns. bench: comparison returns (same index). w: position weight series for turnover."""
    r = pd.Series(r).dropna()
    if len(r) < 5:
        return {}
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    out = dict(CAGR=eq.iloc[-1] ** (1 / yrs) - 1 if yrs > 0 else np.nan,
               Vol=r.std() * np.sqrt(ppy),
               Sharpe=r.mean() / r.std() * np.sqrt(ppy) if r.std() > 0 else np.nan,
               MaxDD=(eq / eq.cummax() - 1).min(), n=len(r))
    if bench is not None:
        b = pd.Series(bench).reindex(r.index).fillna(0)
        m = (1 + r).groupby(r.index.to_period("M")).prod() - 1
        mb = (1 + b).groupby(b.index.to_period("M")).prod() - 1
        out["hit_rate_vs_bench_monthly"] = float((m > mb).mean())
    if w is not None:
        w = pd.Series(w).reindex(r.index).fillna(0)
        out["turnover_per_yr"] = float(w.diff().abs().sum() / yrs) if yrs > 0 else np.nan
    return out


def nw_lags(T):
    return int(np.floor(4 * (T / 100) ** (2 / 9)))


def hac_mean(x, lags=None):
    """Mean of x with Newey-West HAC t. Returns mean, t, p, n."""
    x = pd.Series(x).dropna()
    if len(x) < 10:
        return np.nan, np.nan, np.nan, len(x)
    L = nw_lags(len(x)) if lags is None else lags
    m = sm.OLS(x.values, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": L})
    return float(m.params[0]), float(m.tvalues[0]), float(m.pvalues[0]), len(x)


def _sharpe(a, ppy):
    s = a.std(axis=-1, ddof=1)
    return a.mean(axis=-1) / np.where(s > 0, s, np.nan) * np.sqrt(ppy)


def stationary_bootstrap_idx(n, B, mean_block, rng):
    p = 1.0 / mean_block
    idx = np.empty((B, n), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, B)
    new = rng.random((B, n)) < p
    rnd = rng.integers(0, n, (B, n))
    for t in range(1, n):
        idx[:, t] = np.where(new[:, t], rnd[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def sharpe_diff_test(a, b, ppy=252, B=5000, mean_block=21, seed=11):
    """Two-sided p for H0: Sharpe(a) = Sharpe(b), stationary block bootstrap of the paired returns, centred."""
    d = pd.concat([pd.Series(a), pd.Series(b)], axis=1).dropna()
    A, Bv = d.iloc[:, 0].values, d.iloc[:, 1].values
    obs = float(_sharpe(A, ppy) - _sharpe(Bv, ppy))
    rng = np.random.default_rng(seed)
    idx = stationary_bootstrap_idx(len(A), B, mean_block, rng)
    bd = _sharpe(A[idx], ppy) - _sharpe(Bv[idx], ppy)
    bd = bd - np.nanmean(bd)  # centre on null
    p = float((np.abs(bd) >= abs(obs)).mean())
    return obs, max(p, 1 / B), float(np.nanstd(bd))


def bh(p):
    p = np.asarray(p, float); n = np.isfinite(p).sum(); q = np.full(len(p), np.nan)
    idx = np.where(np.isfinite(p))[0]; o = idx[np.argsort(p[idx])]
    qq = p[o] * n / np.arange(1, n + 1); qq = np.minimum.accumulate(qq[::-1])[::-1]
    q[o] = np.minimum(qq, 1); return q


def bonf(p):
    p = np.asarray(p, float); return np.minimum(p * np.isfinite(p).sum(), 1)


def sub(s, per):
    return s.loc[per[0]:per[1]]
