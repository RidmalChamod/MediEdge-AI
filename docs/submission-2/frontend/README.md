# MediEdge AI: clickable prototype (SparkX '26 Submission 2)

Plain HTML, CSS and JavaScript. No build step and nothing to install.

## Open it
Double-click `index.html` (works offline; fonts fall back to system fonts), or use the published prototype link in `../README.md`.

## Two views
The first screen asks who is using the app:

| View | Who | What they see |
|---|---|---|
| **Ambulance** | Paramedic in the ambulance | Plain-language screens: start work, emergency call, check the patient, patient care with an AI helper, call a hospital, notes, patient report |
| **Network** | Network / control-room staff, and our research team | Replay of a simulated trip: mobile towers, AI servers, the AI being made ready before each tower change, 0 s break vs 25–67 s today, signal strength, event log, results across trips |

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

## Files
| File | What to edit there |
|---|---|
| `index.html` | Page around the tablet |
| `css/styles.css` | Colours (light: white, black, red · dark: near-black, white, red), sizes, layout |
| `js/i18n.js` | **Every word** in English, Sinhala and Tamil (Sinhala/Tamil are drafts: please check) |
| `js/data.js` | Sample staff, ambulances, hospitals and the simulated trip used by the network view |
| `js/app.js` | Screens, buttons, live-looking readings, simulation replay |

## Honest limits
- All names, IDs, phone numbers and trip results are **sample data**.
- The network view **replays a sample simulated trip**. Connecting it live to SUMO + Simu5G (through TraCI and a small server) is planned for Round 4.
- "Send to hospital" and "Save as PDF" show what would happen; nothing is sent or downloaded.

AI use: screens and code drafted with Claude (Anthropic); reviewed and changed by the team.
