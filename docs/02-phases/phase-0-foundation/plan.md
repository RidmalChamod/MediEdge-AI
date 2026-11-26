# Phase 0 — Foundation: install tools and collect data: plan

| | |
|---|---|
| **Planned weeks** | ~1 week |
| **Start date** | 2026-11-25 |
| **Architecture version at start** | v3.1 |
| **Phase meeting notes** | _to add_ |

## Goal
Every tool installed and working on all members' machines, the raw data collected, and the repository
and documentation ready so the team can work together from Phase 1.

Work in parallel; nobody waits for anybody. Meet at the end of the week to verify everything is ready.

## Architecture review
Architecture recorded as v3 (original) and v3.1 (current working draft) → [decision 0002](../../decisions/0002-architecture-v3-1.md).
Open questions to discuss this phase: see [current.md](../../01-architecture/current.md#open-questions-for-this-version).

## Tasks

### Repository and documentation
| # | Task | Owner | Done when | Issue | Status |
|---|---|---|---|---|---|
| R1 | Repository structure and documentation system | `RidmalChamod` | Docs structure in place | | ✅ Done |
| R2 | Push to GitHub (private), add teammates, protect `main` | `RidmalChamod` | All members can clone and open a PR | | 🟡 Pushed, protected, teammates invited; waiting for teammates to clone |
| R3 | Put original PDFs in `docs/01-architecture/source/` | `RidmalChamod` | Both PDFs in the folder | PR #1 | ✅ Done |
| R4 | Fill in `docs/00-project/team.md` and README team section | All | Names, roles (when decided), supervisor | | ⏳ |
| R5 | GitHub labels, milestones (one per phase), project board | `RidmalChamod` | Board shows Phase 0 issues | | 🟡 Labels, milestones, board created; Phase 0 issues to add |
| R6 | All members: Python `.venv` + `scripts/check_env.py` | All | Output pasted in progress log | | ⏳ |

### Tools
| # | Task | Priority | Owner | Done when | Issue |
|---|---|---|---|---|---|
| T1 | Install OMNeT++ + Simu5G: download, build, run a basic test simulation | P2 | | A Simu5G example runs to the end; versions recorded in [setup guide](../../03-setup/02-omnetpp-simu5g.md) | |
| T2 | Install SUMO traffic simulator: verify it launches with a test road file | P2 | | `sumo-gui` runs a test network; version recorded in [setup guide](../../03-setup/03-sumo.md) | |

### Data
| # | Task | Priority | Owner | Done when | Issue |
|---|---|---|---|---|---|
| D1 | Download road map (OpenStreetMap `.osm`), used in SUMO and the HMM | P1 | | File saved; details in [data guide 01](../../04-data/01-osm-road-map.md) | |
| D2 | Collect OpenCelliD tower data: real tower positions + GPS coordinates | P1 | | Filtered CSV saved; details in [data guide 02](../../04-data/02-opencellid.md) | |
| D3 | Collect RSRP signal-strength data, used to calibrate the 5G model | P3 | | Data saved; details in [data guide 03](../../04-data/03-rsrp-signal-data.md) | |

The study area for D1–D3 must be decided first (the original plan mentions Kandy district).

### Decisions to discuss
| # | Question | Record |
|---|---|---|
| Q1 | Study area | _new record when decided_ |
| Q2 | How Python connects to SUMO + Simu5G | [0001](../../decisions/0001-simulation-toolchain.md) |
| Q3 | Roles of the three members | [team.md](../../00-project/team.md) |

## Depends on
Nothing. This is the first phase.

## Risks
| Risk | What we do if it happens |
|---|---|
| Simu5G build fails / version mismatch | Use the exact versions from the Simu5G compatibility table; write every error and fix in the setup guide |
| No raw RSRP data available for download | Consider a phone drive test or published values (see data guide 03) |
