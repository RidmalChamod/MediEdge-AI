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
| R2 | Push to GitHub (private), add teammates, protect `main` | `RidmalChamod` | 🟡 Teammates invited; waiting for them to join |
| R3 | Original PDFs in `docs/architecture/source/` | `RidmalChamod` | ✅ Done (PR #1) |
| R5 | GitHub labels, milestones (one per phase), project board | `RidmalChamod` | ✅ Done; 15 Phase 0 issues (#5–#19) on the board |

> **Update 2026-11-29:** the teammates had not joined yet, so `RidmalChamod` did **all A, B and C tasks** (A1–A4, B1–B4, C1–C3)
> step by step, each in its own PR (#20–#30). The teammates catch up with **E1–E6 and Q5**, and each reviews some of the
> PRs by repeating the steps (see "How everyone learns all of Phase 0"). Roles A/B/C apply from Phase 1.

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

### 2026-12-08 — Roles agreed, member 3 joined (`RidmalChamod`)
- Q5 roles agreed for Phase 1 (see [phase-1.md](phase-1.md#log)).
- Member 3, Samadhini Perera (`samadhiniperera`), joined and starts E1–E6.

### 2026-12-08 — Catch-up E1–E6 done (`Dilumi26`)
- **E1** (#5): read the README, docs/README.md, project.md and this file.
- **E2** (#5 → PR #33): added to the team table in project.md.
- **E3** (#6): Windows `.venv` (Python 3.14.0), `check_env.py` all packages OK; OMNeT++ is in WSL (E5).
- **E4** (#7 → PR #36): SUMO 1.28.0 (Windows pip + WSL PPA); `sumo-gui` opens the Colombo network.
- **E5** (#7 → PR #35): OMNeT++ 6.4.0 + INET 4.7.0 + Simu5G v1.8.1 in WSL; `nr/standalone_multicell` CBR-DL runs in Cmdenv and Qtenv.
- **E6** (#7 → PR #35): low-RAM build tip in setup.md §5.
- Extra: Veins 5.4 + the #316 patch installed (WSL, 4.8 GB RAM, built with `-j2`); `nr/cars` VoIP-DL runs (8 cars, 0 % VoIP loss, ~4.6 ms).

### 2026-11-29 — All Phase 0 PRs merged
- PRs #20–#31 reviewed by a teammate and merged into `main` in order; issues #8–#18 closed automatically.
- Simu5G #316 fix shared upstream as a comment on [the issue](https://github.com/Unipisa/Simu5G/issues/316) (`RidmalChamod`).
- Visual check: Simu5G `nr/cars` watched live in Qtenv (cars driving past the two gNBs), plus an animation coloured by serving cell.

### 2026-11-29 — Towers, radio model, Simu5G results, SUMO ↔ Simu5G (`RidmalChamod`)
- **C1 OpenCelliD** (#16 → PR #26): 121 cells in the box (119 LTE, 2 GSM, 0 NR); filtered CSV committed.
- **C2 Tower layout** (#17 → PR #27): OpenCelliD positions follow measurement trails, so not usable as positions →
  [decision 0004](../decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population): HetNet grid, small cells where WorldPop population is high.
- **C3 Radio model** (#18 → PR #28): [decision 0005](../decisions.md#0005--radio-model-and-parameters): 3GPP TR 38.901 UMa + UMi, Dialog 3.45 GHz, 20 MHz; every value with a source.
- **A3 Simu5G results** (#10 → PR #29): [EXP-001](../experiments.md#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay): each handover pauses data ~80 ms; SINR depends on load; overload → seconds of delay.
- **A4 SUMO ↔ Simu5G** (#11 → PR #30): Veins 5.4 built; Simu5G v1.8.1 bug [#316](https://github.com/Unipisa/Simu5G/issues/316) fixed with our patch;
  `nr/cars` runs with 8 cars → [decision 0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators): hybrid (traces first, live loop later).

### 2026-11-28 — Environment, simulators, study area, road network, entrance (`RidmalChamod`)
- **E3 Dev environment** (#6 → PR #20): Windows `.venv` (Python 3.13.7), `check_env.py`.
- **B1 SUMO** (#12 → PR #21): SUMO 1.28.0 on Windows (pip) and WSL (PPA); `_bootstrap.py` finds pip SUMO.
- **A1/A2 Simu5G** (#8, #9 → PR #22): clean install in `~/simulators` following the new guide (27 min); NR example in Cmdenv + Qtenv.
- **B2 Study area** (#13 → PR #23): 4 × 4 km box, no sea → [decision 0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo).
- **B3 Road network** (#14 → PR #24): 3,356 nodes / 7,124 edges / 514.5 km; SUMO network left-hand, 0 stuck cars.
- **B4 Hospital entrance** (#15 → PR #25): Gate 1, Regent Street; test ambulance NW corner → gate, 3.6 km, 9.6 min.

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

Written 2026-11-29 by `RidmalChamod`. **Status: done.** PRs #20–#31 reviewed by a teammate and merged on 2026-11-29.
Still open: the teammates' own setup (E1–E6) and the roles (Q5). To confirm with the team at the first meeting.

| | |
|---|---|
| **End date** | 2026-11-29 (all PRs merged) |
| **Architecture version at end** | v3.1 + decisions 0001, 0003–0005 (whether this is a new version: Phase 1 meeting) |

### Done
| Task | Result / evidence (link) |
|---|---|
| E3 (own part) | Python 3.13.7 `.venv`, `check_env.py` → PR #20 |
| B1 SUMO | SUMO 1.28.0 Windows + WSL, [setup.md §3](../setup.md#3-sumo) → PR #21 |
| A1, A2 Simu5G | OMNeT++ 6.4.0 + INET 4.7.0 + Simu5G v1.8.1, [setup.md §2](../setup.md#2-omnet--inet--simu5g), screenshot → PR #22 |
| B2 Study area (Q1) | [decision 0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) → PR #23 |
| B3 Road network | [data.md §1](../data.md#1-road-map-openstreetmap) → PR #24 |
| B4 Hospital entrance | [data.md §1 Hospital entrance](../data.md#hospital-entrance), `scripts/sumo/test_ambulance.py` → PR #25 |
| C1 OpenCelliD | [data.md §2](../data.md#2-tower-sites-opencellid), `data/processed/opencellid_colombo.csv` → PR #26 |
| C2 Tower layout (Q3) | [decision 0004](../decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population), [data.md §4](../data.md#4-demand-data-worldpop-population) → PR #27 |
| C3 Radio model (Q4) | [decision 0005](../decisions.md#0005--radio-model-and-parameters), [data.md §3](../data.md#3-signal-strength-rsrp-model-based) → PR #28 |
| A3 Simu5G results | [EXP-001](../experiments.md#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay) → PR #29 |
| A4 SUMO ↔ Simu5G (Q2) | [decision 0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators), [setup.md §2.9](../setup.md#29-veins-connect-sumo-to-simu5g), Simu5G patch → PR #30 |

### Not done
| Task | Why | Moved to |
|---|---|---|
| E1–E6 (teammates), Q5 roles | Teammates had not joined yet | Stay in Phase 0 as catch-up (#5, #6, #7, #19). `Dilumi26` done and Q5 agreed 2026-12-08; `samadhiniperera` joined 2026-12-08, catch-up done (confirmed 2026-12-22) |
| End-of-phase demo with a live repeat | Team not complete | First team meeting |

### What we learned
- **OpenCelliD positions are not tower positions:** they follow the roads where contributors measured; useful only as a density check.
- **SUMO drops OSM `service` roads** (driveways), so trips end on Regent Street in front of the hospital gate.
- **Simu5G runs overwrite each other** in `results/<config>`: always use `--result-dir` per experiment.
- **Each handover pauses data for ~80 ms**, and overload turns milliseconds into seconds: both matter for the decision engine.
- **Simu5G v1.8.1 cannot handle cars that appear or leave during a run** (issue #316): our patch fixes it; check upstream before upgrading.
- A first explanation (high SINR because interference was off) was wrong: test assumptions before writing them down.
- Network problems in WSL (IPv6): `-o Acquire::ForceIPv4=true` for apt.

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| v3 → v3.1 recorded | [0002](../decisions.md#0002--architecture-v31-as-the-working-draft) | v3.1 |
| Study area: Colombo, 4 × 4 km | [0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) | to discuss |
| Tower layout: HetNet grid by population | [0004](../decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population) | to discuss |
| Radio model: 3GPP UMa + UMi | [0005](../decisions.md#0005--radio-model-and-parameters) | to discuss |
| Python ↔ simulators: hybrid via Veins | [0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators) | to discuss |

### Input for the thesis
- Study-area comparison (decision 0003), demand maps (`docs/img/demand-maps.png`), OpenCelliD trail finding (decision 0004).
- Radio parameter table with sources (decision 0005): the "simulation setup" table of the thesis.
- EXP-001: handover interruption (~80 ms) and load effects; figure `docs/img/exp-001-sinr-delay.png`.
- Simu5G #316 patch: a contribution to the simulator; mention in the implementation chapter.
- Limitations: synthetic tower positions, uncalibrated 3GPP values, 20 MHz simulated bandwidth, WorldPop 2020 residential data.
