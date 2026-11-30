"""Phase 1 - Process Digital Twin (Streamlit).  Run:  streamlit run app_twin.py"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import data_io, validate
from core.metrics import LABELS, STAGES
from core.sim import compare_scenarios, make_stages, replicate, summarize_reps

ROOT = Path(__file__).parent
FIELD = ROOT / "data" / "field"

st.set_page_config(page_title="Process Digital Twin", layout="wide")
st.title("Process Digital Twin - current state vs redesign")
st.caption("Team: George Abou Assaleh, Ghida Hassanieh, Omar Al Katerji  |  Bliss Market - DCSN 200")

# ---------------------------------------------------------------- cached data loading
@st.cache_data(show_spinner="Loading observation data...")
def load_observations():
    if not data_io.has_data(FIELD):
        return None
    return data_io.load(FIELD)

@st.cache_data(show_spinner="Checking data quality...")
def check_data_quality(obs):
    return data_io.check(obs)

@st.cache_data(show_spinner="Fitting service-time distributions...")
def build_specifications(obs, families):
    return validate.build_specs(obs, families)

@st.cache_data(show_spinner="Computing observed metrics...")
def compute_observed_metrics(obs):
    return data_io.all_observed_metrics(obs)

# Cache key includes reps and balk_queue so changing slider invalidates cache
@st.cache_data(show_spinner="Running validation simulations...")
def run_validation(obs, specs, reps, balk_queue):
    return validate.validate_all(obs, specs, reps=reps, balk_queue=balk_queue)

@st.cache_data(show_spinner="Running redesign simulations...")
def run_redesign(rate, T, base_stages, new_stages, reps, seed, balk_queue):
    return compare_scenarios(rate, T, base_stages, new_stages, reps, 1000, 0.0, None)

@st.cache_data(show_spinner="Running what-if simulations...")
def run_whatif(rate, T, stages, reps, seed):
    return replicate(rate, T, stages, reps, seed, 0.0, None)

obs = load_observations()
if obs is None:
    st.error("No observation data found in data/field. Generate or copy visits.csv and customers.csv there first.")
    st.stop()

# -------- SIDEBAR CONTROLS --------
reps = st.sidebar.slider("Simulation replications", 20, 200, 50, 10)  # Reduced max for free tier
run_button = st.sidebar.button("▶ Run Simulation", type="primary", use_container_width=True)

issues = check_data_quality(obs)
specs_fam = {}
with st.sidebar.expander("Service-time distribution per stage", expanded=False):
    for s in STAGES:
        specs_fam[s] = st.selectbox(LABELS[s], ["best by AIC", "lognormal", "gamma", "exponential", "empirical"],
                                    key=f"fam_{s}")
families = {k: (None if v == "best by AIC" else v) for k, v in specs_fam.items()}

if any(level == "ERROR" for level, _ in issues):
    for level, msg in issues:
        (st.error if level == "ERROR" else st.warning)(msg)
    st.stop()

specs, fit_tables = build_specifications(obs, families)
obs_metrics = compute_observed_metrics(obs)

tabs = st.tabs(["1 Data", "2 Observed process", "3 Distributions", "4 Validation",
                "5 Redesign", "6 What-if"])

# ---------------------------------------------------------------- 1 data
with tabs[0]:
    st.subheader("Observation sessions")
    st.dataframe(obs.visits, use_container_width=True)
    c = obs.customers
    st.write(f"{len(c)} customers tracked across {len(obs.visits)} visits.")
    for level, msg in issues:
        st.warning(msg)
    if not issues:
        st.success("All data-quality checks passed.")

# ---------------------------------------------------------------- 2 observed
with tabs[1]:
    st.subheader("What was observed (same formulas are applied to the simulation)")
    show = obs_metrics[["arrivals", "completed", "throughput_per_hr", "sojourn_mean_s", "sojourn_p90_s",
                        "bottleneck"] + [f"util_{s}" for s in STAGES] + [f"wait_{s}_mean_s" for s in STAGES]
                       + [f"maxq_{s}" for s in STAGES]]
    st.dataframe(show.round(2), use_container_width=True)
    u = pd.DataFrame({"stage": [LABELS[s] for s in STAGES],
                      "utilization": [obs_metrics[f"util_{s}"].mean() for s in STAGES],
                      "mean wait (s)": [obs_metrics[f"wait_{s}_mean_s"].mean() for s in STAGES]})
    a, b = st.columns(2)
    a.plotly_chart(px.bar(u, x="stage", y="utilization", title="Utilization by stage (higher = tighter)"),
                   use_container_width=True)
    b.plotly_chart(px.bar(u, x="stage", y="mean wait (s)", title="Average wait before each stage"),
                   use_container_width=True)
    bn = obs_metrics["bottleneck"].mode().iloc[0]
    st.info(f"Bottleneck by utilization: **{LABELS[bn]}** "
            f"(highest utilization in {int((obs_metrics['bottleneck'] == bn).sum())} of {len(obs_metrics)} visits).")

# ---------------------------------------------------------------- 3 distributions
with tabs[2]:
    st.subheader("Fitting service times (location fixed at 0, maximum likelihood)")
    for s in STAGES:
        x = data_io.service_samples(obs, s)
        l, r = st.columns([1, 1])
        t = pd.DataFrame(fit_tables[s])[["family", "aic", "ks_p", "fit_mean", "fit_cv"]]
        l.markdown(f"**{LABELS[s]}** - n={len(x)}, mean={x.mean():.1f}s, CV={x.std(ddof=1) / x.mean():.2f}")
        l.dataframe(t.round(3), use_container_width=True)
        l.caption(f"Used in simulation: **{specs[s]['kind']}** (mean {specs[s]['mean']:.1f}s, cv {specs[s]['cv']:.2f}). "
                  "Lower AIC = better trade-off between fit and complexity.")
        fig = px.histogram(x, nbins=25, histnorm="probability density", title=f"{LABELS[s]} service times (s)")
        r.plotly_chart(fig, use_container_width=True)
    st.markdown("**Arrival process check**")
    from core.fitting import arrival_diagnostics
    rows = []
    for vid, arr in data_io.interarrivals_by_visit(obs).items():
        T = float(obs.visits.set_index("visit_id").loc[vid, "duration_s"])
        d = arrival_diagnostics(arr, T)
        d["visit_id"] = vid
        rows.append(d)
    st.dataframe(pd.DataFrame(rows).set_index("visit_id").round(3), use_container_width=True)
    st.caption("Poisson arrivals => inter-arrival CV near 1, dispersion index near 1, KS p-value not tiny. "
               "If these fail (e.g. lunch rush), say so in the assumptions log and simulate each period separately.")

# ---------------------------------------------------------------- 4 validation
with tabs[3]:
    st.subheader("Does the twin reproduce what we saw?")
    st.markdown(
        "For each real visit we run the simulator with **that visit's** arrival rate, staffing and window length, "
        "many times. One real visit is a single random draw, so the fair test is whether the observed value falls "
        "inside the simulation's 95% band (2.5th-97.5th percentile), and whether the **bottleneck** is the same.")
    
    if run_button:
        with st.spinner("Simulating..."):
            vt = run_validation(obs, specs, reps=reps, balk_queue=None)
        vd = validate.verdict(vt)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Metrics inside 95% band", f"{vd['in_band_rate_all']:.0%}")
        c2.metric("Key metrics inside band", f"{vd['in_band_rate_key']:.0%}")
        c3.metric("Bottleneck matches", "YES" if vd["bottleneck_match"] else "NO")
        c4.metric("Throughput within 10%", "YES" if vd["throughput_within_10pct"] else "NO")
        if vd["pass"]:
            st.success("Validation passed: bottleneck and throughput reproduced, and >=70% of metrics inside the band.")
        else:
            st.error("Validation NOT passed. Investigate before using the redesign: check data quality, "
                     "the arrival-process assumption, and the chosen distributions.")
        disp = vt.copy()
        for col in ("observed", "sim_mean"):
            disp[col] = disp[col].map(lambda v: f"{v:.2f}" if isinstance(v, (int, float, np.floating)) else str(v))
        st.dataframe(disp, use_container_width=True)
        st.download_button("Download validation table (CSV)", vt.to_csv(index=False), "validation.csv")
        st.caption("Percent difference is (simulated mean - observed) / observed. Waits are noisy with a few dozen "
                   "customers per visit; throughput, utilization and the bottleneck are the most reliable checks.")
    else:
        st.info("Click **▶ Run Simulation** in the sidebar to run validation.")

# ---------------------------------------------------------------- 5 redesign
with tabs[4]:
    st.subheader("Redesign: compare against the current state")
    vids = obs.visit_ids
    vsel = st.selectbox("Scenario basis (which visit's demand and staffing)", vids, index=len(vids) - 1)
    _, _, _, base_srv, T_obs, _ = data_io.visit_arrays(obs, vsel)
    base_rate = data_io.observed_rate_per_hr(obs, vsel)
    a, b, c = st.columns(3)
    rate = a.number_input("Arrivals per hour", 1.0, 500.0, float(round(base_rate, 1)), 1.0)
    hours = b.number_input("Window length (hours)", 0.25, 12.0, float(round(T_obs / 3600, 2)), 0.25)
    balk = c.number_input("Customers balk when checkout queue >= (0 = never)", 0, 50, 0)
    st.markdown("**Redesign levers** (course concepts: add capacity at the bottleneck, staffing adjustment, "
                "method improvement / batching = faster service)")
    cols = st.columns(3)
    new_srv, speed = {}, {}
    for i, s in enumerate(STAGES):
        with cols[i]:
            st.markdown(f"**{LABELS[s]}**")
            st.caption(f"Current: {base_srv[s]} server(s)")
            new_srv[s] = st.number_input("Servers", 1, 12, int(base_srv[s]), key=f"ns_{s}")
            pct = st.slider("Service time change (%)", -40, 40, 0, key=f"sp_{s}")
            speed[s] = 1 + pct / 100
    base_st = make_stages(base_srv, specs)
    new_st = make_stages(new_srv, specs, speed)
    bq = int(balk) or None
    if run_button:
        with st.spinner("Simulating both scenarios on identical random numbers..."):
            bdf, ndf, diff = compare_scenarios(rate, hours * 3600, base_st, new_st, reps, 1000, 0.0, None)
        key = ["throughput_per_hr", "sojourn_mean_s", "sojourn_p90_s", "balked"] + \
              [f"wait_{s}_mean_s" for s in STAGES] + [f"util_{s}" for s in STAGES] + [f"maxq_{s}" for s in STAGES]
        key = [k for k in key if k in diff.index]
        st.dataframe(diff.loc[key].round(3), use_container_width=True)
        st.caption("diff = redesign - baseline, averaged over paired runs, with a 95% confidence interval. "
                   "If the interval excludes 0, the difference is statistically real, not noise.")
        m = pd.DataFrame({"scenario": ["Current", "Redesign"],
                          "avg time in system (s)": [bdf["sojourn_mean_s"].mean(), ndf["sojourn_mean_s"].mean()]})
        st.plotly_chart(px.bar(m, x="scenario", y="avg time in system (s)", title="Customer time in system"),
                        use_container_width=True)
        added = sum(max(new_srv[s] - base_srv[s], 0) for s in STAGES)
        st.info(f"Added staff positions in this redesign: **{added}**. Bottleneck after redesign: "
                f"**{LABELS[ndf['bottleneck'].mode().iloc[0]]}** - if it moved, the constraint has shifted.")
    else:
        st.info("Click **▶ Run Simulation** in the sidebar to run redesign comparison.")

# ---------------------------------------------------------------- 6 what-if
with tabs[5]:
    st.subheader("What-if: how much demand can the current setup take?")
    srv = {s: int(st.number_input(f"{LABELS[s]} - servers", 1, 12, int(base_srv[s]), key=f"wi_{s}")) for s in STAGES}
    stg = make_stages(srv, specs)
    rows = []
    for r in np.arange(20, 121, 10):
        d = replicate(float(r), 3600 * 2, make_stages({s: int(base_srv[s]) for s in STAGES}, specs), 33, 77, 0.0, None)
        rows.append({"arrivals_per_hr": r, "throughput_per_hr": d["throughput_per_hr"].mean(),
                     "avg_time_in_system_s": d["sojourn_mean_s"].mean(),
                     **{f"util_{s}": d[f"util_{s}"].mean() for s in STAGES]})
    wi = pd.DataFrame(rows)
    f = px.line(wi, x="arrivals_per_hr", y="avg_time_in_system_s", markers=True,
                title="Time in system vs demand (2-hour window, starts empty)")
    st.plotly_chart(f, use_container_width=True)
    st.dataframe(wi.round(2), use_container_width=True)
    st.caption("The knee in the curve is where the bottleneck saturates: beyond it, waiting explodes.")
