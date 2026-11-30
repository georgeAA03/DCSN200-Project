"""Metrics computed IDENTICALLY for observed field data and simulated data.

Using one function for both is what makes the validation step fair: the same
definitions, the same truncation at the end of the observation window.
"""
from __future__ import annotations

import numpy as np

STAGES = ["browse", "checkout"]
LABELS = {
    "browse": "Customer selection (browse & pick item)",
    "checkout": "Checkout service (cashier)",
}


def max_overlap(arrivals, starts) -> int:
    """Largest number of customers simultaneously waiting (arrived, not yet started)."""
    a = np.asarray(arrivals, float)
    s = np.asarray(starts, float)
    m = np.isfinite(a) & np.isfinite(s) & (s > a)
    a, s = a[m], s[m]
    if a.size == 0:
        return 0
    ev = np.concatenate([a, s])
    delta = np.concatenate([np.ones(a.size), -np.ones(s.size)])
    order = np.lexsort((delta, ev))  # sort by time; departures before arrivals on ties
    return int(np.cumsum(delta[order]).max())


def compute_metrics(arrival, starts, ends, servers, T, warmup=0.0, n_balked=0) -> dict:
    """Summarise one observation window.

    arrival : array of arrival times (seconds) of customers who joined the system
    starts/ends : dict stage -> array (NaN where the customer never reached/finished the stage)
    servers : dict stage -> number of parallel servers
    T : length of the window in seconds
    """
    arrival = np.asarray(arrival, float)
    stage_arr = {STAGES[0]: arrival}
    for i in range(1, len(STAGES)):
        stage_arr[STAGES[i]] = np.asarray(ends[STAGES[i - 1]], float)
    final_end = np.asarray(ends[STAGES[-1]], float)

    in_window = np.isfinite(final_end) & (final_end <= T) & (final_end >= warmup)
    done = in_window & (arrival >= warmup)
    span = max(T - warmup, 1e-9)

    out = {
        "arrivals": int(np.isfinite(arrival).sum()) + int(n_balked),
        "balked": int(n_balked),
        "completed": int(in_window.sum()),
        "throughput_per_hr": float(in_window.sum() / (span / 3600.0)),
    }

    soj = (final_end - arrival)[done]
    out["sojourn_mean_s"] = float(soj.mean()) if soj.size else np.nan
    out["sojourn_p90_s"] = float(np.percentile(soj, 90)) if soj.size else np.nan

    utils = {}
    for st in STAGES:
        s = np.asarray(starts[st], float)
        e = np.asarray(ends[st], float)
        w = (s - stage_arr[st])[done]
        out[f"wait_{st}_mean_s"] = float(w.mean()) if w.size else np.nan
        fin = np.isfinite(s) & np.isfinite(e) & (e <= T) & (e >= warmup)
        busy = float((e - s)[fin].sum())
        utils[st] = busy / (max(int(servers[st]), 1) * span)
        out[f"util_{st}"] = utils[st]
        out[f"maxq_{st}"] = max_overlap(stage_arr[st], s)
    out["bottleneck"] = max(utils, key=utils.get)
    return out
