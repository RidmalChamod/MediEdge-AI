# Changelog

Project milestones, newest first. Detailed history is in each phase file's **Log** (`docs/phases/`) and in git.

## 2027-01-02
- **Phases 1 and 2 done** (end reviews in `docs/phases/`, #117): the Colombo simulation map with traces of 180 trips, and the A3
  handovers, labels, metrics and first baselines at 800 m.
- **Phase 6 — LLM agents planned** (`docs/phases/phase-6.md`, decision 0021 proposed, #126): four agents with the L4 methods as
  tools, ready-made small models first, then LoRA.
- **Phase 5 — L4 decision engine done** (end review in `docs/phases/phase-5.md`): timing trigger, preparation steps, patient
  history, safety check and backup plan (decision 0020). Waiting reserves the new server 62 % less than starting at once, but
  gives 1.2 s more interruption when the current server fails (EXP-015).

## 2027-01-01
- **Phase 3 — HMM build + validate done** (end review in `docs/phases/phase-3.md`, #117): HMM next-site predictor, scoring
  tool, coverage analyser and baselines B0–B4b (decisions 0017, 0018). At 800 m the HMM is about equal to B4b and
  much better than the road graph with a wrong route (EXP-007).

## 2026-12-22
- **Phase 2 — Handover model (A3) started**, in parallel with Phase 1: owners agreed; results provisional until the
  supervisor accepts the working network (decision 0013).
- **Architecture v3.2 (proposed)** from decision 0006: agents decide the preparation on every trip, using the L4
  algorithms as tools. v3.1 frozen in `docs/architecture/v3.1.md`. Team to confirm v3.2 or v4.
- `main` is protected: every change goes through a reviewed pull request.

## 2026-12-20
- **Phase 1 tasks 4 and 5 done:** traces for 180 ambulance trips (EXP-004), road graph with ETA and next tower (EXP-005).
- Decisions: 0013 working network, macro only, 1732 m (proposed, waiting for the supervisor); 0014 road graph via sumolib.
- SparkX '26 Submission 3 with anonymised form responses.

## 2026-12-11
- Decision 0012 (MIESM error model) and Simu5G patch 2d; EXP-002 rerun.
- SparkX '26 Submission 2 (UI/UX prototype).

## 2026-12-08 – 2026-12-10
- Team complete (3 members); roles agreed; Phase 1 started. Decisions 0006 (agents decide, algorithms as tools),
  0007 (L2/L3), 0008–0011 accepted.
- **Phase 1 tasks 1–3 done:** tower layout, Simu5G Colombo scenario (EXP-002), ambulance trips (180/180 arrive).

## 2026-11-29
- **Phase 0 done** (PRs #20–#31, reviewed and merged): tools installed and documented, Colombo road network,
  hospital entrance, OpenCelliD and WorldPop data, first experiment (EXP-001). Teammates' setup (E1–E6) and roles still open.
- Decisions: 0001 hybrid simulator coupling via Veins, 0003 study area (4 × 4 km, Colombo), 0004 HetNet tower layout,
  0005 3GPP radio model.
- Simu5G v1.8.1 patched for Veins cars (upstream issue #316); fix shared on the issue.
- Phase 1 draft plan started.

## 2026-11-28
- Meeting notes folder removed: decisions go to `docs/decisions.md`, tasks to GitHub issues.
- Documentation simplified: 37 files → 13. One file per topic (project, architecture, setup, data, decisions, experiments) and one file per phase (plan + log + review).

## 2026-11-26
- Documentation system: status page, project charter, team, glossary, phase plan/progress/review, experiment log, meeting index.
- Architecture recorded as **v3** (original) and **v3.1** (working draft) → [decision 0002](docs/decisions.md#0002--architecture-v31-as-the-working-draft).
- Removed study area and parameter values that were not decided by the team.

## 2026-11-25
- Repository created. **Phase 0 — Foundation** started.
