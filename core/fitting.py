"""Distribution fitting and arrival-process diagnostics."""
from __future__ import annotations

import numpy as np
from scipy import stats

_CANDIDATES = [
    ("exponential", stats.expon, 1),
    ("gamma", stats.gamma, 2),
    ("lognormal", stats.lognorm, 2),
]


def fit_service(x, min_n: int = 8) -> list[dict]:
    """Fit exponential / gamma / lognormal (location fixed at 0) by maximum likelihood.

    Returns a list sorted by AIC (best first). KS p-values are approximate because the
    parameters were estimated from the same data - use them as a sanity check, not a verdict.
    """
    x = np.asarray(x, float)
    x = x[np.isfinite(x) & (x > 0)]
    if x.size < min_n:
        raise ValueError(f"Need at least {min_n} positive service times, got {x.size}.")
    rows = []
    for name, dist, k in _CANDIDATES:
        params = dist.fit(x, floc=0)
        ll = float(np.sum(dist.logpdf(x, *params)))
        ks = stats.kstest(x, dist.cdf, args=params)
        rows.append({
            "family": name, "n": int(x.size), "loglik": ll, "aic": 2 * k - 2 * ll,
            "ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue),
            "fit_mean": float(dist.mean(*params)), "fit_cv": float(dist.std(*params) / dist.mean(*params)),
        })
    rows.sort(key=lambda r: r["aic"])
    return rows


def spec_from_data(x, family: str) -> dict:
    """Method-of-moments spec: keeps the observed sample mean and CV exactly."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x) & (x > 0)]
    mean = float(x.mean())
    cv = float(x.std(ddof=1) / mean)
    if family == "empirical":
        return {"kind": "empirical", "samples": [float(v) for v in x], "mean": mean, "cv": cv, "scale": 1.0}
    if family == "exponential":
        return {"kind": "exponential", "mean": mean, "cv": 1.0, "scale": 1.0}
    return {"kind": family, "mean": mean, "cv": cv, "scale": 1.0}


def arrival_diagnostics(arrivals, T: float, bin_s: float = 300.0) -> dict:
    """Check whether arrivals look Poisson: exponential inter-arrivals and count dispersion ~ 1."""
    a = np.sort(np.asarray(arrivals, float))
    a = a[np.isfinite(a)]
    out = {"n": int(a.size), "rate_per_hr": float(a.size / (T / 3600.0))}
    if a.size < 8:
        out.update({"mean_interarrival_s": np.nan, "cv_interarrival": np.nan,
                    "ks_p_exponential": np.nan, "dispersion_index": np.nan})
        return out
    ia = np.diff(a)
    ia = ia[ia > 0]
    ks = stats.kstest(ia, "expon", args=(0, ia.mean()))
    counts = np.histogram(a, bins=np.arange(0, T + bin_s, bin_s))[0]
    out.update({
        "mean_interarrival_s": float(ia.mean()),
        "cv_interarrival": float(ia.std(ddof=1) / ia.mean()),
        "ks_p_exponential": float(ks.pvalue),
        "dispersion_index": float(counts.var(ddof=1) / counts.mean()) if counts.mean() > 0 else np.nan,
    })
    return out
