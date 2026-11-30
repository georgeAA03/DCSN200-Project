# Staffing Helper - Guide for Bliss Market Owner

*(Plain-language guide. No operations knowledge needed.)*

## What this tool does
It answers one question: **"How many people should I have on the cashier right now, so customers do not wait too long?"**
You type how busy you expect to be and how long a wait you think is fine. It tells you the smallest number of staff
that meets your goal, what the average wait will be, and what happens if you have one person fewer.

## How to open it
1. Double-click `RUN_STAFFING_HELPER.bat` in the project folder (needs Python installed once).
2. Your web browser opens the tool. Nothing is sent over the internet.

## Step by step
1. **Left panel - About your station.** The average serving time and "how uneven" are filled in from what we timed.
   Change them if your team has become faster or slower.
   - Average time to serve one customer: **115 seconds** (from stopwatch)
   - How uneven: **0.49** (moderate variation)

2. **Left panel - Your goals.** Decide the average wait you accept (for example 60 seconds), what you call a "long wait"
   (for example 3 minutes) and what share of customers may have a long wait (for example 1 in 10).
   - Average wait you accept: 60 seconds
   - A "long wait" means more than: 180 seconds (3 minutes)
   - Share allowed to wait longer: 0.10 (1 in 10)

3. **Tab "How many staff right now?"** Type how many customers come per hour. The green box shows the recommendation.
   - Weekday Lunch (Mon-Thu): **~22 customers/hr → 2 cashiers**
   - Friday Dinner: **~16 customers/hr → 2 cashiers**
   - Saturday Lunch: **~25 customers/hr → 2 cashiers**

4. **Tab "Plan the day".** Fill in a table of customers per hour for each part of the day. You get staff per period and a daily cost.
   - Default wage: $5.00/hr per cashier
   - Cost of waiting: $20.00/customer-hr

5. **Tab "How sure are we?"** Shows how the answer changes if you get 20% more or fewer customers than expected, or if
   service is slower or faster. If the number of staff jumps, plan a safety margin for that period.
   - Sensitivity: 20% more demand → still 2 cashiers for all periods

## Words used
- **Staff busy (utilization):** the share of time a worker is working. Above about 85% the line grows quickly.
- **Customers who wait at all:** the share who find everyone busy when they arrive.
- **Average wait:** time standing in line before service starts (not the time being served).

## What the tool cannot do
- It does not know about special events, holidays or bad weather - change the customers-per-hour number yourself.
- Numbers are good estimates, not promises. We tested it against what we saw in **4 hours of observation**.
- It looks at one station at a time (the busiest one).

## Who built it
Built by George Abou Assaleh, Ghida Hassanieh, Omar Al Katerji, AUB students, for the course DCSN 200. **The tool was built with the help of AI software.**
The students are responsible for checking it is correct and they did this by comparing it with hand calculations and with
what they measured in your business. Your numbers are only used for this project and are anonymized in the report unless you agreed otherwise.

## Questions
Contact: gja07@mail.aub.edu / gne06@mail.aub.edu / ome35@mail.aub.edu