# DCSN 200 - Bliss Market Digital Twin & Staffing Tool

## Quick Start (Windows)

### Option 0: Live Apps (Streamlit Cloud) — No Install
| App | Link |
|-----|------|
| **Digital Twin** (Phase 1) | <https://dcsn200-project-app-twin.streamlit.app/> |
| **Staffing Helper** (Phase 2) | <https://dcsn200-project-app-owner.streamlit.app/> |

### Option 1: One-Time Setup (Recommended)
**Double-click `SETUP.bat` once** - it will:
1. Auto-install Python (via Windows built-in winget) if missing
2. Install all dependencies

Then double-click to run:
| File | What it does |
|------|--------------|
| `RUN_DIGITAL_TWIN.bat` | **Process Digital Twin** - validate model, test redesigns, see bottlenecks |
| `RUN_STAFFING_HELPER.bat` | **Staffing Decision Tool** - tells owner how many cashiers to schedule |

A browser window opens automatically at `http://localhost:8501`. Close the console window to stop.

### Option 2: Manual (if Python already installed)
```cmd
cd D:\DCSN200_Project\project_dcsn
pip install -r requirements.txt
python -m streamlit run app_twin.py
```

---

## What's Inside

### Data (Real Field Observations)
- `data/field/visits.csv` - 3 observation visits (Wed Lunch, Fri Dinner, Sat Lunch)
- `data/field/customers.csv` - 83 real customer timestamps
- `data/field/reneged.csv` - 8 customers who left the queue

### Phase 1: Digital Twin (`app_twin.py`)
1. **Data** - View the raw observations
2. **Observed Process** - Throughput, wait times, utilization, bottleneck
3. **Distributions** - Service-time fits (browse: lognormal, checkout: gamma)
4. **Validation** - Twin vs real data (all key metrics in 95% band; V3 wait in band, but mean 59% below observed)
5. **Redesign** - Compare "add 2nd cashier" vs "faster POS" with 95% CI
6. **What-if** - Capacity curve vs demand

### Phase 2: Staffing Tool (`app_owner.py`)
- **Tab 1**: How many cashiers right now? (enter customers/hr → get staff count)
- **Tab 2**: Plan the day (enter demand per period → get schedule + cost)
- **Tab 3**: Sensitivity (what if demand is ±20%?)

---

## Key Results (from real data)

**Target sensitivity table (tail constraint ON: max 10% over 180 s):**

| Target avg wait | V1 (Wed lunch, 21.6/hr) | V2 (Fri dinner, 15.8/hr) | V3 (Sat lunch, 24.7/hr) | Added cost/day ($5/hr × hours) |
|---|---|---|---|---|
| ≤ 60 s | 2 cashiers | 2 cashiers | 2 cashiers | $60 (1.25h+1.33h+1.42h ≈ 4h × 2 cashiers) |
| ≤ 120 s | 2 cashiers | 2 cashiers | 2 cashiers | $60 |
| ≤ 180 s | 2 cashiers | 2 cashiers | 2 cashiers | $60 |

*Parameters: mean service = 115 s, CV = 0.49, wage = $5/hr, wait cost = $20/cust-hr, max 10% over 180 s. Periods: V1=75min, V2=80min, V3=85min.*

**With tail constraint OFF (avg wait only):**

| Target avg wait | V1 (Wed lunch, 21.6/hr) | V2 (Fri dinner, 15.8/hr) | V3 (Sat lunch, 24.7/hr) |
|---|---|---|---|
| ≤ 60 s | 2 cashiers | 2 cashiers | 2 cashiers |
| ≤ 120 s | **2 cashiers** | 1 cashier | 2 cashiers |
| ≤ 180 s | 1 cashier | 1 cashier | 2 cashiers |

The tail constraint (≤10% over 180 s) is the binding limit for V1 and V2 at relaxed wait targets.

**With 60 s target + tail constraint (all three periods need 2 cashiers):**

| Period | Customers/hr | Staff now | Staff recommended | Model avg wait (1 cashier) | Observed avg wait | P(wait > 180s, model) | Added cost/day (1 extra cashier) |
|---|---|---|---|---|---|---|---|
| V1 (Wed Lunch) | 21.6 | 1 | **2** | 158 s | 76 s | 42% | $6.25 (75 min × 1 × $5/hr) |
| V2 (Fri Dinner) | 15.8 | 1 | **2** | 72 s | 107 s | 23% | $6.67 (80 min × 1 × $5/hr) |
| V3 (Sat Lunch) | 24.7 | 1 | **2** | 265 s | 398 s | 57% | $7.08 (85 min × 1 × $5/hr) |

**Plain statement:** "With a 60-second average wait target AND at most 10% of customers waiting over 180 seconds, all three periods need a second cashier. Adding a second cashier at Saturday lunch cuts the simulated checkout wait from **163 s to 11.6 s** (95% CI on difference: −164 to −139 s). The formula predicts a cut from 265 s to ~13 s. The real Saturday wait (~398 s) is underestimated by the twin by ~60% and by the formula by ~33%, due to bursty arrivals and unmodeled reneging, so the real benefit is likely larger. A POS that makes service 25% faster reduces simulated Saturday wait to ~63 s but still needs 2 cashiers at this demand level. If the owner relaxes the tail constraint to only care about average wait, Friday dinner could run with 1 cashier at 120 s target; Wednesday lunch still needs 2 cashiers at 120 s (model wait 158 s). Total added cost for all three periods is about $20/day (one extra cashier per period)."

**Bottleneck**: Checkout (cashier) - utilization 51–66%, capacity 31/hr vs browse ~134/hr

**Validation**: All key metrics (throughput, bottleneck, utilization) within simulation 95% band. V3 wait in band, but mean 59% below observed (sim 163s vs obs 398s, band 32-519s). Twin ignores reneging; baseline validation runs without balking. V3 simulated throughput 22.0/hr is ~11% above observed 19.8/hr (band 15.5-27.5), same reneging gap since twin completes more customers than the 28 observed.

---

## Files for Submission (Moodle)

- `data/field/` - Real observation data (CSV)
- `app_twin.py` - Phase 1 Digital Twin
- `app_owner.py` - Phase 2 Owner Tool
- `core/` - Simulation, metrics, fitting, validation, queuing
- `tests/` - 17 automated tests vs closed-form theory
- `docs/` - Protocol, assumptions log, validation record, report template, owner guide, defense prep
- `SETUP.bat` - One-time setup (auto-installs Python + deps)
- `RUN_DIGITAL_TWIN.bat` / `RUN_STAFFING_HELPER.bat` - One-click launchers

---

## Team
- George Abou Assaleh
- Ghida Hassanieh  
- Omar Al Katerji

**Course**: DCSN 200 - Operations Management  
**Submission**: Dec 2, 2026

## Contact
gja07@mail.aub.edu / gne06@mail.aub.edu / ome35@mail.aub.edu