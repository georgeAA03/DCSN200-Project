"""Phase 2 validation: tool output vs. a calculation done by hand (documented in docs/04)."""

import pytest

from core import queuing as q


def test_one_server_by_hand():
    # a = 30/40 = 0.75 ; rho = 0.75 ; Lq(M/M/1) = rho^2/(1-rho) = 2.25 ; Wq = 2.25/30 h = 270 s
    # Allen-Cunneen factor (1 + 0.25)/2 = 0.625  ->  Wq = 168.75 s
    r = q.evaluate(30, 90, 0.5, 1)
    assert r["rho"] == pytest.approx(0.75)
    assert r["Wq_s"] == pytest.approx(168.75, abs=1e-6)


def test_two_servers_by_hand():
    # a = 0.75, rho = 0.375
    # B1 = .75/(1+.75) = 0.428571 ; B2 = .75*B1/(2+.75*B1) = 0.138462
    # C = B2/(1 - rho(1-B2)) = 0.138462/0.676923 = 0.204545
    # Lq = C*rho/(1-rho) = 0.122727 ; Wq = Lq/30 h = 14.727 s ; x0.625 = 9.205 s
    r = q.evaluate(30, 90, 0.5, 2)
    assert r["p_wait"] == pytest.approx(0.204545, abs=1e-6)
    assert r["Lq"] == pytest.approx(0.122727 * 0.625, abs=1e-5)
    assert r["Wq_s"] == pytest.approx(9.205, abs=1e-3)


def test_tail_probability_by_hand():
    # P(Wq > 60 s), c=2: C * exp(-(c mu - lam) t) = 0.204545 * exp(-(80-30) * 60/3600) = 0.204545*exp(-0.8333)
    assert q.p_wait_longer_than(30, 40, 2, 60) == pytest.approx(0.204545 * 0.434598, abs=1e-5)


def test_recommendation_by_hand():
    # target avg wait 60 s : c=1 gives 168.75 s (too long), c=2 gives 9.2 s (ok)  ->  2 staff
    assert q.recommend(30, 90, 0.5, 60)["min_staff_for_target"] == 2


def test_v3_hand_calculation():
    # V3: lambda=24.7/hr, mean service=114.95s, CV=0.487
    # mu = 3600/114.95 = 31.32/hr, a = 24.7/31.32 = 0.789
    # c=1: rho=0.789, Lq=rho^2/(1-rho)=2.94, Wq=429s, Allen-Cunneen=265s
    # c=2: rho=0.395, B1=0.441, B2=0.148, C=0.223, Wq=21.2s, Allen-Cunneen=13.1s
    r = q.evaluate(24.7, 114.95, 0.487, 1)
    assert r["Wq_s"] == pytest.approx(265, abs=1)
    r = q.evaluate(24.7, 114.95, 0.487, 2)
    assert r["Wq_s"] == pytest.approx(13.1, abs=0.5)
