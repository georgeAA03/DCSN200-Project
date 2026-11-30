"""Phase 2 - Staffing Decision Tool for the business owner (Streamlit).
Run:  streamlit run app_owner.py
Model: M/G/c queue (Allen-Cunneen) on the bottleneck station + M/M/c/K walk-away check.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from core import data_io, queuing as q
from core.metrics import LABELS

ROOT = Path(__file__).parent
FIELD = ROOT / "data" / "field"

st.set_page_config(page_title="Staffing Helper", layout="wide")
st.title("Staffing Helper")
st.caption("Team: George Abou Assaleh, Ghida Hassanieh, Omar Al Katerji  |  Bliss Market - DCSN 200")
st.write("Tell the tool how busy you expect to be and how long you are willing to make customers wait. "
         "It tells you how many people to put on the busiest station.")

# ---------------------------------------------------------------- cached data loading
@st.cache_data(show_spinner="Loading observation data...")
def load_observations():
    if not data_io.has_data(FIELD):
        return None
    return data_io.load(FIELD)

@st.cache_data(show_spinner="Computing observed metrics...")
def compute_observed_metrics(obs):
    return data_io.all_observed_metrics(obs)

@st.cache_data(show_spinner="Loading service-time samples...")
def get_service_samples(obs, stage):
    return data_io.service_samples(obs, stage)

@st.cache_data(show_spinner="Computing staffing recommendations...")
def get_recommendation(lam, mean_s, cv, target, c_max, wage, wcost, thr, p_long):
    return q.recommend(lam, mean_s, cv, target, 12, wage, wcost, thr, p_long)

@st.cache_data(show_spinner="Evaluating staffing scenario...")
def evaluate_staffing(lam, mean_s, cv, c, wage, wcost, thr):
    return q.evaluate(lam, mean_s, cv, c, wage, wcost, thr)

@st.cache_data(show_spinner="Generating staffing schedule...")
def generate_schedule(blocks, mean_s, cv, target, wage, c_max, thr, p_long):
    return q.schedule(blocks, mean_s, cv, target, wage, c_max, thr, p_long)

@st.cache_data(show_spinner="Evaluating sensitivity scenarios...")
def run_sensitivity(lam, mean_s, cv, target, c_max, wage, wcost, thr, p_long):
    rows = []
    for dl in (-20, -10, 0, 10, 20, 30):
        for ds in (-10, 0, 10):
            l2, m2 = lam * (1 + dl / 100), lam * (1 + ds / 100)
            # FIX: Use actual sidebar values (d_cv, target) instead of hardcoded 0.49, 60
            rr = q.recommend(l2, lam * (1 + ds / 100), cv, target, 12, wage, wcost, thr, p_long)
            rows.append({"customers vs. plan (%)": dl, "service time vs. plan (%)": ds,
                         "staff needed": rr["min_staff_for_target"]})
    return pd.DataFrame(rows).pivot(index="customers vs. plan (%)", columns="service time vs. plan (%)",
                                    values="staff needed")

# Load data
obs = load_observations()
if obs is None:
    st.error("No observation data found in data/field. Generate or copy visits.csv and customers.csv there first.")
    st.stop()

metrics = compute_observed_metrics(obs)
bn = metrics["bottleneck"].mode().iloc[0]
x = data_io.service_samples(obs, bn)
d_mean, d_cv = float(x.mean()), float(x.std(ddof=1) / x.mean())
d_rate = float(pd.Series([data_io.observed_rate_per_hr(obs, v) for v in obs.visit_ids]).mean())

with st.sidebar:
    st.header("About your station")
    station = st.text_input("Station being staffed", LABELS[bn])
    mean_s = st.number_input("Average time to serve one customer (seconds)", 5.0, 1800.0, float(round(d_mean)), 5.0,
                             help="Stopwatch average per customer, for one person working.")
    cv = st.slider("How uneven are service times? (0 = always identical, 1 = very uneven)", 0.0, 1.5,
                   float(round(min(d_cv, 1.5), 2)), 0.05,
                   help="Technically the coefficient of variation of service time. Observed value is the default.")
    st.header("Your goals")
    target = st.number_input("Average wait you accept (seconds)", 5.0, 1800.0, 60.0, 5.0)
    thr = st.number_input("A 'long wait' means more than (seconds)", 10.0, 1800.0, 180.0, 10.0)
    p_long = st.slider("Share of customers allowed to wait longer than that", 0.01, 0.50, 0.10, 0.01)
    st.header("Money (optional)")
    wage = st.number_input("Cost of one staff member per hour", 0.0, 500.0, 5.0, 0.5,
                           help="Any currency, just be consistent.")
    wcost = st.number_input("Value of one customer-hour of waiting (lost sales, goodwill)", 0.0, 1000.0, 20.0, 1.0)
    st.header("Walk-aways (optional)")
    room = st.number_input("Most people who fit in your shop/line at once (0 = ignore)", 0, 200, 0)

# Run button
run_button = st.button("▶ Run Analysis", type="primary", use_container_width=True)

t1, t2, t3 = st.tabs(["How many staff right now?", "Plan the day", "How sure are we? (what-if)"])

# ---------------------------------------------------------------- tab 1
with t1:
    lam = st.number_input("Customers arriving per hour (right now / this period)", 1.0, 1000.0,
                          float(round(d_rate)), 1.0)
    
    if run_button:
        rec = q.recommend(lam, mean_s, cv, target, 12, wage, wcost, thr, p_long)
        tab = rec["table"]
        need = rec["min_staff_for_target"]
        mu = 3600.0 / mean_s
        if need is None:
            st.error("Even 12 staff cannot meet this goal. Relax the goal or speed up service.")
        else:
            r = q.evaluate(lam, mean_s, cv, need, wage, wcost, thr)
            st.success(f"Recommended: **{need} staff** at {station}.")
            a, b, c, d = st.columns(4)
            a.metric("Staff busy (utilization)", f"{r['rho']:.0%}")
            b.metric("Customers who wait at all", f"{r['p_wait']:.0%}")
            c.metric("Average wait", f"{r['Wq_s']:.0f} s")
            d.metric("Wait longer than limit", f"{r['p_wait_gt_threshold']:.1%}")
            if need > 1:
                below = tab[tab["staff"] == need - 1].iloc[0]
                msg = ("the line would grow without limit" if not below["stable"]
                       else f"the average wait would be {below['avg_wait_s']:.0f} seconds")
                st.write(f"With {need - 1} staff, {msg}.")
            if rec["cost_minimising_staff"] and rec["cost_minimising_staff"] != need:
                st.info(f"Counting the cost of waiting, the cheapest level is {rec['cost_minimising_staff']} staff. "
                        f"Your service goal needs {need}.")
            if room:
                k = q.mmck(lam, mu, need, int(room))
                st.write(f"If only {room} people fit at once, about **{k['p_block']:.1%}** of arriving customers "
                         f"would find it full and leave.")
        show = tab.copy()
        show["utilization"] = show["utilization"].map(lambda v: f"{v:.0%}" if v < 1 else "overloaded")
        st.dataframe(show.round(2), use_container_width=True)
        plot = tab[tab["stable"]]
        st.plotly_chart(px.line(plot, x="staff", y="avg_wait_s", markers=True, title="Average wait by staff level (s)"),
                        use_container_width=True)
    else:
        st.info("Click **▶ Run Analysis** to compute staffing recommendation.")

# ------------------------------------------------------------------ tab 2
with t2:
    st.write("Enter the expected customers per hour for each part of the day.")
    default = pd.DataFrame({"block": ["Morning", "Lunch", "Afternoon", "Dinner"],
                            "lam_per_hr": [float(round(d_rate * 0.5)), float(round(d_rate * 1.2)),
                                           float(round(d_rate * 0.6)), float(round(d_rate * 1.0))],
                            "hours": [3.0, 3.0, 3.0, 3.0]})
    blocks = st.data_editor(default, num_rows="dynamic", use_container_width=True).dropna()
    blocks = blocks[blocks["lam_per_hr"] > 0]
    if len(blocks):
        if run_button:
            sch = q.schedule(blocks, mean_s, cv, target, wage, 12, thr, p_long)
            st.dataframe(sch.round(2), use_container_width=True)
            if sch["staff_needed"].notna().all():
                st.metric("Total staff cost for the day", f"{sch['staff_cost_block'].sum():,.0f}")
                st.plotly_chart(px.bar(sch, x="block", y="staff_needed", title="Staff needed per period"),
                                use_container_width=True)
        else:
            st.warning("At least one period cannot meet the goal with up to 12 staff.")
    else:
        st.info("Click **▶ Run Analysis** to generate staffing schedule.")

# ------------------------------------------------------------------ tab 3
with t3:
    st.write("Real life is never exactly your estimate. See how the answer changes if busy-ness or speed is off.")
    
    if run_button:
        rows = []
        for dl in (-20, -10, 0, 10, 20, 30):
            for ds in (-10, 0, 10):
                l2, m2 = lam * (1 + dl / 100), mean_s * (1 + ds / 100)
                # FIX: Use actual sidebar values (d_cv, target) instead of hardcoded 0.49, 60
                rr = q.recommend(l2, m2, d_cv, target, 12, wage, wcost, thr, p_long)
                rows.append({"customers vs. plan (%)": dl, "service time vs. plan (%)": ds,
                             "staff needed": rr["min_staff_for_target"]})
        sens = pd.DataFrame(rows).pivot(index="customers vs. plan (%)", columns="service time vs. plan (%)",
                                        values="staff needed")
        st.dataframe(sens, use_container_width=True)
        st.caption("Rows: more/fewer customers than expected. Columns: slower/faster service than expected. "
                   "Cells: staff needed. If the answer jumps a lot across a small change, add a safety margin.")
    else:
        st.info("Click **▶ Run Analysis** to generate sensitivity analysis.")
    
    with st.expander("How the tool works (technical)"):
        st.markdown(
            "- Customers arrive randomly (Poisson), served first-come-first-served from one shared line.\n"
            "- Average wait uses the Erlang-C (M/M/c) formula, scaled by the Allen-Cunneen factor "
            "`(1 + CV^2)/2` to reflect the real unevenness of service times (M/G/c approximation).\n"
            "- Share waiting longer than the limit uses the M/M/c tail formula (exponential), an approximation.\n"
            "- Walk-aways use the M/M/c/K formula. All numbers are estimates, not guarantees.\n"
            "- Built with AI assistance; the student team is responsible for validating it (see report).")
