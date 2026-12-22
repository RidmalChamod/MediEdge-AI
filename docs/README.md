# Documentation

**Read this page first.** It shows where the project is and where every document lives.
Update the status part at least once a week and at every phase change.

## Status

| | |
|---|---|
| **Last updated** | 2026-12-22 |
| **Current phase** | [Phase 1 — Road graph & simulator](phases/phase-1.md): tasks 1–5 done; working network ([decision 0013](decisions.md#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set)) waiting for the supervisor · [Phase 2 — Handover model (A3)](phases/phase-2.md): in progress since 2026-12-22, in parallel (results provisional until 0013) · [Phase 0](phases/phase-0.md): done |
| **Architecture version** | [v3.2 proposed (working draft, not final)](architecture/architecture.md): v3.1 + decision 0006 (agents decide, algorithms as tools); team to confirm v3.2 or v4 · plus decisions 0001, 0003–0005, 0007–0014 |
| **Next meeting** | Supervisor meeting: decision 0013, Phase 2 plan, architecture v3.2 (date to be agreed) |

Live task status (who is doing what) is on the **GitHub project board**. This page only gives the summary.

### Done
- Repository, documentation system, GitHub labels, milestones, project board, 15 Phase 0 issues
- Architecture recorded: v3 (original), v3.1 (frozen in [v3.1.md](architecture/v3.1.md)) and v3.2 (proposed, from
  [decision 0006](decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip))
- **Phase 0 technical work** (all by `RidmalChamod`, PRs #20–#31, reviewed and merged 2026-11-29), see the [Phase 0 review](phases/phase-0.md#review):
  - Tools: Python `.venv`, SUMO 1.28.0, OMNeT++ 6.4.0 + INET 4.7.0 + Simu5G v1.8.1, Veins 5.4 ([setup.md](setup.md))
  - Data: Colombo road network, hospital Gate 1, OpenCelliD cells, WorldPop demand ([data.md](data.md))
  - Decisions: [0001](decisions.md#0001--how-the-python-system-connects-to-the-simulators) simulator coupling,
    [0003](decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) study area,
    [0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population) tower layout,
    [0005](decisions.md#0005--radio-model-and-parameters) radio model
  - First experiment: [EXP-001](experiments.md#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay)
- **SparkX '26 Submission 1** (2026-11-29): problem and solution proposal in [submission_1/](submission_1/SparkX_ProjectProposal_MediEdgeAI.pdf), tag `submission-1`
- **Phase 0 catch-up**: roles agreed (Q5, 2026-12-08), all members set up, Phase 0 issues #5–#19 closed
- **Phase 1 tasks 1–5** (2026-12-09 → 2026-12-20, PRs #49–#61), see the [Phase 1 log](phases/phase-1.md#log):
  - Task 1 tower layout, task 2 Simu5G Colombo scenario ([EXP-002](experiments.md#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform)),
    task 3 ambulance trips (180/180 arrive), task 4 traces for 180 trips ([EXP-004](experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)),
    task 5 road graph, ETA and next tower ([EXP-005](experiments.md#exp-005--task-5-road-graph-route-eta-and-next-tower))
  - Decisions 0006–0012 and 0014 accepted; 0013 proposed
- **SparkX '26 Submission 2** (2026-12-11): UI/UX prototype in [submission-2/](submission-2/README.md)
- **SparkX '26 Submission 3** (2026-12-20): [PDF](submission-3/MediEdgeAI_submission3.pdf) with anonymised form responses (E2, E3) in [submission-3/evidence/](submission-3/evidence/)

### In progress
| Task | Owner | Notes |
|---|---|---|
| Supervisor approval of the working network ([decision 0013](decisions.md#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set)) | `RidmalChamod` | Plus 0013's open questions (edge server per site or group; move on load) |
| Phase 2 task 1: design session (metrics, baselines, A3 values) | Team | [phase-2.md](phases/phase-2.md#tasks) |
| Phase 2 tasks 2, 6: A3 replay code, layout re-run path | `RidmalChamod` | |
| Phase 2 tasks 3, 4: A3 vs Simu5G (EXP-006), ground-truth labels | `Dilumi26` | Need task 2 first |
| Phase 2 task 5: simple baselines | `samadhiniperera` | Needs task 1 metrics |
| Close Phase 1 | Team | Fill in the [Review](phases/phase-1.md#review) after 0013, then close the Phase 1 milestone (all its issues are closed) |

### Next
- Supervisor meeting: 0013, Phase 2 plan, architecture v3.2 (or v4)
- If the gNB layout changes: re-run the traces and the road → cell map (Phase 2 task 6), then Phase 2 tasks 3–5
- Phase 2 task 1 design session ([#63](https://github.com/RidmalChamod/MediEdge-AI/issues/63)): metrics, baselines, A3 values

### Blockers
_None._ Phase 2 results stay provisional until decision 0013 is accepted.

### Open questions
See [architecture open questions](architecture/architecture.md#open-questions-for-this-version) and [open decisions](decisions.md).

## Documents

| File | What is inside | When to update |
|---|---|---|
| [project.md](project.md) | Charter (problem, goals, targets), team, glossary | When scope, team or roles change |
| [architecture/architecture.md](architecture/architecture.md) | Current architecture (**not final**), how to change it, version history, original PDFs | When a phase discussion changes the design |
| [phases/](phases/) | One file per phase: plan, progress log, review | Start, during and end of each phase |
| [setup.md](setup.md) | Dev environment, OMNeT++/Simu5G, SUMO install guides | When installing or fixing a tool |
| [data.md](data.md) | Dataset guides: source, licence, steps, records | When collecting or processing data |
| [experiments.md](experiments.md) | One entry per simulation experiment | Every run whose results we keep |
| [decisions.md](decisions.md) | Decision records: what we chose and why | Every important choice |

**New member?** Read only these four: root [README](../README.md), this page, [project.md](project.md) and the current phase file.
Everything else, read when your task needs it.

## Where does it go?

| I just... | Write it in |
|---|---|
| started or finished a task | GitHub issue + one line in the phase file's **Log** |
| made a choice between options | a new record in [decisions.md](decisions.md) |
| changed how the system works | decision record → [architecture.md](architecture/architecture.md) (follow "How to change the architecture") |
| installed a tool / hit an install error | [setup.md](setup.md) |
| downloaded or processed data | [data.md](data.md) |
| ran an experiment | [experiments.md](experiments.md) |
| agreed something in a meeting | a decision → [decisions.md](decisions.md); a task → GitHub issue |
| finished a phase | the phase file's **Review**, the status above, root README phase table, `CHANGELOG.md` |
