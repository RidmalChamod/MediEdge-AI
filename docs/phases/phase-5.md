# Phase 5 — L4 decision engine (Time and Prepare steps)

> **Proposal** by `samadhiniperera`, 2026-12-30, for the team to agree in
> [#89](https://github.com/RidmalChamod/MediEdge-AI/issues/89). The choices are in
> [0020](../decisions.md#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation) (Proposed).

| | |
|---|---|
| **Planned weeks** | 5–9 in the work plan |
| **Start date** | 2026-12-30 (plan), in parallel with Phases 3 and 4 |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0020 (0016, 0019 and 0020 Proposed) |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
An **L4 engine that carries out the choice of Phase 4 safely**: it decides when to start preparing the chosen edge server,
follows the preparation, copies the patient history, switches the AI, and has a backup plan when something fails. It
also gives the agents (Phase 6) a safety check and a fallback plan.

### Architecture review
- v3 ([v3.md](../architecture/v3.md), L4 items 5 and 6): a trigger that is 95 % sure with a 5 s margin, a choice between
  AI model sizes, and a validator on every plan. In v3.2
  ([0006](../decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip)) these are tools and the fallback
  for the agents.
- **Changed (0020):** a 10 s margin instead of 5 s, because the arrival time is less certain than v3 assumed; no smaller
  AI model, because the medical AI is a third-party service.
- **First check** (180 trips at 800 m, HMM predictions): with a 10 s margin, waiting gives the same interruption as
  starting at once, and the new server waits unused for much less time (numbers in 0020).

### Tasks
| # | Task | Priority | Owner | Done when (verification) | Start | Issue |
|---|---|---|---|---|---|---|
| 1 | **Phase 5 meeting:** agree this plan and the choices of 0020 | P1 | Team, proposal by `samadhiniperera` | This plan and 0020 merged | Now | [#89](https://github.com/RidmalChamod/MediEdge-AI/issues/89) |
| 2 | **Timing trigger:** when to start, from the predicted time, the preparation time and the margin | P1 | `samadhiniperera` | Unit tests; values from a config file; gives the numbers of 0020 on the 180 trips | After 1 | |
| 3 | **Preparation steps:** follows one preparation from start to ready, failed or cancelled, on the simulation clock | P1 | `samadhiniperera` | Unit tests for every state change; preparation times from the config; same seed, same result | After 1 | |
| 4 | **Patient history:** copy, send the changes, check, then switch | P1 | `samadhiniperera` | Unit tests: no switch when the copy is old or damaged | Needs 3 | |
| 5 | **Safety check, cancel rule and backup plan** | P1 | `samadhiniperera` | Unit tests for each rule of 0020, including a server that fails during a preparation and one that fails while the AI runs on it | Needs 3 | |
| 6 | **Connect to the test runner of Phase 4** ([#95](https://github.com/RidmalChamod/MediEdge-AI/issues/95)): replaces its simple preparation step | P1 | `samadhiniperera`, help from `RidmalChamod` | All 180 trips run; writes the Action table; with "always move" and no failures, the difference from the simple step is explained | Needs 2–5 and #95 | |
| 7 | **Comparison:** start at once or wait, with and without failures, all test values | P1 | `samadhiniperera`, checked by a teammate | Experiment entry in [experiments.md](../experiments.md), with the 0019 scores | Needs 6 and Phase 4 task 4 | |

### Shared data format
As agreed in [phase-4.md](phase-4.md#shared-data-format). The four commands (wait, start, cancel, switch) are enough. Proposed
addition to the Action table: `reason`, a short text such as `target_down`, for the decision log and the agents.
One command per second: to change the target, cancel in one second and start in the next.

### Open values (to decide before the results of task 7)
- Cancel after 3, 5 or 10 s of a changed choice (5 s proposed; tuned on the training seeds).
- PREPARE without a predicted time (about 6 % of the PREPARE seconds, 0018): wait, or start at once. Both are tested.
- Size of the patient history: nothing measured yet.

### Depends on
- Phase 3: HMM predictions ([0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor)).
- Phase 4: server state and delay (#94), test runner (#95), the choice, and the scoring with "stay".
- The supervisor's answer on 0019: does the AI keep running on the old server until the new one is ready?
- Docker test (Phase 4 task 8): real preparation times.

### Risks
| Risk | What we do if it happens |
|---|---|
| The Docker test gives very different preparation times | Times are config values; run task 7 again |
| Preparation takes longer than the warning (at 30 s, 16 % of the moves are late even when starting at once) | Keep the AI on the old server; report the late moves |
| Phase 4's test runner is late | Test tasks 2–5 on small made-up trips and on the HMM predictions |
| The medical AI cannot save and load its patient history | Ask the supervisor; the stand-in service of 0007 supports it, stated as an assumption |
| Our trips always follow the expected route, so timing looks too easy | Also run the HMM's wrong-route predictions (0018, check 2) |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue. Write when something is finished, blocked or learned.

### 2026-12-30 — Plan proposed (`samadhiniperera`, #89)
- Plan and 0020 written for the team to agree. First check of the trigger: `scripts/sim/check_trigger_timing.py`.

---

## Review

_Fill in at the end-of-phase meeting._

| | |
|---|---|
| **End date** | |
| **Architecture version at end** | vX.Y |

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
| None / ... | | |

### Input for the thesis
Results, figures or problems from this phase worth writing about.
