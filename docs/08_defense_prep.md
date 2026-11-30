# 08 - Defense Prep (15-20 min, everyone gets questioned)

## Suggested flow (3 people, about 5-7 min each)
1. **Business and process** (George): what, why, visits, manual map redrawn live from memory.
2. **Data and distributions** (Omar): n, arrival rate, service-time means, CV, chosen distribution and alternatives.
3. **Digital twin** (Ghida): validation table, bottleneck proof, redesign comparison with CI.
4. **Phase 2** (George): why queuing, manual formulation, hand calculation vs tool, sensitivity.
5. **Recommendation and owner tool** (all): live demo of app_owner.py, owner guide, limitations, AI disclosure.

Everyone must be able to answer anything. Rotate: whoever did not build a part explains it in practice.

## Questions to rehearse (answer in your own words, never "the AI chose it")

### Business & Process
- **Q: What is the bounded process?** A: Customer enters Bliss Market -> browses shelf -> reaches cashier -> checkout -> leaves with receipt. Two stages: browse, checkout.
- **Q: Why this process?** A: Phase 1 showed customers accumulate at the cashier; the lever is staffing; arrivals are random; output is wait time.
- **Q: How many visits, how long, who timed what?** A: 3 visits (Wed lunch 75min, Fri dinner 80min, Sat lunch 85min). V1: George arrivals, Ghida browse, Omar checkout. V2: Omar arrivals, George browse, Ghida checkout. V3: Ghida arrivals, Omar browse, George checkout.
- **Q: Redraw the As-Is BPMN from memory.** (Practice drawing Customer and Cashier swimlanes with the gateway and manual checkout)

### Business & Process
- **Q: What is the bounded process?** A: Customer enters Bliss Market -> browses shelf -> reaches cashier -> checkout -> leaves with receipt. Two stages: browse, checkout.
- **Q: Why this process?** A: Phase 1 showed customers accumulate at the cashier; the lever is staffing; arrivals are random; output is wait time.
- **Q: How many visits, how long, who timed what?** A: 3 visits (Wed lunch 75min, Fri dinner 80min, Sat lunch 85min). V1: George arrivals, Ghida browse, Omar checkout. V2: Omar arrivals, George browse, Ghida checkout. V3: Ghida arrivals, Omar browse, George checkout.
- **Q: Redraw the As-Is BPMN from memory.** (Practice drawing Customer and Cashier swimlanes with the gateway and manual checkout)

### Data & Distributions
- **Q: How many customers, what are the arrival rates?** A: 83 total (27+21+35). V1=21.6/hr, V2=15.8/hr, V3=24.7/hr.
- **Q: What are the service times and CVs?** A: Browse mean 268s CV 0.49 (lognormal). Checkout mean 115s CV 0.49 (gamma best, lognormal tie).
- **Q: Why lognormal/gamma not exponential?** A: AIC: browse lognormal 1026.5 vs exp 1095.9; checkout gamma 804.3 vs lognormal 805.8 tie. Exponential rejected.
- **Q: What about V3 bursty arrivals?** A: Dispersion index 3.43, CV 1.51. Poisson assumption breaks down. Documented in assumptions log.
- **Q: The checkout timestamps have 0 s gaps. Why?** A: Two patterns: walk-up (19 cases) and back-to-back handovers (56 cases). Single checkout observer recorded one timestamp for both end/start. Handover time folded into service time. Protocol documented.

### Digital Twin
- **Q: Validation results?** A: V1/V2 all key metrics in 95% band. V3 throughput/util/bottleneck in band; wait in band but mean 59% below observed (sim 163s vs obs 398s) due to bursty arrivals (dispersion 3.43) and unmodeled reneging. Twin ignores reneging; baseline validation runs without balking. V3 simulated throughput 22.0/hr is ~11% above observed 19.8/hr (band 15.5-27.5), same reneging gap since twin completes more customers than the 28 observed.
- **Q: What is the bottleneck?** A: Checkout (utilization 0.51-0.66, capacity 31/hr vs browse ~134/hr).
- **Q: Redesign comparison?** A: Add 2nd cashier at Saturday lunch: twin wait 163s → 11.6s (CI -164 to -139). Formula: 265s → ~13s. POS 25% faster: wait ~63s but still needs 2 cashiers. Paired runs with CRN.
- **Q: What is common random numbers and why?** A: Same seed for baseline and redesign -> same arrivals and service draws -> paired comparison cancels shared noise.

### Phase 2 (Queuing Model)
- **Q: Why M/G/c with Allen-Cunneen?** A: Decision is staffing vs waiting. M/M/c is course model; Allen-Cunneen uses observed service variability (CV=0.49). Simulation kept as check.
- **Q: Walk through the hand calculation for c=1, c=2.** (Know Erlang-C, Allen-Cunneen factor, tail formula)
- **Q: What are the targets and why?** A: Avg wait <=60s, at most 10% over 180s. Owner guide lets owner set these.
- **Q: What happens if demand is +20%?** A: Sensitivity table shows 2 cashiers still needed for all periods at 60s target.

### Owner Tool & Recommendation
- **Q: Live demo of app_owner.py.** (Know how to run it, what the tabs show)
- **Q: What does the tool output for current demand?** A: With 60s avg wait + 10% over 180s tail → 2 cashiers for all three periods.
- **Q: What if owner relaxes tail constraint?** A: At 120s avg wait only: V2 needs 1 cashier, V1 still needs 2 (model wait 158s), V3 needs 2.
- **Q: How much does it cost?** A: ~$6–7 per period (one extra cashier × 75-85 min × $5/hr). Total ~$20/day for all three periods.
- **Q: What are the limitations?** A: Poisson assumption breaks for V3 (dispersion 3.43). Twin ignores reneging (7/35 left V3). Handover time folded into service time. Not a promise, an estimate.
- **Q: What did the AI write and what did you verify?** A: AI helped build simulator and tools. All outputs verified against closed-form queuing theory (M/M/1, M/M/2) and hand calculations in docs/04_validation_record.md. 17 automated tests pass.

### AI Disclosure
- **Q: What parts did AI write?** A: Simulator structure, Streamlit apps, some doc templates. We verified every output against closed-form theory and hand calculations. 17 tests pass. We own the results.

## Files to bring
- Laptop with project (run SETUP.bat then RUN_DIGITAL_TWIN.bat / RUN_STAFFING_HELPER.bat)
- Printed copies: docs/04_validation_record.md, docs/05_assumptions_log.md, docs/06_report_template.md, docs/07_owner_guide.md
- Scanned observation sheets (Appendix A)
- Process map photo (Appendix A)