# 0001 — How the Python system connects to the simulators

- **Status:** Open
- **Date:** 2026-11-25 (updated 2026-11-26)
- **Decided by:** _team_

## Context
Architecture v3.1 ([decision 0002](0002-architecture-v3-1.md)) uses SUMO + OMNeT++/Simu5G for the simulated world.
Our L4/L5 system is written in Python. How the two are connected is not decided yet.

## Options considered
1. **Full co-simulation:** SUMO + Simu5G run live, the Python decision engine is connected and acts every step.
   + Most realistic; decisions can change the network during a run.
   − Hardest to build; slower runs.
2. **Trace replay:** SUMO + Simu5G produce mobility and RSRP/handover traces for each trip;
   the Python engine replays those traces step by step.
   + Experiments are fast and repeatable; the two halves can be built in parallel.
   − Decisions cannot change the network during a run.
3. **Python-only network model** (as in v3), with SUMO for mobility only.
   + Simplest.
   − Does not use Simu5G.

## Decision
_To be decided by the team._

## Tool versions (fill in once installed)
| Tool | Version | Notes |
|---|---|---|
| OMNeT++ | | |
| INET | | |
| Simu5G | | |
| SUMO | | |
| Python | | |
