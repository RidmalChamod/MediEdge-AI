# Documentation

**Read this page first.** It shows where the project is and where every document lives.
Update the status part at least once a week and at every phase change.

## Status

| | |
|---|---|
| **Last updated** | 2027-01-02 |
| **Current phase** | [Phase 4 — LinUCB edge scorer](phases/phase-4.md); Phase 6 is being planned ([#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126)) · Phases [1](phases/phase-1.md) and [2](phases/phase-2.md): work done, end reviews left · Phases [0](phases/phase-0.md), [3](phases/phase-3.md) and [5](phases/phase-5.md): done |
| **Architecture version** | [v3.2 proposed (working draft, not final)](architecture/architecture.md): v3.1 + decision 0006 (agents decide, algorithms as tools); team to confirm v3.2 or v4 · plus decisions 0001, 0003–0005, 0007–0020 |
| **Last supervisor answers** | 2026-12-30: 800 m layout ([0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)), staying on the current server and the main case ([0019](decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4)) agreed |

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
  - Decisions 0006–0012 and 0014 accepted; 0013: layout replaced by 0016, radio values kept
- **Phase 2** ([log](phases/phase-2.md#log)): A3 handovers and labels, metrics and baselines (0015, 0017), 180 trips at 800 m
  ([EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check), [EXP-011](experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces))
- **Phase 3** ([log](phases/phase-3.md#log)): HMM, stay forecast, comparison with the baselines
  ([EXP-007](experiments.md#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts))
- **Phase 4 tasks 1–7** ([log](phases/phase-4.md#log)): simulated edge servers, test runner, scoring with "stay", simple methods, LinUCB
  (EXP-012 to EXP-014)
- **Phase 5** ([review](phases/phase-5.md#review)): timing, preparation, patient history, safety check and backup plan
  ([EXP-015](experiments.md#exp-015--start-a-preparation-at-once-or-wait))
- **SparkX '26 Submission 2** (2026-12-11): UI/UX prototype in [submission-2/](submission-2/README.md)
- **SparkX '26 Submission 3** (2026-12-20): [PDF](submission-3/MediEdgeAI_submission3.pdf) with anonymised form responses (E2, E3) in [submission-3/evidence/](submission-3/evidence/)

### In progress
| Task | Owner | Notes |
|---|---|---|
| Phase 4 task 10: trips with detours and hospital changes | `Dilumi26`, Simu5G runs `RidmalChamod` | [#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111) |
| Phase 6 plan: the AI agents | Team | [#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126) |
| End reviews of Phases 1 and 2 | Team | Fill in the Review of each phase file |

### Next
- Phase 4 task 9: final comparison
- Docker test on a GPU computer (Phase 4 task 8)

### Blockers
_None._ The Docker test needs a GPU computer.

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
