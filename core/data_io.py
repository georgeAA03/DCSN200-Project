"""Loading, checking and slicing the field-observation data.

Two CSV files (see data/templates/ and docs/01_observation_protocol.md):

visits.csv     one row per observation session
customers.csv  one row per customer tracked (times in SECONDS since the session start)
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import STAGES, compute_metrics

CUST_COLS = ["visit_id", "customer_id", "arrival_s"] + [
    f"{st}_{k}_s" for st in STAGES for k in ("start", "end")
]
VISIT_COLS = ["visit_id", "date", "day_of_week", "period", "duration_s",
              "browse_servers", "checkout_servers", "n_balked",
              "data_source", "notes"]


@dataclass
class Observations:
    visits: pd.DataFrame
    customers: pd.DataFrame
    path: str

    @property
    def synthetic(self) -> bool:
        return bool(self.visits["data_source"].astype(str).str.upper().str.contains("SYNTH").any())

    @property
    def field_observed(self) -> bool:
        return bool(self.visits["data_source"].astype(str).str.upper().str.contains("FIELD-OBSERVED").any())

    @property
    def visit_ids(self) -> list:
        return list(self.visits["visit_id"])


def load(folder) -> Observations:
    folder = Path(folder)
    visits = pd.read_csv(folder / "visits.csv")
    customers = pd.read_csv(folder / "customers.csv")
    if "n_balked" in visits:
        visits["n_balked"] = visits["n_balked"].fillna(0).astype(int)
    if "data_source" not in visits:
        visits["data_source"] = "UNSPECIFIED"
    return Observations(visits, customers, str(folder))


def has_data(folder) -> bool:
    folder = Path(folder)
    try:
        c = folder / "customers.csv"
        v = folder / "visits.csv"
        return c.exists() and v.exists() and len(pd.read_csv(c)) > 0 and len(pd.read_csv(v)) > 0
    except Exception:
        return False


def check(obs: Observations) -> list[tuple[str, str]]:
    """Return a list of (level, message); level is 'ERROR' or 'WARN'."""
    out = []
    miss_c = [c for c in CUST_COLS if c not in obs.customers.columns]
    miss_v = [c for c in VISIT_COLS if c not in obs.visits.columns]
    if miss_c:
        out.append(("ERROR", f"customers.csv is missing columns: {miss_c}"))
    if miss_v:
        out.append(("ERROR", f"visits.csv is missing columns: {miss_v}"))
    if miss_c or miss_v:
        return out
    v, c = obs.visits, obs.customers
    if v["visit_id"].duplicated().any():
        out.append(("ERROR", "Duplicate visit_id in visits.csv"))
    unknown = set(c["visit_id"]) - set(v["visit_id"])
    if unknown:
        out.append(("ERROR", f"customers.csv has visit_id not in visits.csv: {sorted(unknown)}"))
    if c.duplicated(["visit_id", "customer_id"]).any():
        out.append(("ERROR", "Duplicate (visit_id, customer_id) rows in customers.csv"))
    for col in ("duration_s", "browse_servers", "checkout_servers"):
        if (pd.to_numeric(v[col], errors="coerce").fillna(0) <= 0).any():
            out.append(("ERROR", f"visits.csv: {col} must be > 0 in every row"))

    for st in STAGES:
        s, e = c[f"{st}_start_s"], c[f"{st}_end_s"]
        bad = int((e < s).sum())
        if bad:
            out.append(("ERROR", f"{bad} rows have {st}_end_s < {st}_start_s"))
    for a, b in zip(STAGES[:-1], STAGES[1:]):
        bad = int((c[f"{b}_start_s"] < c[f"{a}_end_s"] - 1e-9).sum())
        if bad:
            out.append(("WARN", f"{bad} rows start '{b}' before '{a}' ended "
                                 f"(is the process really in series?)"))
    bad = int((c["browse_start_s"] < c["arrival_s"] - 1e-9).sum())
    if bad:
        out.append(("ERROR", f"{bad} rows have browse_start_s < arrival_s"))
    if len(v) < 2:
        out.append(("WARN", "Fewer than 2 visits - the brief expects 2-3 visits across different periods."))
    for st in STAGES:
        n = int(((c[f"{st}_end_s"] - c[f"{st}_start_s"]) > 0).sum())
        if n < 30:
            out.append(("WARN", f"Only {n} usable '{st}' service times (aim for 30+ for a defensible fit)."))
    merged = c.merge(v[["visit_id", "duration_s"]], on="visit_id", how="left")
    if (merged["arrival_s"] > merged["duration_s"]).any():
        out.append(("ERROR", "Some arrival_s values are later than the visit duration_s"))
    return out


def visit_arrays(obs: Observations, vid):
    v = obs.visits[obs.visits["visit_id"] == vid].iloc[0]
    c = obs.customers[obs.customers["visit_id"] == vid].sort_values("arrival_s")
    arrival = c["arrival_s"].to_numpy(float)
    starts = {st: c[f"{st}_start_s"].to_numpy(float) for st in STAGES}
    ends = {st: c[f"{st}_end_s"].to_numpy(float) for st in STAGES}
    servers = {st: int(v[f"{st}_servers"]) for st in STAGES}
    return arrival, starts, ends, servers, float(v["duration_s"]), int(v.get("n_balked", 0) or 0)


def observed_metrics(obs: Observations, vid) -> dict:
    arrival, starts, ends, servers, T, balked = visit_arrays(obs, vid)
    return compute_metrics(arrival, starts, ends, servers, T, 0.0, balked)


def all_observed_metrics(obs: Observations) -> pd.DataFrame:
    rows = []
    for vid in obs.visit_ids:
        m = observed_metrics(obs, vid)
        m["visit_id"] = vid
        rows.append(m)
    return pd.DataFrame(rows).set_index("visit_id")


def observed_rate_per_hr(obs: Observations, vid) -> float:
    """Arrival rate = all customers who arrived (including those who later reneged) / window hours.
    The 'balked' count in visits.csv should match the number of customers in customers.csv
    with NaN checkout_start_s for that visit. We do NOT add them again - they're already in the CSV."""
    arrival, _, _, _, T, _ = visit_arrays(obs, vid)
    return float(np.isfinite(arrival).sum() / (T / 3600.0))


def service_samples(obs: Observations, stage: str) -> np.ndarray:
    c = obs.customers
    d = (c[f"{stage}_end_s"] - c[f"{stage}_start_s"]).to_numpy(float)
    return d[np.isfinite(d) & (d > 0)]


def interarrivals_by_visit(obs: Observations) -> dict:
    return {vid: visit_arrays(obs, vid)[0] for vid in obs.visit_ids}
