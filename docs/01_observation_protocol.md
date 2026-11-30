# 01 - Field Observation Protocol (do this BEFORE any AI use)

## Choose one tightly bounded process
Suggested: **checkout process at Bliss Market** — from "customer reaches the cashier" to "customer leaves with receipt."

Split into 2 observable stages:

| Stage code | What it is | Start the stopwatch when | Stop when |
|---|---|---|---|
| `browse` | Customer searches for item on shelf and picks it (or approaches cashier for stock inquiry) | Customer enters market / approaches shelf | Customer reaches cashier with item(s) |
| `checkout` | Cashier service: writes items on paper, calculates manually, receives payment, records transaction | Cashier starts dealing with the customer | Customer receives receipt and leaves |

If the real shop's flow differs (e.g. no separate handoff), keep the three columns but record the handoff as 0.1 s,
or adjust `STAGES` in `core/metrics.py`. Draw the **real** flow on paper first (see 02).

## Recording rule for handover timestamps (important for data interpretation)
In practice, the checkout observer records **one timestamp when the cashier becomes free** — this single timestamp serves as:
- The previous customer's `checkout_end`
- The next customer's `checkout_start` (if a customer is already waiting)

Similarly, when a customer walks straight to a free cashier, the `browse_end` (recorded by the browse observer) and `checkout_start` (recorded by the checkout observer) are usually within a few seconds of each other. **When typing the CSV, we reconciled the two sheets by setting `checkout_start = browse_end` whenever the two timestamps were within 2 seconds of each other.** This is a cleaning step; the original sheets are available in Appendix A. In both cases, the real handover/walk-up time (1–3 s) is **folded into the service time**. The CSV will show 0.0 s gaps for these cases. This is expected and correct for our model; the `wait = checkout_start - browse_end` formula correctly shows 0 s for customers who walked straight to a free cashier, but the real wait may have been 1–3 s. Document this in the report limitations.

## Team roles (3 people, same time, same visit)
| Person | Records |
|---|---|
| Door | Arrival time of each customer who enters the store (and counts people who look and leave = `n_balked`) |
| Shelf / Browse | `browse_start`, `browse_end` for each customer ID (time from entering to reaching cashier) |
| Cashier | `checkout_start`, `checkout_end` for each customer ID |

Use **one phone clock** (or a shared timer app). Everyone writes absolute clock times `hh:mm:ss`; convert to seconds from
the visit start afterwards (the sheet below does it).

## Visits
- Minimum **3 visits**, different periods (e.g. weekday lunch, weekday evening, weekend). 60-90 minutes each.
- Aim for **>= 40 customers per stage per visit group, >= 30 per stage overall** (the app warns below 30).
- Do not stop the clock for odd cases; mark them in `notes` (cancelled order, complaint, group order).
- Ask permission for timing/recording first (script in 03). Do not record faces or take staff-identifying data.

## Observation sheet (print this)
| Cust ID | Arrival hh:mm:ss | Browse start | Browse end | Checkout start | Checkout end | Notes |
|---|---|---|---|---|---|---|
| 1 | | | | | | |

Header block per visit: date, day, period, start time, end time, cashiers on duty, balked count.

## Converting to the CSV files the tools read
Put them in `d:\DCSN200_Project\data\field\` as `visits.csv` and `customers.csv` (templates in `data\templates\`).
All times in `customers.csv` are **seconds since the visit start** (visit start = 0).
If a customer is still in the system when the visit ends, leave the unknown cells **blank** (do not guess).
Set `data_source` to `FIELD-OBSERVED` in `visits.csv`. The tools switch automatically from synthetic to field data when
`data/field/` has files, and the red SYNTHETIC banner disappears.

## What you must be able to say at the defense
- Exactly when each stopwatch started and stopped, and who did it.
- How many customers, how many visits, what periods.
- Why some customers were excluded (if any).
- What you could **not** observe (e.g. ingredient prep before opening).

## Manual process map (mandatory, before AI)
Draw on paper or use the BPMN from your slides: flowchart with Customer and Cashier swimlanes, the gateway (item found?), manual paper-based checkout, and where customers accumulate (checkout line). Photograph it; it goes in the report appendix.
You must be able to redraw it from memory at the defense.

## The BPMN from your slides (As-Is)
- **Customer lane:** Enters market → Searches for item → [Item found?] → Picks item → Cashier → Leaves market
- **Cashier lane:** Writes items on paper → Calculates manually → Receives payment → Records transaction manually
- **Stock path:** Checks stock notebook → [In stock?] → back to customer or writes missing item

## The To-Be BPMN (redesign target)
- **Customer lane:** Enters market → Searches → [Item found?] → Picks item → Cashier (POS) → Leaves market
- **Inventory assistant (new):** Receives request → [Available?] → Retrieves item / marks unavailable
- **Cashier lane:** Receives items → Scans/calculates using POS → Receives payment → System updates stock automatically
- **Central Database:** Real-time stock tracking, low-stock alerts
