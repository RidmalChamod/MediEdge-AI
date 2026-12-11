# SparkX '26 Submission 2: UI and UX (MediEdge AI)

Team: S.A.R. Chamod, E.M.D.D.V. Chandrasiri, I.S.A. Perera (University of Peradeniya)
Deadline: Fri 11 Dec 2026, 23:59 (Sri Lanka time) · Reviewed version: tag **`submission-2`**

| Item | Link / file |
|---|---|
| Clickable prototype (main link) | https://claude.ai/artifact/T7VCr1JEyUMv4tMVevi8kC |
| Same prototype on GitHub Pages | https://ridmalchamod.github.io/MediEdge-AI/submission-2/frontend/ |
| Figma design (editable screens) | https://www.figma.com/design/HKUQMVAXq4XUXZg4Rejmwd/?node-id=25-2 (page "v2 – MediEdge AI app") |
| PDF (5 pages) | [`SparkX26_S2_TeamID.pdf`](SparkX26_S2_TeamID.pdf) |
| Backup walkthrough | [`walkthrough/`](walkthrough/): 97 s video + 25 annotated screenshots |
| Prototype export | [`prototype-export/`](prototype-export/): ordered screen images + user flow diagram |
| Prototype as HTML (source) | [`frontend/`](frontend/) |

## How to view (no sign-in needed)
1. Open the clickable prototype link.
2. Choose **I'm in the ambulance** and follow the buttons, or **I'm watching the network** and press **Play**.
3. Under the tablet: **Back**, **Restart**, trip speed, and **Jump to** any screen.
4. If the link does not open: download this folder and open `frontend/index.html` in Chrome, Edge or Firefox
   (works offline, no install), or see `prototype-export/` in order, or watch `walkthrough/`.

## What the prototype shows
- **Ambulance crew view** (tablet in the ambulance): start work → ready for a call → emergency call →
  check the patient → patient care (live readings, AI advice, route) → warning when oxygen drops →
  call a hospital / ask the AI helper / add a note → patient report (sensor data locked, notes only) → handed over.
- **Network view** (control room): replays one trip and shows the AI being made ready on the next edge server
  *before* each tower change, so the AI break is 0 s instead of 25–67 s.
- English, Sinhala and Tamil; Day (white, red, black) and Night (black, red) colours; large or extra-large text.

The user flow (start, decisions, error and alternative paths) is in `prototype-export/user-flow.png` and on page 3 of the PDF.

## Screen order (`prototype-export/`)
| File | Screen |
|---|---|
| 00 | Choose view (crew or network) |
| 01 | Start work: search name/ID and ambulance |
| 02 | Ready for a call |
| 03 | Emergency call: details, hospital choice, route |
| 04 / 04b | Check the patient / sensor help |
| 05 / 05b | Patient care / oxygen warning |
| 06 | Call a hospital |
| 07 | AI helper |
| 08 | Add a note |
| 09 | Patient report (sensor data can't be changed) |
| 10 | Patient handed over |
| N1–N3 | Network view: live trip, all trips, how it works |
| L1–L3 | Care screen in Sinhala, Tamil and Night colours |
| user-flow | Flow diagram (`.png`, `.svg`, Graphviz source `.dot`) |

## Honest limits
- All patients, people, phone numbers and trips are **sample data**; no real or personal data.
- The network view replays a prepared trip; the live link to our SUMO + Simu5G simulation is planned for Round 4.
- AI answers are fixed sample text, not a trained model.
- Real-user testing was not conducted for this round (see PDF section 9).

## Credits
- Fonts: Atkinson Hyperlegible (Braille Institute) and Noto Sans Sinhala / Noto Sans Tamil (Google),
  SIL Open Font License, loaded from Google Fonts.
- Flow diagram drawn with Graphviz. No UI kits or templates were used.

## AI-use disclosure
We used Claude (Anthropic) to help write the prototype code, draw the Figma screens and the flow diagram,
record the walkthrough, and draft wording for the PDF and this README. The team chose the users, flow and
design decisions, checked every screen, and can explain every part. Sinhala and Tamil text was
machine-drafted and needs review by native speakers.
