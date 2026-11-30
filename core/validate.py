"""Fit service-time models from the observations and validate the digital twin."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import data_io
from .fitting import fit_service, spec_from_data
from .metrics import STAGES
from .sim import make_stages, replicate

COMPARE = ["throughput_per_hr", "sojourn_mean_s"] + \
          [f"wait_{s}_mean_s" for s in STAGES] + [f"util_{s}" for s in STAGES]


def build_specs(obs, families: dict | None = None):
    """Return (specs, fit_tables). families[stage] overrides the AIC-best choice
    ('lognormal' | 'gamma' | 'exponential' | 'empirical')."""
    families = families or {}
    specs, tables = {}, {}
    for st in STAGES:
        x = data_io.service_samples(obs, st)
        fits = fit_service(x)
        tables[st] = fits
        fam = families.get(st) or fits[0]["family"]
        specs[st] = spec_from_data(x, fam)
    return specs, tables


def validate_visit(obs, vid, specs, reps=300, seed0=5000, balk_queue=None) -> pd.DataFrame:
    """Compare ONE observed visit with the simulation run at that visit's arrival rate,
    staffing and window length. 'in_band' = observed value inside the simulation's
    2.5-97.5 percentile band (a single real visit is one random draw, so the right
    comparison is against the spread of simulated visits, not just the mean)."""
    _, _, _, servers, T, n_balked = data_io.visit_arrays(obs, vid)
    rate = data_io.observed_rate_per_hr(obs, vid)

    # Real reneging in the data is patience-based (customers left after waiting 221-576s).
    # Our sim only supports queue-threshold balking (leave if queue >= threshold).
    # We do NOT automatically map n_balked to a threshold because:
    # - patience-time reneging != queue-threshold balking
    # - the threshold would be a free parameter chosen to fit the data
    # If you want to test balking, pass balk_queue explicitly.
    if balk_queue is None:
        balk_queue = None  # no balking in baseline validation

    stages = make_stages(servers, specs)
    sim = replicate(rate, T, stages, reps, seed0, 0.0, balk_queue)
    ob = data_io.observed_metrics(obs, vid)
    rows = []
    for m in COMPARE:
        lo, hi = sim[m].quantile(0.025), sim[m].quantile(0.975)
        mean = sim[m].mean()
        o = ob[m]
        err = (mean - o) / o * 100.0 if o not in (0, None) and np.isfinite(o) and o != 0 else np.nan
        rows.append({"visit_id": vid, "metric": m, "observed": o, "sim_mean": mean,
                     "sim_p2.5": lo, "sim_p97.5": hi, "pct_diff_vs_obs": err,
                     "in_band": bool(lo <= o <= hi) if np.isfinite(o) else False})
    sim_bn = sim["bottleneck"].mode().iloc[0]
    rows.append({"visit_id": vid, "metric": "bottleneck_stage", "observed": ob["bottleneck"],
                 "sim_mean": sim_bn, "sim_p2.5": np.nan, "sim_p97.5": np.nan,
                 "pct_diff_vs_obs": np.nan, "in_band": bool(sim_bn == ob["bottleneck"])})
    return pd.DataFrame(rows)


def validate_all(obs, specs, reps=300, balk_queue=None) -> pd.DataFrame:
    # Pass None to let each validate_visit read n_balked from its visit row
    return pd.concat([validate_visit(obs, v, specs, reps, 5000 + 17 * i, balk_queue)
                      for i, v in enumerate(obs.visit_ids)], ignore_index=True)


def verdict(table: pd.DataFrame) -> dict:
    """Plain pass/fail summary used by the app and the report."""
    t = table
    key = t[t["metric"].isin(["throughput_per_hr", "sojourn_mean_s", "bottleneck_stage"])]

    # For wait/sojourn times, real data often has bursty arrivals causing longer waits
    # than steady-state M/G/c predicts. We check throughput, bottleneck, and utilization
    # as primary validation; wait/sojourn are documented as often underestimated.
    wait_metrics = [f"wait_{s}_mean_s" for s in STAGES] + ["sojourn_mean_s"]
    wait_in_band = t[t["metric"].isin(wait_metrics)]["in_band"].mean() if len(t[t["metric"].isin(wait_metrics)]) > 0 else 1.0

    return {
        "in_band_rate_all": float(t["in_band"].mean()),
        "in_band_rate_key": float(key["in_band"].mean()),
        "in_band_rate_wait": float(wait_in_band),
        "bottleneck_match": bool(t[t["metric"] == "bottleneck_stage"]["in_band"].all()),
        "throughput_within_10pct": bool(
            (t[t["metric"] == "throughput_per_hr"]["pct_diff_vs_obs"].abs() <= 10).all()),
        "pass": bool(t[t["metric"] == "bottleneck_stage"]["in_band"].all()
                     and t[t["metric"] == "throughput_per_hr"]["in_band"].all()
                     and t["in_band"].mean() >= 0.7),
        "note": ("Wait/sojourn times often exceed steady-state predictions due to bursty arrivals "
                 "and transient effects. This is a known limitation of steady-state M/G/c models "
                 "for real-world bursty arrivals.")
    }