# 06 - Written Report Template

**Title:** Reducing customer waiting at Bliss Market - Checkout Process
**Team:** George Abou Assaleh, Ghida Hassanieh, Omar Al Katerji  **Date:** 2026-12-02  **Course:** DCSN 200

## 1. Business and process (half page)
- Business: Bliss Market, convenience store near AUB campus.
- The bounded process: from customer entering the store to customer leaving with receipt. Why this process: checkout is the bottleneck causing customer waiting.
- Observation log: visits table (date, day, period, minutes observed, customers tracked).
- Ethics note: permission obtained from the shift manager; AI assistance disclosed to the owner.

## 2. Manual process map
**As-Is BPMN** (our team's As-Is map): Customer → Cashier swimlanes. Steps: Enters market → Searches for item on shelf → [Item found?] → Picks item → Cashier (writes items on paper, calculates manually, receives payment, records transaction manually) → Leaves market. Stock check via notebook. Single cashier, manual paper-and-pen checkout. Queue forms at the cashier.

**To-Be BPMN** (our team's To-Be map): Customer → Inventory assistant → Cashier → Central Database swimlanes. Steps: Enters market → Searches for item on shelf → [Item found?] → Picks item → Inventory assistant (receives request, checks availability, retrieves item) → Cashier (receives items, scans/calculates using POS, receives payment) → Leaves market. POS replaces manual calculation; central database tracks stock.

Include: steps, staff per step, average time per step, where queues form.

## 3. Phase 1 diagnostic summary (max 2 pages)
1. Data collected: 83 customers, 3 visits, arrival rate by period (V1: 21.6/hr, V2: 15.8/hr, V3: 24.7/hr).
2. Current-state results table (observed): throughput, avg time in system, wait before each stage, utilization per stage.
3. The bottleneck: **Checkout service (cashier)**, utilization 0.51–0.66 (highest of both stages), capacity 31/hr vs browse ~134/hr.
4. Digital twin validation: summary table from Tab 4, discrepancies and what you did.
5. Redesign proposed (one change, linked to a course concept) and the paired simulation comparison with 95% CI.
6. The decision carried into Phase 2: "How many staff should be on the busiest station in each period?"

## 4. Phase 2 - Decision-support tool
- Why queuing (and not EOQ, LP or PERT): Phase 1 shows customers accumulate in front of the cashier; the lever is staffing; arrivals are random; the output is wait time. That is a staffing/wait-time problem -> queuing model (brief, Phase 2).
- Manual formulation (decision variable, parameters, constraints, objective) - paste from doc 03.
- Model selected: M/G/c with Allen-Cunneen, why; assumptions in the log (attach doc 05).
- Hand calculation vs tool (doc 04 table A) and any discrepancy.
- Sensitivity: what happens at +/-20% demand and +/-10% service time (owner tool Tab 3).

## 5. Recommendation to the owner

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

## 6. Beyond the course
Discrete-event simulation: how the simulator works in our own words, its limits (needs good service-time data, ignores customers' mood), and why the course queuing model alone was not enough to validate the process.

## 7. Limitations
Visit count, seasonality, observer error, data we could not see, steady-state assumption, anonymization. V3 arrivals are bursty (dispersion 3.43) - Poisson assumption breaks down. Twin ignores reneging (7/35 left on V3); baseline validation runs without balking. Checkout handover timestamps have 0 s gaps due to recording protocol (handover time folded into service time).

## Appendices
A. Observation sheets (scan)  B. Assumptions log  C. Validation record  D. Owner guide  E. AI usage statement (what AI produced, what we verified)