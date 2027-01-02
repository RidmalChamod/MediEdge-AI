# Phases

Plan to the end of Semester 8 (16 weeks), from the proposal work plan. **The plan can change in every phase.**
Phase numbers follow the order of the work plan. Phase status is shown in the root [README](../../README.md#project-plan).

| Phase | Name | Weeks (plan) | File |
|---|---|---|---|
| 0 | Foundation: install tools and collect data | ~1 | [phase-0.md](phase-0.md) |
| 1 | Road graph & simulator | 0–2 | [phase-1.md](phase-1.md) |
| 2 | Handover model (A3) | 1–3 | [phase-2.md](phase-2.md) |
| 3 | HMM build + validate | 2–5 | [phase-3.md](phase-3.md) |
| 4 | LinUCB edge scorer | 4–7 | [phase-4.md](phase-4.md) |
| 5 | L4 decision engine | 5–9 | [phase-5.md](phase-5.md) |
| 6 | LLM agents (LoRA) | 7–11 | [phase-6.md](phase-6.md) |
| 7 | Full evaluation | 10–13 | |
| 8 | Conference paper draft | 12–14 | |
| 9 | Thesis write-up | 13–16 | |

Phases overlap; a phase can start before the previous one ends.

## Every phase follows the same cycle

```
 START                          DURING                           END
 ─────                          ──────                           ───
 Phase meeting                  Work in GitHub issues + PRs      Review meeting
  • discuss architecture        One-line entries in the Log      Fill in the Review section
  • agree tasks + owners        Decisions → decisions.md         Architecture changed?
 Copy TEMPLATE.md, fill Plan    Update docs/README.md status       yes → follow architecture.md
 Create GitHub issues                                            Update status, README, CHANGELOG
 (milestone = phase)
```

### Starting a phase
1. Copy [TEMPLATE.md](TEMPLATE.md) to `phase-N.md`.
2. Hold the phase meeting. **Review the current architecture** ([architecture.md](../architecture/architecture.md)): does anything need to change for this phase?
3. Fill in the **Plan** section: goal, tasks, owners, "done when" for each task.
4. Create one GitHub issue per task, in the phase's milestone.
5. Set the phase to *In progress* in the root README phase table and in the status in [docs/README.md](../README.md).

### During a phase
- Add a short dated entry to the **Log** whenever something is finished, blocked or learned.
- Write a decision record for every choice that matters.

### Ending a phase
1. Review meeting: go through every task's "done when".
2. Fill in the **Review** section: done, not done (and where it moves), lessons, architecture changes.
3. If the architecture changed, follow [architecture.md](../architecture/architecture.md#how-to-change-the-architecture).
4. Set the phase to *Done* in the root README, update the status in [docs/README.md](../README.md) and the root [CHANGELOG.md](../../CHANGELOG.md).
