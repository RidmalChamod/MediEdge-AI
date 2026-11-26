# Phases

Plan to the end of Semester 8 (16 weeks), from the proposal work plan. **The plan can change in every phase.**
Phase numbers follow the order of the work plan.

| Phase | Name | Weeks (plan) | Status | Folder |
|---|---|---|---|---|
| 0 | Foundation: install tools and collect data | ~1 | **In progress** | [phase-0-foundation](phase-0-foundation/) |
| 1 | Road graph & simulator | 0–2 | Not started | |
| 2 | Handover model (A3) | 1–3 | Not started | |
| 3 | HMM build + validate | 2–5 | Not started | |
| 4 | LinUCB edge scorer | 4–7 | Not started | |
| 5 | L4 decision engine | 5–9 | Not started | |
| 6 | LLM agents (LoRA) | 7–11 | Not started | |
| 7 | Full evaluation | 10–13 | Not started | |
| 8 | Conference paper draft | 12–14 | Not started | |
| 9 | Thesis write-up | 13–16 | Not started | |

Phases overlap; a phase can start before the previous one ends.

## Every phase follows the same cycle

```
 START                          DURING                           END
 ─────                          ──────                           ───
 Phase meeting                  Work in GitHub issues + PRs      Review meeting
  • discuss architecture        Log progress in progress.md      Write review.md
  • agree tasks + owners        Decisions → docs/decisions/      Architecture changed?
 Write plan.md                  Update STATUS.md weekly            yes → new version
 Create GitHub issues                                              (01-architecture/README.md)
 (milestone = phase)                                             Update STATUS.md, README, CHANGELOG
```

### Starting a phase
1. Copy [TEMPLATE/](TEMPLATE/) to `phase-N-short-name/`.
2. Hold the phase meeting. **Review the current architecture** ([../01-architecture/current.md](../01-architecture/current.md)): does anything need to change for this phase?
3. Fill in `plan.md`: goal, tasks, owners, "done when" for each task.
4. Create one GitHub issue per task, in the phase's milestone.
5. Set the phase to *In progress* in the table above and in [../STATUS.md](../STATUS.md).

### During a phase
- Add a short dated entry to `progress.md` whenever something is finished, blocked or learned.
- Write a decision record for every choice that matters.

### Ending a phase
1. Review meeting: go through every task's "done when".
2. Fill in `review.md`: done, not done (and where it moves), lessons, architecture changes.
3. If the architecture changed, follow [../01-architecture/README.md](../01-architecture/README.md).
4. Set the phase to *Done* here, update [../STATUS.md](../STATUS.md) and the root [CHANGELOG.md](../../CHANGELOG.md).
