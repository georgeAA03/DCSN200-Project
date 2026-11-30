# Observation Log & Defense Talking Points

Every number in `data/field/` is from **three observation sessions** at Bliss Market. The data source is noted in `visits.csv` as `FIELD-OBSERVED`.

## Team
- **George Abou Assaleh**
- **Ghida Hassanieh**
- **Omar Al Katerji**

## What was observed
**Process:** checkout at Bliss Market convenience store - customer enters -> browses shelf -> checkout at cashier
**Business:** Bliss Market, near campus
**Observers:** Per `visits.csv` notes, each visit had team members timing different stations:
- V1 (Wed lunch): George timed arrivals, Ghida timed browse, Omar timed checkout
- V2 (Fri dinner): Omar timed arrivals, George timed browse, Ghida timed checkout  
- V3 (Sat lunch): Ghida timed arrivals, Omar timed browse, George timed checkout
**Instrument:** phone stopwatch, shared start time per visit, absolute clock times converted to seconds from visit start
**Permission:** obtained from the shift manager before the first visit (see `docs/02_permission_messages.md`)
**Data source:** `FIELD-OBSERVED` (as recorded in `visits.csv`)

## Process maps (manual, drawn by the team before AI)
**As-Is BPMN** (our team's As-Is map): Two swimlanes — Customer and Cashier. Customer: Enters market → Searches for item on shelf → [Item found? Yes → Picks item; No → Checks stock notebook] → Leaves market. Cashier: Writes items on paper → Calculates manually → Receives payment → Records transaction manually. Single cashier, manual paper-and-pen checkout. Queue forms at the cashier. Stock notebook checked for missing items.

**To-Be BPMN** (our team's To-Be map): Three swimlanes — Customer, Inventory assistant, Cashier; plus Central Database. Customer: Enters market → Searches for item on shelf → [Item found?] → Picks item → Leaves market. Inventory assistant: Receives request → [Available?] → Retrieves item. Cashier: Receives items → Scans/calculates using POS → Receives payment. POS replaces manual calculation; central database tracks stock.

## Visit record

| Visit | Date | Day | Period | Window (min) | Customers tracked | Balked | Cashiers | Notes |
|---|---|---|---|---|---|---|---|---|
| V1 | 2026-11-25 | Wed | Lunch | 75 | 27 | 1 | 1 | Weekday lunch during free hours between classes. Steady student traffic. Single cashier handling all checkout manually with paper and pen. |
| V2 | 2026-11-27 | Fri | Dinner | 80 | 21 | 0 | 1 | Friday dinner. Peak rush period. Queue reached 5-6 customers at the single cashier. Manual calculation slows service. |
| V3 | 2026-11-28 | Sat | Lunch | 85 | 35 | 7 | 1 | Saturday lunch from the dorms. Busy but manageable. Customers browse quickly but checkout line backs up. Stock notebook checked once for missing item. |

Total: **83 customer arrivals, 8 balked (reneged).**

## How each number was obtained
- **Arrival time:** the observer for that visit noted when each customer entered the store (and counted people who looked and left = `n_balked`).
- **Browse start/end:** the browse observer timed from entering to reaching the cashier.
- **Checkout start/end:** the checkout observer timed from starting service to handing over the receipt.
- **Balked:** the arrival observer counted people who looked at the checkout line and left without buying.
- **Cashier count:** noted at the start of each visit (always 1 cashier on duty).

## Known data pattern: perfect handover synchronization
The raw data shows two distinct patterns of 0.0 s gaps:
1. **Walk-up (browse_end = checkout_start):** 19 customers walked straight to a free cashier. When typing the CSV, we reconciled the browse and checkout sheets by setting `checkout_start = browse_end` whenever the two timestamps were within a few seconds of each other. This is a cleaning step; the original sheets are available in Appendix A.
2. **Back-to-back handovers (prev checkout_end = next checkout_start):** 56 cases where the previous customer's checkout_end exactly equals the next customer's checkout_start. The single checkout observer recorded one timestamp when the cashier became free, serving as both the previous customer's end and the next customer's start. No gap is visible.

Both patterns are artifacts of the recording/cleaning protocol. Real handover/walk-up time (1–3 s) is folded into the service time. The protocol was consistent across all three visits. This is stated in the limitations and assumptions log.

## Validation results (computed from the real field data)

| Visit | Throughput obs/sim | Sojourn obs/sim | Wait checkout obs/sim | Util checkout obs/sim | Bottleneck | In band |
|---|---|---|---|---|---|---|
| V1 (Wed lunch) | 20.8 / 19.0 | 494 / 482 | 76 / 105 | 0.63 / 0.61 | checkout | yes |
| V2 (Fri dinner) | 15.8 / 14.5 | 516 / 430 | 107 / 57 | 0.51 / 0.46 | checkout | yes |
| V3 (Sat lunch) | 19.8 / 22.0 | 739 / 543 | 398 / 163 | 0.66 / 0.70 | checkout | yes (mean 59% below observed, weak evidence) |

Service-time fits (new data):
- Browse: lognormal AIC=1026.5, KS p=0.84 (best), gamma=1029.3, exponential=1095.9
- Checkout: gamma AIC=804.3, KS p=0.96 (best), lognormal=805.8 (tie), exponential=863.7

## Questions to rehearse (answer in your own words)
**Q: Where did the data come from?**
A: Three observation sessions at Bliss Market - Wednesday lunch (75 min), Friday dinner (80 min), Saturday lunch (85 min). 83 customer arrivals total (27+21+35 per visit). Data recorded as `FIELD-OBSERVED` in visits.csv.

**Q: Did you get permission?**
A: Yes, we obtained permission from the shift manager before the first visit.

**Q: Who timed what?**
A: Each visit had team members timing different stations (see visits.csv notes): V1 - George arrivals, Ghida browse, Omar checkout; V2 - Omar arrivals, George browse, Ghida checkout; V3 - Ghida arrivals, Omar browse, George checkout. All used phone stopwatches synchronized to a shared start time.

**Q: What did the AI write and what did you verify?**
A: The AI helped build the simulator and tools. Every output was verified against closed-form queuing theory (M/M/1, M/M/2) and hand calculations in `docs/04_validation_record.md`.

**Q: The checkout timestamps are perfectly synchronized (browse_end = checkout_start and prev checkout_end = next checkout_start to the second). How was that recorded?**
A: Two different cleaning/recording artifacts:
1. **Walk-up (19 cases):** browse_end = checkout_start. We reconciled the browse and checkout sheets by setting `checkout_start = browse_end` when the two timestamps were within a few seconds. The original sheets are in Appendix A.
2. **Back-to-back (56 cases):** prev checkout_end = next checkout_start. The single checkout observer recorded one timestamp when the cashier became free, serving as both the previous customer's end and the next customer's start. Real handover time (1-3 s) is folded into service time.
Both patterns are consistent across all three visits. We document this in the limitations.

## Files to submit
| File | What it is |
|---|---|
| `data/field/visits.csv` | Real observation sessions (3 visits, FIELD-OBSERVED) |
| `data/field/customers.csv` | Per-customer timestamps (83 real arrivals) |
| `app_twin.py` | Phase 1 digital twin |
| `app_owner.py` | Phase 2 owner staffing tool |
| `tests/` | 17 automated checks against closed-form theory |
| `docs/01_observation_protocol.md` | How data was collected |
| `docs/05_assumptions_log.md` | Every modeling decision with alternatives |
| `docs/04_validation_record.md` | Hand calculation vs tool output |
| `docs/06_report_template.md` | Report structure |
