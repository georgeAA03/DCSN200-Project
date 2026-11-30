# 03 - Phase 2 Manual Formulation (write this by hand BEFORE using the tool)

Fill in your numbers by hand. The tool implements exactly this.

## Decision
How many cashiers (c) should be on checkout duty in each period of the day so that customers do not wait too long,
at the lowest staffing cost?

*(If your diagnosis finds a different bottleneck, change the station name - the math is identical. If your problem is
really about stocking instead of waiting, the model must follow the diagnosis.)*

## Why queuing (not EOQ / LP / PERT)
Phase 1 shows customers accumulate in front of the cashier; the lever is staffing; arrivals are random; the output is
wait time. That is a staffing/wait-time problem -> queuing model (brief, Phase 2).

## Decision variable
c = integer number of cashiers working checkout in the period, c in {1, 2, ..., 12}.

## Parameters (from observation)
| Symbol | Meaning | How measured |
|---|---|---|
| lambda | arrivals per hour in the period | count at the door / window length |
| 1/mu | mean checkout service time per customer (s) | stopwatch mean at the cashier |
| mu | service rate per cashier = 3600 / mean (per hr) | derived |
| CV_s | std. dev. / mean of checkout service time | from the same sample |
| W* | target average wait (s) | agreed with owner |
| t, p | long-wait limit and allowed share | agreed with owner |
| w | cashier wage per hour | owner |
| h | cost of one customer-hour of waiting | owner (optional) |

## Constraints
1. Stability: rho = lambda / (c mu) < 1
2. Average wait: Wq(c) <= W*
3. Tail service level: P(Wq > t) <= p
4. c integer, 1 <= c <= 12

## Objective
Minimise c (staff) subject to 1-4 -> choose the smallest feasible c.
Cost view (optional): minimise Z(c) = w * c + h * lambda * Wq(c) (staff cost + waiting cost per hour).

## Formulas used (hand-calculable)
- a = lambda / mu, rho = a / c
- Erlang-B recursion: B_0 = 1, B_k = a B_{k-1} / (k + a B_{k-1})
- Erlang-C: C(c,a) = B_c / (1 - rho (1 - B_c))   (probability a customer must wait)
- M/M/c: Lq = C * rho / (1 - rho),  Wq = Lq / lambda
- General service times (Allen-Cunneen): Wq ~ Wq(M/M/c) * (1 + CV_s^2) / 2
- Tail: P(Wq > t) = C(c,a) * exp(-(c mu - lambda) t)   (exponential-service approximation)
- Walk-aways (optional): M/M/c/K blocking probability P_K

## Beyond the course (say this at defense)
The twin (Phase 1) is a **discrete-event simulation** (not covered in class). Phase 2 stays a queuing model (course
material) and the twin is used to check the formula's assumptions. Be ready to explain: what an event list/heap of
server-free times is, why common random numbers give a paired comparison, and why we also kept the closed-form model
(it is transparent for the owner and instant to recompute).
