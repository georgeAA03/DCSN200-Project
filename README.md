# DCSN 200 - Diagnose and Decide (Process Digital Twin + Staffing Decision Tool)

Checkout process at Bliss Market (convenience store near AUB): customer enters → browses shelf → checkout at cashier.
**You collect the real data**; every tool reads it from CSV files in `data/field/`.

**Team:** George Abou Assaleh, Ghida Hassanieh, Omar Al Katerji  
**Course:** DCSN 200 - Operations Management  |  **Submission:** Moodle, Nov 27, 2026

## Quick start (Windows)
```
cd d:\DCSN200_Project
.venv\Scripts\python.exe -m streamlit run app_twin.py      (or double-click RUN_DIGITAL_TWIN.bat)
.venv\Scripts\python.exe -m streamlit run app_owner.py     (or double-click RUN_STAFFING_HELPER.bat)
.venv\Scripts\python.exe -m pytest -q                      (17 tests)
```
On another machine: `python -m venv .venv`, then `.venv\Scripts\pip install -r requirements.txt`.

## Live Apps (Streamlit Cloud)
No install needed — just click:

| App | Link |
|-----|------|
| **Digital Twin** (Phase 1) | <https://dcsn200-project-app-twin.streamlit.app/> |
| **Staffing Helper** (Phase 2) | <https://dcsn200-project-app-owner.streamlit.app/> |

## Order of work
1. Send permission messages (`docs/02`). Collect data with the protocol (`docs/01`). Draw the manual map.
2. Create `data/field/visits.csv` and `data/field/customers.csv` from your observation sheets.
3. Open the twin (`app_twin.py`): check Data, fit distributions, run Validation, choose a Redesign, save outputs.
4. The bottleneck should be checkout (cashier). The redesign options: implement Omega POS (faster service) or add a second cashier.
5. Write the manual formulation (`docs/03`) before touching the owner tool; run the hand check (`docs/04`).
6. Fill the assumptions log (`docs/05`), report (`docs/06`), owner guide (`docs/07`), rehearse (`docs/08`).
7. Zip everything (without `.venv`) and submit on Moodle by Nov 27.

## Layout
| Path | What |
|---|---|
| `core/sim.py` | Discrete-event simulator (heap of server-free times, common random numbers) |
| `core/metrics.py` | One metric definition used for field and simulated data |
| `core/fitting.py`, `core/distributions.py` | Distribution fitting (AIC, KS), arrival diagnostics |
| `core/validate.py` | Twin vs field validation (95% band) |
| `core/queuing.py` | Erlang-C, Allen-Cunneen M/G/c, M/M/c/K, staffing schedule |
| `app_twin.py` | Phase 1 interactive digital twin |
| `app_owner.py` | Phase 2 owner checkout-staffing tool |
| `tests/` | Theory checks and hand-calculation checks |
| `docs/` | Protocol, permission texts, formulation, validation, assumptions log, report, owner guide, defense prep |

## Limits (be honest about them)
- The tool is as good as your data. With under 30 timings per stage the fit is weak (the app warns).
- The 2-stage series layout is assumed (browse → checkout). If the real flow differs, change `STAGES` in `core/metrics.py`.
- Phase 2 treats each period as steady state and uses an approximation (Allen-Cunneen) for non-exponential service.
