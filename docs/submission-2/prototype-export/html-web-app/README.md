# MediEdge AI: clickable prototype (SparkX '26 Submission 2)

Plain HTML, CSS and JavaScript. No build step and nothing to install.

## Open it
Double-click `index.html` (works offline; fonts fall back to system fonts), or use the published prototype link in `../README.md`.

## Two views
The first screen asks who is using the app:

| View | Who | What they see |
|---|---|---|
| **Ambulance** | Paramedic in the ambulance | Plain-language screens: start work, emergency call, check the patient, patient care with an AI helper, call a hospital, notes, patient report |
| **Network** | Network / control-room staff, and our research team | Replay of one trip on our real Colombo layout, showing every part of the Round 1 design (tabs below) |

## Screens (crew view)
| # | Screen | Main buttons |
|---|---|---|
| 01 | Start work | Type a name **or** staff ID and pick from the list; same for the ambulance |
| 02 | Ready for a call | New emergency call → **View call** |
| 03 | Emergency call | **Go to patient**, **Can't take this call** (pick a reason) |
| 04 | Check the patient | Choose how serious it is; **Start care**; **A sensor isn't working?** |
| 04b | Sensor help | **Try again**, **Continue without it** |
| 05 | Patient care | **Ask AI helper**, **Call hospital**, **Add a note**, **We've arrived**; warning pop-up with **I've seen this** |
| 06 | Call a hospital | Pick a hospital (sample numbers) → **End call** saves the call in the notes |
| 07 | AI helper | Ready-made questions or type your own (answers are canned for the prototype) |
| 08 | Add a note | Quick notes or your own words; saved with time and name |
| 09 | Patient report | Sensor data is locked; crew can only **add notes**; **Send to hospital**, **Save as PDF** |
| 10 | Patient handed over | Trip summary → **Ready for the next call** |
| — | Settings (gear) | Language, text size, Day/Night colours, warning sound, switch view, sign out |

## Screens (network view)
First choose the ambulance, start point and hospital, then press **Start monitoring trip** (one real test route for now; more in Round 4). Pause, speed (Slow / Normal / Fast), Stop and the trip-progress slider sit at the top.

| Tab | What it shows |
|---|---|
| Live trip | A **big map** (real tower sites, our SUMO test route) that shows the process: the tower in use, the next tower and how sure the guess is, the computer running the AI, and a moving blue arrow while the AI is copied to the next computer (with %). One sentence on the map says what is happening. Beside it, the **4 steps, one short line each, appearing one after another**, and a **timeline** of tower, AI computer and copying |
| Behind the scenes | The 6 parts of the system (green = OK, amber = busy), the ambulance-only network lane, the backup AI in the ambulance, and the computers working now |
| AI watchers | 3 watchers (patient, signal, computer) and the team leader, each with a speech bubble; below, one line per event: what was noticed ➜ what the leader decided ➜ done |
| AI downtime | The same trip handled 6 ways: a green bar with red gaps where the AI is down (**expected values**, not results) |
| All trips | Example results table |
| How it works | The idea in four plain steps |

## Files
| File | What to edit there |
|---|---|
| `index.html` | Page around the tablet |
| `css/styles.css` | Colours (light: white, black, red · dark: near-black, white, red), sizes, layout |
| `js/i18n.js` | **Every word** in English, Sinhala and Tamil (Sinhala/Tamil are drafts: please check) |
| `js/i18n-net.js`, `js/i18n-net2.js` | Extra words for the network view (3 languages; trip messages stay in English) |
| `js/data.js` | Sample staff, ambulances, hospitals, example trips table |
| `js/geo.js` | Real tower sites in the map area and the traced SUMO test route |
| `js/netdata.js` | The sample trip for the network view: tower changes, 4 decisions, agents, servers, baselines. **Edit or replace this file with simulation output** |
| `img/colombo-roads.png` | Road background traced from our SUMO network plot |
| `js/app.js` | Screens, buttons, live-looking readings, simulation replay |

## Honest limits
- All names, IDs, phone numbers and trip results are **sample data**.
- The network view **replays one sample trip**. Tower sites and the route come from our repo data; tower changes use a simple signal model; preparation times, scores, agent messages and the baseline comparison are **illustrative**, following the Round 1 design. The map and numbers will change as our simulation improves; a live link to SUMO + Simu5G is planned for Round 4.
- "Send to hospital" and "Save as PDF" show what would happen; nothing is sent or downloaded.

AI use: screens and code drafted with Claude (Anthropic); reviewed and changed by the team.
