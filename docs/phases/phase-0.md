# Phase 0 — Foundation: install tools and collect data

| | |
|---|---|
| **Planned weeks** | ~1 week |
| **Start date** | 2026-11-25 |
| **Architecture version at start** | v3.1 |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
Every tool installed and working on all members' machines, the raw data collected, and the repository
and documentation ready so the team can work together from Phase 1.

**Study area:** Colombo, around the National Hospital of Sri Lanka (chosen 2026-11-28 after a test run, see the Log).
Exact box (task B2): 4 × 4 km, N 6.9364, S 6.9002, E 79.8891, W 79.8529 → [decision 0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo).

### Architecture review
Architecture recorded as v3 (original) and v3.1 (current working draft) → [decision 0002](../decisions.md#0002--architecture-v31-as-the-working-draft).
Open questions to discuss this phase: see [architecture.md](../architecture/architecture.md#open-questions-for-this-version).

### How the work is split
Three members, **same amount of work each**. Every member:
1. does the **common tasks** (same for all, on their own laptop),
2. **leads one area**: does it first, writes the guide or record, and proposes the decision,
3. **reviews** another member's area by following their guide on their own laptop.

Names go in the table below at the start of the phase.

| Member | Area they lead | Reviews (and repeats) |
|---|---|---|
| **A** — | 5G simulator: Simu5G + how SUMO connects to it | B's work |
| **B** — | Roads and traffic: SUMO + Colombo road map + ambulance route | C's work |
| **C** — | Towers and signal: OpenCelliD + tower layout + RSRP model | A's work |

### Tasks

#### Done before the split
| # | Task | Owner | Status |
|---|---|---|---|
| R1 | Repository structure and documentation system | `RidmalChamod` | ✅ Done |
| R2 | Push to GitHub (private), add teammates, protect `main` | `RidmalChamod` | 🟡 Teammates invited; waiting for them to clone |
| R3 | Original PDFs in `docs/architecture/source/` | `RidmalChamod` | ✅ Done (PR #1) |
| R5 | GitHub labels, milestones (one per phase), project board | `RidmalChamod` | 🟡 Created; Phase 0 issues to add |

#### E — Every member, on their own laptop
| # | Task | Done when |
|---|---|---|
| E1 | Accept the GitHub invite, read root README, [docs/README.md](../README.md), [project.md](../project.md) and this file | Comment "read" on the E1 issue |
| E2 | Add yourself to the team table in [project.md](../project.md#team) through a PR (practice: branch → commit → PR → review → merge) | Your PR is merged |
| E3 | WSL2 Ubuntu + Python `.venv` + `python scripts/check_env.py` ([setup.md §1](../setup.md#1-development-environment)) | Output pasted on the E3 issue |
| E4 | Install SUMO using member B's guide ([setup.md §3](../setup.md#3-sumo)) | `sumo-gui` opens the Colombo network |
| E5 | Install OMNeT++ + INET + Simu5G using member A's guide ([setup.md §2](../setup.md#2-omnet--inet--simu5g)) | The NR example runs; your versions in [setup.md §4](../setup.md#4-record-what-you-installed) |
| E6 | Write any install problem and its fix in [setup.md §5](../setup.md#5-problems-and-fixes) | Done or "no problems" on the issue |

#### Member A — 5G simulator
| # | Task | Priority | Done when |
|---|---|---|---|
| A1 | Install OMNeT++ + INET + Simu5G **first**, with versions from the Simu5G release notes. Run the NR multi-cell handover example (`simulations/nr/standalone_multicell`, config `CBR-DL`) in Cmdenv and Qtenv | P1 | Example runs to the end; screenshot added |
| A2 | Update [setup.md §2](../setup.md#2-omnet--inet--simu5g) so the others can install by copy-paste: versions, exact commands, build time, errors and fixes | P1 | Member C installs from it without help (E5) |
| A3 | Read the example results: handovers, SINR, delay. Explain them to the team in 5 minutes at the review | P2 | Short entry in [experiments.md](../experiments.md) |
| A4 | Investigate how SUMO and Simu5G connect (look at Simu5G's `simulations/nr/cars` example and Veins). Write the options in [decision 0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators) | P2 | 0001 has the options, pros and cons, and a proposal; the team decides together |

#### Member B — Roads and traffic
| # | Task | Priority | Done when |
|---|---|---|---|
| B1 | Install SUMO **first** and update [setup.md §3](../setup.md#3-sumo) so the others can install by copy-paste | P1 | Member A installs from it without help (E4) |
| B2 | Draw 1–2 candidate bounding boxes around the National Hospital on openstreetmap.org (hospital in the middle, main approach roads inside). **Team agrees one** | P1 | Agreed box in [data.md §1 Study area](../data.md#study-area) + a decision record |
| B3 | Download the road map (`scripts/data/download_osm.py`) and build the SUMO network with `--lefthand` (`scripts/sumo/build_sumo_net.py`) | P1 | Download record and known issues filled in [data.md §1](../data.md#1-road-map-openstreetmap) |
| B4 | Find the hospital's **emergency entrance** on the map and make one test ambulance drive to it in SUMO | P2 | Entrance location recorded in data.md; screenshot of the route |

#### Member C — Towers and signal
| # | Task | Priority | Done when |
|---|---|---|---|
| C1 | Create an OpenCelliD account, download the Sri Lanka file (MCC 413) **once for the team**, and filter it to the agreed box (`scripts/data/filter_opencellid.py`) | P1 | Download record (rows, LTE/NR counts, operators) in [data.md §2](../data.md#2-tower-sites-opencellid) |
| C2 | Plot the cells on the road map and check coverage. (The test run found OpenCelliD sparse: no 5G cells, empty areas.) Propose how we build the **tower layout** (e.g. OpenCelliD + grid, or full grid) | P1 | Map image + options written; the team decides together → decision record |
| C3 | RSRP is **model-based** (no drive test). Find the 3GPP TR 38.901 scenario options and the list of radio parameters we must choose, each with a source | P2 | Parameter list with sources in [data.md §3](../data.md#3-signal-strength-rsrp-model-based); values decided by the team |

#### Decisions — made together by all three
| # | Question | Prepared by | Record |
|---|---|---|---|
| Q1 | Exact study-area box | B (B2) | new decision record |
| Q2 | How Python connects to SUMO + Simu5G | A (A4) | [0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators) |
| Q3 | Tower layout method | C (C2) | new decision record |
| Q4 | RSRP model and parameters | C (C3) | new decision record |
| Q5 | Roles for Phase 1 onwards | All | [project.md](../project.md#team) |

### How everyone learns all of Phase 0
- **Follow, don't watch:** every member installs both simulators from the leads' guides (E4, E5).
- **Review by repeating:** the reviewer of a PR runs the same steps on their own laptop before approving.
- **Decide together:** Q1–Q5 are decided by all three, after the lead explains the options.
- **End-of-phase demo:** each lead shows their area in 10 minutes, then **another member repeats one step live**.
- **Rotate in Phase 1:** each member leads a different area next phase.

### Suggested week
| Day | Everyone | A | B | C |
|---|---|---|---|---|
| 1 | E1, E2, E3 | | | |
| 2 | | A1 | B1, B2 | C1 (download) |
| 3 | **Agree Q1 (box)** | A1, A2 | B3 | C1 (filter), C2 |
| 4 | | A3, A4 | B4 | C2, C3 |
| 5 | E4, E5, E6 (follow the guides) | | | |
| 6 | **Decide Q2–Q4** together; finish docs | | | |
| 7 | **Demo + review** → plan Phase 1 | | | |

### Depends on
Nothing. This is the first phase.

### Risks
| Risk | What we do if it happens |
|---|---|
| Simu5G build fails / version mismatch | Use the exact versions in Simu5G's release notes; write every error and fix in setup.md |
| OpenCelliD too sparse for real tower positions | Model the tower layout (task C2) and state it as a limitation |
| A member is blocked | Say it on the issue the same day; the lead of that area helps first |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue.

### 2026-11-28 — Test run before the split (`RidmalChamod`)
A trial of the whole phase, outside the repo, to see if the plan works. Results:
- **Road map:** Colombo around the National Hospital (test box ~4 × 4 km): 3,399 junctions, 7,186 road segments, 516 km. `download_osm.py` worked.
- **SUMO:** network built with `--lefthand`; 100 random cars ran; 3 stuck and 5 unroutable trips (normal for raw OSM). `build_sumo_net.py` worked.
- **Ambulances (Phase 1 preview):** 3 ambulances driven to the hospital via TraCI; 1-second trace recorded. The hospital entrance must be defined (one ambulance looped on a one-way road).
- **OpenCelliD:** Sri Lanka file has 2,467 cells; 159 in the test box (157 LTE, 2 GSM, **0 NR**), the eastern half empty, median 5 samples per cell → too sparse to use alone.
- **Simu5G:** OMNeT++ 6.4.0 + INET 4.7.0 + Simu5G v1.8.1 built in WSL Ubuntu 24.04 in 22 min. NR 2-cell example: 4 handovers including one ping-pong (1→2→1 in 1 s). Default radio settings give unrealistic SINR (40–60 dB).
- **Install problems found:** `pkg-config` missing (fix: `sudo apt-get install -y pkg-config`); multi-line `apt-get` paste broke (use one line); OSG not needed (`WITH_OSG=no`); Notepad saved `.env` as `.env.txt`.
- **Decided after the test:** study area = Colombo around the National Hospital; RSRP = model-based (no drive test).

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
