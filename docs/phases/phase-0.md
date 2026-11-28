# Phase 0 — Foundation: install tools and collect data

| | |
|---|---|
| **Planned weeks** | ~1 week |
| **Start date** | 2026-11-25 |
| **Architecture version at start** | v3.1 |
| **Phase meeting notes** | _to add_ |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
Every tool installed and working on all members' machines, the raw data collected, and the repository
and documentation ready so the team can work together from Phase 1.

Work in parallel; nobody waits for anybody. Meet at the end of the week to verify everything is ready.

### Architecture review
Architecture recorded as v3 (original) and v3.1 (current working draft) → [decision 0002](../decisions.md#0002--architecture-v31-as-the-working-draft).
Open questions to discuss this phase: see [architecture.md](../architecture/architecture.md#open-questions-for-this-version).

### Tasks

#### Repository and documentation
| # | Task | Owner | Done when | Issue | Status |
|---|---|---|---|---|---|
| R1 | Repository structure and documentation system | `RidmalChamod` | Docs structure in place | | ✅ Done |
| R2 | Push to GitHub (private), add teammates, protect `main` | `RidmalChamod` | All members can clone and open a PR | | 🟡 Pushed, protected, teammates invited; waiting for teammates to clone |
| R3 | Put original PDFs in `docs/architecture/source/` | `RidmalChamod` | Both PDFs in the folder | PR #1 | ✅ Done |
| R4 | Fill in the team table in [project.md](../project.md#team) | All | Names, roles (when decided), supervisor | | ⏳ |
| R5 | GitHub labels, milestones (one per phase), project board | `RidmalChamod` | Board shows Phase 0 issues | | 🟡 Labels, milestones, board created; Phase 0 issues to add |
| R6 | All members: Python `.venv` + `scripts/check_env.py` | All | Output pasted in the log below | | ⏳ |

#### Tools
| # | Task | Priority | Owner | Done when | Issue |
|---|---|---|---|---|---|
| T1 | Install OMNeT++ + Simu5G: download, build, run a basic test simulation | P2 | | A Simu5G example runs to the end; versions recorded in [setup.md](../setup.md#2-omnet--inet--simu5g) | |
| T2 | Install SUMO traffic simulator: verify it launches with a test road file | P2 | | `sumo-gui` runs a test network; version recorded in [setup.md](../setup.md#3-sumo) | |

#### Data
| # | Task | Priority | Owner | Done when | Issue |
|---|---|---|---|---|---|
| D1 | Download road map (OpenStreetMap `.osm`), used in SUMO and the HMM | P1 | | File saved; details in [data.md §1](../data.md#1-road-map-openstreetmap) | |
| D2 | Collect OpenCelliD tower data: real tower positions + GPS coordinates | P1 | | Filtered CSV saved; details in [data.md §2](../data.md#2-tower-sites-opencellid) | |
| D3 | Collect RSRP signal-strength data, used to calibrate the 5G model | P3 | | Data saved; details in [data.md §3](../data.md#3-signal-strength-rsrp-data) | |

The study area for D1–D3 must be decided first (the original plan mentions Kandy district).

#### Decisions to discuss
| # | Question | Record |
|---|---|---|
| Q1 | Study area | _new record when decided_ |
| Q2 | How Python connects to SUMO + Simu5G | [0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators) |
| Q3 | Roles of the three members | [project.md](../project.md#team) |

### Depends on
Nothing. This is the first phase.

### Risks
| Risk | What we do if it happens |
|---|---|
| Simu5G build fails / version mismatch | Use the exact versions from the Simu5G compatibility table; write every error and fix in the setup guide |
| No raw RSRP data available for download | Consider a phone drive test or published values (see [data.md §3](../data.md#3-signal-strength-rsrp-data)) |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue.

### 2026-11-28 — Documentation simplified (`RidmalChamod`)
- Documentation reduced from 37 files to 13: one file per topic and one file per phase (plan + log + review).
- Task status lives on the GitHub project board; the docs keep decisions, setup, data and results.

### 2026-11-26 — GitHub setup (`RidmalChamod`)
- Repository pushed to GitHub (private): `RidmalChamod/MediEdge-AI`.
- `main` protected: pull request with 1 approval required.
- Teammates invited as collaborators.
- Original PDFs added to the architecture source folder; presentation renamed to `Proposal_Presentation_2026.pdf` (PR #1).
- GitHub labels, 10 milestones (Phase 0–9) and the "MediEdge AI" project board created.

### 2026-11-26 — Documentation
- Documentation system set up: project charter, team, glossary, architecture versions, phase plans, status page, experiment log.
- Architecture recorded as v3 (original) and v3.1 (working draft) → [decision 0002](../decisions.md#0002--architecture-v31-as-the-working-draft).
- Removed study area and parameter values that were not decided by the team.

### 2026-11-25
- Repository created (Git, local only). Folder structure, setup guides and data guides added.

---

## Review

_Fill in at the end-of-phase meeting._

| | |
|---|---|
| **End date** | |
| **Review meeting notes** | `docs/meetings/YYYY-MM-DD-...md` |
| **Architecture version at end** | |

### Done
| Task | Result / evidence (link) |
|---|---|
| | |

### Not done
| Task | Why | Moved to |
|---|---|---|
| | | |

### What we learned
- 

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| v3 → v3.1 recorded | [0002](../decisions.md#0002--architecture-v31-as-the-working-draft) | v3.1 |

### Input for the thesis
Results, figures or problems from this phase worth writing about.
