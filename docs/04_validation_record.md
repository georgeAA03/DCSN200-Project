# 04 - Validation Record

## A. Phase 2 tool vs manual calculation (reproducible; automated in `tests/test_phase2_manual.py`)
Scenario: lambda = 30/hr, mean service = 90 s -> mu = 40/hr, CV_s = 0.5, target avg wait 60 s.

| Quantity | Hand calculation | Tool output | Match |
|---|---|---|---|
| c = 1: rho | 30/40 = 0.75 | 0.75 | yes |
| c = 1: Lq (M/M/1) | rho^2/(1-rho) = 2.25 | 2.25 | yes |
| c = 1: Wq (M/M/1) | 2.25/30 h = 270 s | 270 s | yes |
| c = 1: Wq with variability | 270 x (1+0.25)/2 = 168.75 s | 168.75 s | yes |
| c = 2: B1 = .75/1.75 | 0.428571 | | |
| c = 2: B2 = .75 B1 / (2 + .75 B1) | 0.138462 | | |
| c = 2: C(2, .75) = B2 / (1 - .375 (1 - B2)) | 0.204545 | 0.204545 | yes |
| c = 2: Wq M/M/2 | 0.204545 x .375/.625 = 0.122727 -> /30 h = 14.73 s | 14.73 s | yes |
| c = 2: Wq with variability | 14.727 x 0.625 = 9.205 s | 9.205 s | yes |
| P(Wq > 60 s), c = 2 | 0.204545 exp(-(80-30)/60) = 0.0889 | 0.0889 | yes |
| Recommendation | c = 1 fails 60 s, c = 2 passes -> **2** | 2 | yes |

### A2. Hand calculation with actual field parameters (Saturday lunch V3)
Scenario: lambda = 24.7/hr, mean service = 114.95 s -> mu = 3600/114.95 = 31.32/hr, CV_s = 0.487, target avg wait 60 s.

| Quantity | Hand calculation | Tool output | Match |
|---|---|---|---|
| mu (per hr) | 3600/114.95 = 31.32 | 31.32 | yes |
| a = lambda/mu | 24.7/31.32 = 0.789 | 0.789 | yes |
| c = 1: rho = a/c | 0.789 | 0.789 | yes |
| c = 1: Lq (M/M/1) = rho^2/(1-rho) | 0.789^2/0.211 = 2.94 | 2.94 | yes |
| c = 1: Wq (M/M/1) | 2.94/24.7 h = 429 s | 429 s | yes |
| c = 1: Wq with variability (Allen-Cunneen) | 429 x (1+0.487^2)/2 = 429 x 0.619 = 265 s | 265 s | yes |
| c = 2: rho = a/c | 0.395 | 0.395 | yes |
| c = 2: B1 = a/(1+a) | 0.441 | | |
| c = 2: B2 = a·B1 / (2 + a·B1) | 0.148 | | |
| c = 2: C(2,a) = B2 / (1 - rho(1-B2)) | 0.223 | 0.223 | yes |
| c = 2: Wq M/M/2 | 0.223 x 0.395/0.605 = 0.146 -> /24.7 h = 21.2 s | 21.2 s | yes |
| c = 2: Wq with variability (Allen-Cunneen) | 21.2 x 0.619 = 13.1 s | 13.1 s | yes |
| P(Wq > 180 s), c = 1 | C x exp(-(mu - lambda)*t) = 0.789 x exp(-(31.32-24.7)*180/3600) = 0.789 x exp(-0.331) = 0.789 x 0.718 = 0.57 | 0.57 | yes |
| P(Wq > 180 s), c = 2 | 0.223 x exp(-(62.64-24.7)*180/3600) = 0.223 x 0.150 = 0.033 | 0.033 | yes |
| Recommendation (target 60s, 10% over 180s) | c = 1 fails (265s > 60s, 57% > 10%), c = 2 passes (13.1s < 60s, 3.3% < 10%) -> **2** | 2 | yes |

Discrepancies found: **none in the formulas.** (Record anything the team finds later, e.g. rounding or unit bugs, with the fix, date and who found it. Example worth testing: seconds vs hours - the tool converts mean service time to per-hour rates.)
- M/M/1 (lambda 30/hr, mean 90 s): theory Wq = 270 s, rho .75; simulator over 40 replications of 40 hours agrees within 8% / 3%.
- M/M/2 (lambda 50/hr, mean 120 s): simulator agrees with Erlang-C Wq within 8%.
- Adding a server at the bottleneck never worsens the waiting at that stage on paired runs.
- Balking produces fewer admitted customers.

## C. Digital twin vs field data (Tab 4 of `app_twin.py`)

| Visit | Throughput obs/sim | Sojourn obs/sim | Wait checkout obs/sim | Util checkout obs/sim | Bottleneck | In band |
|---|---|---|---|---|---|---|
| V1 (Wed lunch) | 20.8 / 19.0 | 494 / 482 | 76 / 105 | 0.63 / 0.61 | checkout | yes |
| V2 (Fri dinner) | 15.8 / 14.5 | 516 / 430 | 107 / 57 | 0.51 / 0.46 | checkout | yes |
| V3 (Sat lunch) | 19.8 / 22.0 | 739 / 543 | 398 / 163 | 0.66 / 0.70 | checkout | yes (mean 59% below observed, weak evidence) |

Service-time fits (new data):
- Browse: lognormal AIC=1026.5, KS p=0.84 (best), gamma=1029.3, exponential=1095.9
- Checkout: gamma AIC=804.3, KS p=0.96 (best), lognormal=805.8 (tie), exponential=863.7

If a metric fails: write what you suspect (arrival burstiness, separate queues, blocking, special orders), what you
changed, and the result. A documented investigation earns more than a lucky pass.

## D. Check of the tail approximation (do this once with real inputs)
At the recommended staffing, simulate the bottleneck stage (set the other stages very fast) and compare the share of
customers waiting more than t seconds with `P(Wq > t)` from the tool. If the gap is large, state it in the owner guide.

**Note:** V3 wait is in band but mean is 59% below observed (sim 163s vs obs 398s) due to bursty arrivals (dispersion index 3.43) that the Poisson-arrival sim doesn't capture. The exponential tail also **overestimates** long waits (observed CV=0.49 gives a lighter tail than exponential CV=1.0; formula P(wait>180) 42% vs sim 33% for V1, 23% vs 14% for V2, 57% vs 47% for V3).

## E. Balking/reneging handling in validation
The baseline validation runs **without balking** (`balk_queue=None`). Real data shows 8 reneged customers (1 V1, 7 V3) who left after waiting 221-576 s (patience-time reneging). Our sim only supports queue-threshold balking (leave if queue ≥ threshold), which is a different mechanism. We do NOT map n_balked to a threshold because:
- Patience-time reneging ≠ queue-threshold balking
- The threshold would be a free parameter chosen to fit the data
- This would hide the model's inability to capture real reneging

If you test with a threshold (e.g., `balk_queue=6`), V3 throughput rises and wait drops, but this is curve-fitting, not validation. Documented in `docs/05_assumptions_log.md` row 6.
