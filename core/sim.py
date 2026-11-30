"""Discrete-event simulation of the process digital twin.

Model: customers arrive (Poisson), then pass through FCFS stages in series
(browse -> checkout). Each stage has `servers` identical parallel servers fed
by ONE shared queue. Service times come from a fitted distribution per stage.
Optional balking: a customer leaves if the final-stage queue is already >= balk_queue long.

Because every stage is FCFS with a shared queue, the exact event dynamics can
be computed by processing customers in order of arrival to the stage and giving each
one the earliest-free server (a heap of server-free times). This is exact, fast,
and easy to explain at the defense.

Common random numbers: arrivals and each stage's service draws use separate seeded
generators, so a baseline and a redesign run with the same seed see the same
customers and the same underlying randomness (a paired comparison).
"""
from __future__ import annotations

import heapq
from collections import deque

import numpy as np
import pandas as pd
from scipy import stats

from .distributions import sample, scaled
from .metrics import STAGES, compute_metrics


def make_stages(servers: dict, specs: dict, speed_factor: dict | None = None) -> dict:
    """Build a stage config. speed_factor[stage] multiplies service time (0.9 = 10% faster)."""
    speed_factor = speed_factor or {}
    out = {}
    for st in STAGES:
        spec = specs[st]
        f = float(speed_factor.get(st, 1.0))
        out[st] = {"servers": int(servers[st]), "service": scaled(spec, f) if f != 1.0 else dict(spec)}
    return out


def simulate(rate_per_hr: float, T: float, stages: dict, seed: int = 1,
             warmup: float = 0.0, balk_queue: int | None = None) -> dict:
    """One replication. Returns the metrics dict (see metrics.compute_metrics)."""
    rng_a = np.random.default_rng([seed, 0])
    n = int(rng_a.poisson(rate_per_hr * T / 3600.0))
    arr = np.sort(rng_a.uniform(0.0, T, n))
    svc = {st: sample(stages[st]["service"], n, np.random.default_rng([seed, 1 + i]))
           for i, st in enumerate(STAGES)}

    start = {st: np.full(n, np.nan) for st in STAGES}
    end = {st: np.full(n, np.nan) for st in STAGES}
    admitted = np.ones(n, bool)
    stage_arr = arr.copy()

    for i, st in enumerate(STAGES):
        c = int(stages[st]["servers"])
        free = [0.0] * c
        idx = np.flatnonzero(admitted)
        idx = idx[np.argsort(stage_arr[idx], kind="stable")]
        waiting = deque()
        use_balk = (i == len(STAGES) - 1 and balk_queue is not None)
        for j in idx:
            t = stage_arr[j]
            if use_balk:
                while waiting and waiting[0] <= t:
                    waiting.popleft()
                if len(waiting) >= balk_queue:
                    admitted[j] = False
                    continue
            f = heapq.heappop(free)
            s = t if t > f else f
            e = s + svc[st][j]
            heapq.heappush(free, e)
            start[st][j] = s
            end[st][j] = e
            if use_balk and s > t:
                waiting.append(s)
        stage_arr = end[st].copy()

    adm = admitted
    servers = {st: stages[st]["servers"] for st in STAGES}
    return compute_metrics(
        arr[adm],
        {st: start[st][adm] for st in STAGES},
        {st: end[st][adm] for st in STAGES},
        servers, T, warmup, n_balked=int((~adm).sum()),
    )


def replicate(rate_per_hr, T, stages, reps=300, seed0=1000, warmup=0.0, balk_queue=None) -> pd.DataFrame:
    rows = [simulate(rate_per_hr, T, stages, seed0 + r, warmup, balk_queue) for r in range(reps)]
    return pd.DataFrame(rows)


def summarize_reps(df: pd.DataFrame) -> pd.DataFrame:
    num = df.select_dtypes("number")
    n = len(num)
    out = pd.DataFrame({
        "mean": num.mean(),
        "ci95_lo": num.mean() - 1.96 * num.std(ddof=1) / np.sqrt(n),
        "ci95_hi": num.mean() + 1.96 * num.std(ddof=1) / np.sqrt(n),
        "p2.5": num.quantile(0.025),
        "p97.5": num.quantile(0.975),
    })
    return out


def compare_scenarios(rate_per_hr, T, base_stages, new_stages, reps=300, seed0=1000,
                      warmup=0.0, balk_queue=None):
    """Paired (common random numbers) comparison. Returns (base_df, new_df, diff_summary)."""
    base = replicate(rate_per_hr, T, base_stages, reps, seed0, warmup, balk_queue)
    new = replicate(rate_per_hr, T, new_stages, reps, seed0, warmup, balk_queue)
    cols = [c for c in base.select_dtypes("number").columns]
    rows = []
    for c in cols:
        d = (new[c] - base[c]).dropna()
        if len(d) < 2:
            continue
        m = d.mean()
        se = d.std(ddof=1) / np.sqrt(len(d))
        tcrit = stats.t.ppf(0.975, len(d) - 1)
        b = base[c].mean()
        rows.append({
            "metric": c, "baseline": b, "redesign": new[c].mean(),
            "diff": m, "diff_ci95_lo": m - tcrit * se, "diff_ci95_hi": m + tcrit * se,
            "pct_change": (m / b * 100.0) if b not in (0, np.nan) and np.isfinite(b) and b != 0 else np.nan,
        })
    return base, new, pd.DataFrame(rows).set_index("metric")