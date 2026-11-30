"""Phase 2 decision model: staffing a service station with a queuing model.

Decision variable : c  = number of servers (staff) on the bottleneck station, per time block
Parameters        : lam = arrival rate (customers/hr), mu = service rate per server (1/mean time)
Objective         : minimise  cost(c) = c * wage + lam * Wq * wait_cost   subject to
Constraints       : rho = lam/(c*mu) < 1 (stability), service-level targets on waiting time

Models
------
M/M/c        Erlang-C, exact for Poisson arrivals + exponential service.
M/G/c (A-C)  Allen-Cunneen approximation: Wq ~ Wq(M/M/c) * (1 + cs^2) / 2, uses the OBSERVED
             service-time variability cs. Reduces to M/M/c when cs = 1.
M/M/c/K      Finite room (K customers in system): gives the share of customers turned away.

All times are in HOURS inside the formulas and converted to SECONDS at the edges.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def erlang_b(c: int, a: float) -> float:
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    return b


def erlang_c(c: int, a: float) -> float:
    """P(an arriving customer has to wait). a = lam/mu (offered load, in Erlangs)."""
    rho = a / c
    if rho >= 1:
        return 1.0
    b = erlang_b(c, a)
    return b / (1 - rho * (1 - b))


def mmc(lam: float, mu: float, c: int) -> dict:
    """lam, mu in customers per hour. Returns times in seconds."""
    a = lam / mu
    rho = a / c
    if rho >= 1:
        return {"stable": False, "rho": rho, "p_wait": 1.0, "Lq": math.inf,
                "Wq_s": math.inf, "W_s": math.inf, "L": math.inf, "a": a, "c": c}
    pw = erlang_c(c, a)
    lq = pw * rho / (1 - rho)
    wq_h = lq / lam
    return {"stable": True, "rho": rho, "p_wait": pw, "Lq": lq, "Wq_s": wq_h * 3600.0,
            "W_s": (wq_h + 1 / mu) * 3600.0, "L": lq + a, "a": a, "c": c}


def p_wait_longer_than(lam: float, mu: float, c: int, t_s: float) -> float:
    """M/M/c: P(Wq > t) = C(c,a) * exp(-(c*mu - lam) * t)."""
    if lam / (c * mu) >= 1:
        return 1.0
    return erlang_c(c, lam / mu) * math.exp(-(c * mu - lam) * t_s / 3600.0)


def mgc_allen_cunneen(lam: float, mu: float, c: int, cv_service: float, ca2: float = 1.0) -> dict:
    base = mmc(lam, mu, c)
    if not base["stable"]:
        return base
    k = (ca2 + cv_service**2) / 2.0
    out = dict(base)
    out["Wq_s"] = base["Wq_s"] * k
    out["Lq"] = base["Lq"] * k
    out["W_s"] = out["Wq_s"] + 3600.0 / mu
    out["L"] = out["Lq"] + base["a"]
    out["variability_factor"] = k
    return out


def mmck(lam: float, mu: float, c: int, K: int) -> dict:
    """M/M/c/K - at most K customers in the system (c in service + K-c waiting)."""
    if K < c:
        raise ValueError("K must be >= c")
    a = lam / mu
    p = np.zeros(K + 1)
    p[0] = 1.0
    for n in range(1, K + 1):
        p[n] = p[n - 1] * a / (n if n <= c else c)
    p /= p.sum()
    pb = float(p[K])
    lam_eff = lam * (1 - pb)
    lq = float(sum((n - c) * p[n] for n in range(c + 1, K + 1)))
    wq_s = (lq / lam_eff * 3600.0) if lam_eff > 0 else 0.0
    util = float(sum(min(n, c) * p[n] for n in range(K + 1)) / c)
    return {"p_block": pb, "lam_eff": lam_eff, "Lq": lq, "Wq_s": wq_s, "rho": util}


def evaluate(lam: float, mean_service_s: float, cv_service: float, c: int,
             wage_per_hr: float = 0.0, wait_cost_per_cust_hr: float = 0.0,
             threshold_s: float | None = None) -> dict:
    mu = 3600.0 / mean_service_s
    r = mgc_allen_cunneen(lam, mu, c, cv_service)
    r["cost_staff_hr"] = c * wage_per_hr
    r["cost_wait_hr"] = (lam * r["Wq_s"] / 3600.0 * wait_cost_per_cust_hr) if r["stable"] else math.inf
    r["cost_total_hr"] = r["cost_staff_hr"] + r["cost_wait_hr"]
    if threshold_s is not None:
        r["p_wait_gt_threshold"] = p_wait_longer_than(lam, mu, c, threshold_s)
    return r


def staffing_table(lam: float, mean_service_s: float, cv_service: float, c_max: int = 8,
                   wage_per_hr: float = 0.0, wait_cost_per_cust_hr: float = 0.0,
                   threshold_s: float | None = None) -> pd.DataFrame:
    rows = []
    for c in range(1, c_max + 1):
        r = evaluate(lam, mean_service_s, cv_service, c, wage_per_hr, wait_cost_per_cust_hr, threshold_s)
        row = {"staff": c, "utilization": r["rho"], "stable": r["stable"],
               "p_customer_waits": r["p_wait"], "avg_queue_len": r["Lq"],
               "avg_wait_s": r["Wq_s"], "avg_time_in_station_s": r["W_s"],
               "staff_cost_hr": r["cost_staff_hr"], "wait_cost_hr": r["cost_wait_hr"],
               "total_cost_hr": r["cost_total_hr"]}
        if threshold_s is not None:
            row["p_wait_gt_threshold"] = r["p_wait_gt_threshold"]
        rows.append(row)
    return pd.DataFrame(rows)


def recommend(lam: float, mean_service_s: float, cv_service: float, target_avg_wait_s: float,
              c_max: int = 12, wage_per_hr: float = 0.0, wait_cost_per_cust_hr: float = 0.0,
              threshold_s: float | None = None, max_p_over_threshold: float | None = None) -> dict:
    """Smallest staff level meeting the service targets, and the cost-minimising level."""
    tab = staffing_table(lam, mean_service_s, cv_service, c_max, wage_per_hr,
                         wait_cost_per_cust_hr, threshold_s)
    ok = tab["stable"] & (tab["avg_wait_s"] <= target_avg_wait_s)
    if threshold_s is not None and max_p_over_threshold is not None:
        ok &= tab["p_wait_gt_threshold"] <= max_p_over_threshold
    min_c = int(tab.loc[ok, "staff"].min()) if ok.any() else None
    stable_tab = tab[tab["stable"]]
    cost_c = int(stable_tab.loc[stable_tab["total_cost_hr"].idxmin(), "staff"]) if len(stable_tab) else None
    return {"table": tab, "min_staff_for_target": min_c, "cost_minimising_staff": cost_c}


def schedule(blocks: pd.DataFrame, mean_service_s: float, cv_service: float,
             target_avg_wait_s: float, wage_per_hr: float, c_max: int = 12,
             threshold_s: float | None = None, max_p_over_threshold: float | None = None) -> pd.DataFrame:
    """blocks: columns [block, lam_per_hr, hours]. One recommendation per block."""
    rows = []
    for _, b in blocks.iterrows():
        rec = recommend(b["lam_per_hr"], mean_service_s, cv_service, target_avg_wait_s, c_max,
                        wage_per_hr, 0.0, threshold_s, max_p_over_threshold)
        c = rec["min_staff_for_target"]
        row = {"block": b["block"], "customers_per_hr": b["lam_per_hr"], "hours": b["hours"],
               "staff_needed": c}
        if c:
            r = evaluate(b["lam_per_hr"], mean_service_s, cv_service, c, wage_per_hr, 0.0, threshold_s)
            row.update({"utilization": r["rho"], "avg_wait_s": r["Wq_s"],
                        "staff_cost_block": c * wage_per_hr * b["hours"]})
        rows.append(row)
    return pd.DataFrame(rows)
