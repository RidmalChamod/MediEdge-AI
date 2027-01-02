# Known limitations and sample data

The app has a label **Demo · sample patient** on every screen.

## Sample or simulated parts
| Part | What it really is |
|---|---|
| People, ambulances, phone numbers | Made up ([seed.json](../../webapp/backend/seed.json)) |
| Patient and readings | One sample patient. Simple rules make the readings; the ECG is a fixed drawing. No sensors are connected. |
| Warnings | Two fixed limits: oxygen under 90 %, heartbeat 130 or more. Not medically tested. |
| AI helper | Fixed sample answers, chosen by key words. **No AI model runs in this app.** |
| Calling a hospital | Simulated. Nobody is called; only a note is saved. |
| Hospital | Our own hospital view. No link to a real hospital system. |
| Ambulance movement, 5G towers, server areas | Recorded trips of our SUMO + Simu5G simulation on real Colombo roads, played again. The simulation does not run live. |
| Choice of the AI's computer | Recorded decisions of our real decision engine on these trips |
| Server loads, 30 s to get the AI ready, 1 s to switch | Test values, not measured on real edge servers |
| Backup AI in the ambulance | Part of our design. The app shows when it is needed; no model runs. |

## What our results do not show yet
Average of 180 simulated trips with 5 server loads each, when the AI stops until the new server is ready:

| | Today's method | MediEdge AI |
|---|---|---|
| AI stopped per trip | 75.0 s | 3.8 s |
| Trips with no stop at all | 0.6 % | 32.7 % |
| Trips with at most the 1 s switches | 0.6 % | 84.9 % |

- **Our target of no stop in 95 % of trips is not reached.** The crew trip in the app is not one of the best ones: the AI stops for 22 s there, and for 90 s with today's method.
- These are simulation results, not a test in a real ambulance.

## Limits of the app
- No passwords: choosing a name signs you in, and the network and hospital views are open. Everybody on the hosted app sees the same trips and notes. Do not enter real patient data.
- The crew always gets the same sample call. Only the National Hospital has simulated routes.
- The hosted app uses a free plan. The first page can take about a minute after a quiet time, and a restart clears the saved trips. The app then asks the crew to start work again. A local run keeps its data.
- The trip stands still while a warning is open, and runs 2.5 times faster than real time.
- Designed for a tablet or computer; on a phone it is small.
- Sinhala and Tamil are drafts. Messages of the simulation are in English.
- "Save as PDF" opens the print window of the browser.

## Changes from the Submission 2 design
- New hospital view: the report that the crew sends can now be read and confirmed.
- The network view shows real simulation trips instead of sample numbers. Parts without real data (model sizes, emergency lane, AI agents) were removed.
- "0 s break" was replaced by the real simulation results.
