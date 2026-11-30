"""Service-time distribution specs.

A spec is a plain dict so it can be saved, shown and edited:
    {"kind": "lognormal"|"gamma"|"exponential"|"deterministic"|"empirical",
     "mean": seconds, "cv": coefficient of variation, "samples": [...], "scale": 1.0}
`scale` multiplies every sampled time (used for what-if speed changes: 0.85 = 15% faster).
"""
from __future__ import annotations

import numpy as np

KINDS = ["lognormal", "gamma", "exponential", "deterministic", "empirical"]


def sample(spec: dict, n: int, rng: np.random.Generator) -> np.ndarray:
    kind = spec["kind"]
    k = float(spec.get("scale", 1.0))
    if n <= 0:
        return np.zeros(0)
    if kind == "empirical":
        x = rng.choice(np.asarray(spec["samples"], float), size=n, replace=True)
    elif kind == "deterministic":
        x = np.full(n, float(spec["mean"]))
    elif kind == "exponential":
        x = rng.exponential(float(spec["mean"]), n)
    elif kind == "gamma":
        cv = max(float(spec["cv"]), 1e-3)
        x = rng.gamma(1.0 / cv**2, float(spec["mean"]) * cv**2, n)
    elif kind == "lognormal":
        cv = max(float(spec["cv"]), 1e-3)
        s2 = np.log(1.0 + cv**2)
        x = rng.lognormal(np.log(float(spec["mean"])) - s2 / 2.0, np.sqrt(s2), n)
    else:
        raise ValueError(f"Unknown distribution kind: {kind}")
    return x * k


def spec_mean(spec: dict) -> float:
    k = float(spec.get("scale", 1.0))
    if spec["kind"] == "empirical":
        return float(np.mean(spec["samples"])) * k
    return float(spec["mean"]) * k


def spec_cv(spec: dict) -> float:
    kind = spec["kind"]
    if kind == "exponential":
        return 1.0
    if kind == "deterministic":
        return 0.0
    if kind == "empirical":
        x = np.asarray(spec["samples"], float)
        return float(x.std(ddof=1) / x.mean())
    return float(spec["cv"])


def scaled(spec: dict, factor: float) -> dict:
    new = dict(spec)
    new["scale"] = float(spec.get("scale", 1.0)) * float(factor)
    return new
