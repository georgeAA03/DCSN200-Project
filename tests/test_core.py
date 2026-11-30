"""Engine correctness: compare against closed-form queuing theory and hand calculations."""
import math

import numpy as np
import pytest

from core import data_io, queuing as q
from core.fitting import fit_service
from core.sim import make_stages, replicate, simulate


def test_mmc_hand_calculation():
    # lam=10/hr, mu=6/hr, c=2: a=5/3, rho=5/6, P0=1/11, Pw=a^2/(2(1-rho))*P0=0.757575...
    r = q.mmc(10, 6, 2)
    assert r["rho"] == pytest.approx(5 / 6)
    assert r["p_wait"] == pytest.approx(0.7575757, abs=1e-6)
    assert r["Lq"] == pytest.approx(0.7575757 * (5 / 6) / (1 / 6), abs=1e-5)
    assert r["Wq_s"] == pytest.approx(r["Lq"] / 10 * 3600)


def test_mm1_special_case():
    r = q.mmc(8, 10, 1)  # rho=.8, Lq=rho^2/(1-rho)=3.2, Wq=0.4h
    assert r["Lq"] == pytest.approx(3.2)
    assert r["Wq_s"] == pytest.approx(0.4 * 3600)


def test_allen_cunneen_reduces_to_mmc_when_cv_is_one():
    a = q.mgc_allen_cunneen(10, 6, 2, cv_service=1.0)
    b = q.mmc(10, 6, 2)
    assert a["Wq_s"] == pytest.approx(b["Wq_s"])
    # deterministic service halves the M/M/c wait
    assert q.mgc_allen_cunneen(10, 6, 2, 0.0)["Wq_s"] == pytest.approx(b["Wq_s"] / 2)


def test_unstable_system_flagged():
    assert q.mmc(20, 6, 2)["stable"] is False


def test_mmck_blocking_matches_erlang_b_when_K_equals_c():
    lam, mu, c = 10, 6, 3
    assert q.mmck(lam, mu, c, c)["p_block"] == pytest.approx(q.erlang_b(c, lam / mu))


def test_recommend_picks_smallest_feasible_staff():
    rec = q.recommend(40, 90, 0.5, target_avg_wait_s=60, wage_per_hr=5)
    c = rec["min_staff_for_target"]
    tab = rec["table"].set_index("staff")
    assert tab.loc[c, "avg_wait_s"] <= 60
    assert c == 1 or not (tab.loc[c - 1, "stable"] and tab.loc[c - 1, "avg_wait_s"] <= 60)


def test_simulator_matches_mm1_theory():
    # Only the checkout stage matters (browse is near-instant). M/M/1: lam=30/hr, mean=90s
    # -> rho=.75, Wq = rho/(mu-lam) = 0.75/(40-30) h = 270 s.
    fast = {"kind": "deterministic", "mean": 0.01, "cv": 0.0, "scale": 1.0}
    specs = {"browse": fast,
             "checkout": {"kind": "exponential", "mean": 90.0, "cv": 1.0, "scale": 1.0}}
    st = make_stages({"browse": 10, "checkout": 1}, specs)
    df = replicate(30, 40 * 3600, st, reps=40, seed0=7)
    assert df["wait_checkout_mean_s"].mean() == pytest.approx(270, rel=0.08)
    assert df["util_checkout"].mean() == pytest.approx(0.75, rel=0.03)


def test_simulator_matches_mmc_theory():
    specs = {"browse": {"kind": "deterministic", "mean": 0.01, "cv": 0, "scale": 1.0},
             "checkout": {"kind": "exponential", "mean": 120.0, "cv": 1.0, "scale": 1.0}}
    st = make_stages({"browse": 10, "checkout": 2}, specs)
    df = replicate(50, 40 * 3600, st, reps=40, seed0=11)
    theory = q.mmc(50, 30, 2)["Wq_s"]
    assert df["wait_checkout_mean_s"].mean() == pytest.approx(theory, rel=0.08)


def test_common_random_numbers_make_runs_reproducible():
    specs = {s: {"kind": "lognormal", "mean": 40.0, "cv": 0.5, "scale": 1.0}
             for s in ("browse", "checkout")}
    st = make_stages({"browse": 10, "checkout": 1}, specs)
    a = simulate(40, 3600, st, seed=5)
    b = simulate(40, 3600, st, seed=5)
    assert a == b


def test_adding_a_server_at_bottleneck_never_hurts_on_paired_runs():
    specs = {"browse": {"kind": "lognormal", "mean": 30.0, "cv": 0.5, "scale": 1.0},
             "checkout": {"kind": "gamma", "mean": 110.0, "cv": 0.4, "scale": 1.0}}
    base = make_stages({"browse": 10, "checkout": 2}, specs)
    new = make_stages({"browse": 10, "checkout": 3}, specs)
    b = replicate(60, 4500, base, 100, 3)
    n = replicate(60, 4500, new, 100, 3)
    assert (n["wait_checkout_mean_s"] <= b["wait_checkout_mean_s"] + 1e-9).all()
    assert b["bottleneck"].mode().iloc[0] == "checkout"


def test_balking_reduces_arrivals_in_system():
    specs = {s: {"kind": "exponential", "mean": 100.0, "cv": 1.0, "scale": 1.0}
             for s in ("browse", "checkout")}
    st = make_stages({"browse": 10, "checkout": 1}, specs)
    r = simulate(60, 3600, st, seed=2, balk_queue=3)
    assert r["balked"] > 0


def test_fit_recovers_known_lognormal():
    rng = np.random.default_rng(0)
    x = rng.lognormal(math.log(40), 0.5, 600)
    fits = fit_service(x)
    assert fits[0]["family"] in ("lognormal", "gamma")
    assert fits[-1]["family"] == "exponential"


def test_field_data_loads_and_passes_checks():
    obs = data_io.load("data/field")
    assert not [m for m in data_io.check(obs) if m[0] == "ERROR"]
    assert len(obs.visit_ids) == 3
