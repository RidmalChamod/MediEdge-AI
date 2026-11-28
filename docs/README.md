# Documentation

**Read this page first.** It shows where the project is and where every document lives.
Update the status part at least once a week and at every phase change.

## Status

| | |
|---|---|
| **Last updated** | 2026-11-28 |
| **Current phase** | [Phase 0 — Foundation](phases/phase-0.md) |
| **Architecture version** | [v3.1 (working draft, not final)](architecture/architecture.md) |
| **Next meeting** | First team meeting: date to be agreed |

Live task status (who is doing what) is on the **GitHub project board**. This page only gives the summary.

### Done
- Repository structure and documentation system (simplified on 2026-11-28 to fewer files)
- Architecture recorded: v3 (original) and v3.1 (working draft)
- Repository on GitHub (private), `main` protected, teammates invited
- Original PDFs in `docs/architecture/source/`
- GitHub labels, milestones (Phase 0–9) and project board

### In progress
| Task | Owner | Notes |
|---|---|---|
| Teammates join: accept invite, clone, set up Python, practice PR on the team table in [project.md](project.md#team) | Teammates | See README "Getting started" |
| Create Phase 0 issues on GitHub (E1–E6, A1–A4, B1–B4, C1–C3) | `RidmalChamod` | Then assign A, B and C |

### Next
- Teammates join; each member takes role A, B or C → [Phase 0 split](phases/phase-0.md#how-the-work-is-split)
- Study area chosen: **Colombo, 4 × 4 km box around the National Hospital** ([decision 0003](decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo))
- Install OMNeT++ + Simu5G and SUMO on all laptops (a test run on 2026-11-28 worked, see the Phase 0 log)
- Road map, tower data, RSRP model parameters

### Blockers
_None._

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
