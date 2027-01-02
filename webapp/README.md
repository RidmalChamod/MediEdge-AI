# MediEdge AI web app (SparkX Submission 4)

The frontend of Submission 2, connected to a real backend and database. Three people can use it at the same time, each in their own browser tab or computer:

| View | What it does |
|---|---|
| **Ambulance** | Start work, take a call, patient care with live readings and warnings, AI helper, notes, report to the hospital |
| **Network** | Follow an ambulance that is driving now, or play a recorded simulation trip; results of all 180 trips; one trip with and without the first AI agent |
| **Hospital** | See patients on the way and their warnings, read and confirm the report |

## Start it
See [Run the prototype](../README.md#-run-the-prototype-sparkx-26-submission-4): `docker compose up --build`, or Python 3.12. The API with a try-out button: http://localhost:8000/docs.

No account, API key or database program is needed: the database is one file. The hosted app runs on Vercel and sets `DATABASE_URL` to use Postgres (Neon), because Vercel keeps no files. Start fresh: `docker compose down -v`, or stop the app and delete `webapp/backend/var/` (not in git).

| Setting (environment variable) | Meaning | Default |
|---|---|---|
| `MEDIEDGE_SPEED` | simulated seconds per real second | 2.5 |
| `MEDIEDGE_DB` | database file | see above |

## Demo in 3 minutes
1. Open three tabs: ambulance, network and hospital.
2. Ambulance: choose a name and an ambulance, take the call, **Start care**.
3. Network: under **Driving now**, click **Watch**. Hospital: the patient is in the list.
4. After about 30 seconds the oxygen falls. The warning shows in the ambulance and at the hospital.
5. Ambulance: **I've seen this**, add a note, **We've arrived**, **Send to hospital**. Hospital: **Confirm report**.
6. Network: open **AI downtime** for the results.

## Parts
| File | Job |
|---|---|
| [backend/app.py](backend/app.py) | REST API (FastAPI); also serves the frontend |
| [backend/db.py](backend/db.py), [seed.json](backend/seed.json) | Tables (SQLite or Postgres) and sample people |
| [backend/patient.py](backend/patient.py) | Sample readings, warning limits, AI helper answers |
| [backend/replay.py](backend/replay.py), [data/](backend/data) | Recorded trips, map and results |
| [frontend/js/](frontend/js) | `app.js` crew and hospital, `net.js` network, `map.js` map, `api.js` calls to the backend, `i18n*.js` all words |
| [scripts/sim/export_webapp_data.py](../scripts/sim/export_webapp_data.py) | Makes `backend/data/` from our simulation (about 1 minute) |
| [tests/test_webapp.py](../tests/test_webapp.py) | Tests: install `webapp/requirements-test.txt`, then `python -m unittest tests.test_webapp` |

The submitted prototype in [docs/submission-2/](../docs/submission-2) is not changed.

## What is real and what is a sample
- **From our simulation:** routes, towers, server areas, predictions, every decision of the Phase 5 engine, the results.
- **Test values:** server loads, 30 s to get the AI ready, 1 s to switch.
- **Samples:** people, patient, readings, phone calls (nobody is called), AI helper answers (fixed texts). No AI model runs live in this app; the **AI agent** tab shows a recorded answer.
- The network view plays recorded trips. SUMO and Simu5G do not run while the app is open.
- The "watchers" are fixed rules. The LLM agents are Phase 6; the **AI agent** tab shows the first one on one recorded trip.

Results (180 trips × 5 server loads; the AI stops while the new server is not ready):

| Method | AI stopped per trip | Trips with no stop | At most the 1 s switches |
|---|---|---|---|
| Today: prepare after the move | 75.0 s | 0.6 % | 0.6 % |
| Always move early | 26.2 s | 0.6 % | 41.7 % |
| MediEdge AI (B6 with the response time) | 3.8 s | 32.7 % | 84.9 % |

The goal of 0 s in 95 % of trips is not reached in this strict case. The backup AI in the ambulance has to cover the rest.

## Before any real use
There is no password: choosing a name signs you in, and the network and hospital views are open. Everybody who opens the hosted demo sees the same trips and notes. Never enter real patient data. Sinhala and Tamil texts are drafts.

AI use: written with Claude (Anthropic), reviewed by the team.
