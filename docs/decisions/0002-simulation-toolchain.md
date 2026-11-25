# 0002 — Simulation toolchain and versions

- **Status:** Open (decide by end of Phase 0)
- **Date:** 2026-11-25
- **Decided by:** _team_

## Context
Two designs exist:
- **Architecture v3:** Python simulation. Road graph from OSMnx, RSRP from a path-loss formula, A3 handover in Python, 1 s step.
- **Proposal presentation:** SUMO drives the ambulance, OMNeT++/Simu5G simulates 5G towers and handovers, connected by TraCI; our Python system makes the decisions.

## Options considered
1. **Full co-simulation** (SUMO + Simu5G via Veins, Python decision engine connected to it).
   + Most realistic 5G (real scheduler, real handover procedure); strong for a paper.
   − Hardest: three tools plus a Python ↔ OMNeT++ link; slow runs; steep learning curve for two people.
2. **Python-only** (as in v3).
   + Fast, simple, quick to run 50 trips × many scenarios × ablations.
   − Reviewers may call the 5G model too simple.
3. **Hybrid**: SUMO + Simu5G produce realistic mobility and RSRP/handover **traces** for each trip;
   the Python L4/L5 engine replays those traces step by step.
   + Realistic network numbers, but experiments stay fast and repeatable; the two halves can be built in parallel.
   − Decisions cannot change the network during a run (e.g. slice reservation must be modelled in Python).

## Decision
_To decide with the supervisor. Suggested: start with option 3, keep option 1 as an extension if time allows._

## Versions (fill in once installed)
| Tool | Version | Notes |
|---|---|---|
| OMNeT++ | | |
| INET | | |
| Simu5G | | |
| Veins (Phase 1) | | |
| SUMO | | |
| Python | | |
