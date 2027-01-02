# Phase 5 — L4 decision engine (Time and Prepare steps)

> **Agreed** by the team on 2026-12-30 ([#89](https://github.com/RidmalChamod/MediEdge-AI/issues/89),
> [#98](https://github.com/RidmalChamod/MediEdge-AI/pull/98)). The choices are in
> [0020](../decisions.md#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation).
> The supervisor agreed with the main case of 0019 on 2026-12-30, so late plans are accepted (choice 4).

| | |
|---|---|
| **Planned weeks** | 5–9 in the work plan |
| **Start date** | 2026-12-30 (plan), in parallel with Phases 3 and 4 |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0020 (0016 and 0019 Proposed) |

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
| 2 | **Timing trigger:** when to start, from the predicted time, the preparation time and the margin | P1 | `samadhiniperera` | Unit tests; values from a config file; gives the numbers of 0020 on the 180 trips | After 1 | [#100](https://github.com/RidmalChamod/MediEdge-AI/issues/100) |
| 3 | **Preparation steps:** follows one preparation from start to ready, failed or cancelled, on the simulation clock | P1 | `samadhiniperera` | Unit tests for every state change; preparation times from the config; same seed, same result | After 1 | [#112](https://github.com/RidmalChamod/MediEdge-AI/issues/112) |
| 4 | **Patient history:** copy, send the changes, check, then switch | P1 | `samadhiniperera` | Unit tests: no switch when the copy is old or damaged | Needs 3 | [#113](https://github.com/RidmalChamod/MediEdge-AI/issues/113) |
| 5 | **Safety check, cancel rule and backup plan** | P1 | `samadhiniperera` | Unit tests for each rule of 0020, including a server that fails during a preparation and one that fails while the AI runs on it | Needs 3 | [#114](https://github.com/RidmalChamod/MediEdge-AI/issues/114) |
| 6 | **Connect to the test runner of Phase 4** ([#95](https://github.com/RidmalChamod/MediEdge-AI/issues/95)): replaces its simple preparation step | P1 | `samadhiniperera`, help from `RidmalChamod` | All 180 trips run; writes the Action table; with "always move" and no failures, the difference from the simple step is explained | Needs 2–5 and #95 | [#115](https://github.com/RidmalChamod/MediEdge-AI/issues/115) |
| 7 | **Comparison:** start at once or wait, with and without failures, all test values | P1 | `samadhiniperera`, checked by a teammate | Experiment entry in [experiments.md](../experiments.md), with the 0019 scores | Needs 6 and Phase 4 task 4 | [#116](https://github.com/RidmalChamod/MediEdge-AI/issues/116) |

### Shared data format
As agreed in [phase-4.md](phase-4.md#shared-data-format). The four commands (wait, start, cancel, switch) are enough. The Action
table also has `reason`, a short text such as `target_down`, for the decision log and the agents.
One command per second: to change the target, cancel in one second and start in the next.

### Open values (to decide before the results of task 7)
- Size of the patient history: nothing measured yet.
- Patient history when the current server fails before the copy: open in 0020, proposal there.

### Depends on
- Phase 3: HMM predictions ([0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor)).
- Phase 4: server state and delay (#94), test runner (#95), the choice, and the scoring with "stay".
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

### 2027-01-01 — Task 7: start at once or wait (`samadhiniperera`, #116)
- [EXP-015](../experiments.md#exp-015--start-a-preparation-at-once-or-wait), with `scripts/sim/compare_timing.py`: always move and B6
  with the response time, all preparation times, with and without failures, and one check per other value.
- **Without a failure the cost is about equal**, and waiting keeps the new server reserved for 62 % less time (B6, 20 s).
- **When the current server fails, starting at once is better:** 1.2 s less interruption per trip with B6, 3.7 s with always move.
- Proposal: keep waiting as the main rule, report both. To be agreed by the team in the review of this task.
- The prediction file must be made with `--holdout-speeds` (data.md §12); an older one gave slightly different numbers.
- All tasks of this phase are done once this is reviewed. Left: the patient history when the current server fails
  ([#121](https://github.com/RidmalChamod/MediEdge-AI/issues/121)) and the [Review](#review).

### 2026-12-30 — Tasks 3-6: the engine (`samadhiniperera`, #112, #113, #114, #115)
- `src/mediedge/preparation.py` (task 3), `patient_history.py` (4), `safety.py` (5) and `engine.py` (6); values in
  `configs/preparation.json` and `configs/safety.json`. Play all trips with `scripts/sim/run_trips.py --engine`.
- **Checked against the simple step of the test runner:** with "start at once" and without the 100 ms rule, all 188,250
  rows (180 trips x 5 repeats) are the same, for always move in both cases of 0019 and for B6. So every difference below
  comes from the rules of 0020.
- First numbers, not the comparison of task 7. Always move, road graph, 20 s preparation, 1 s switch, the AI keeps
  running, per trip:

| | Interruption | Ready, not used yet | Wasted | Moves | Over 100 ms (30 ms AI, 10 ms per area) |
|---|---|---|---|---|---|
| Simple step = engine, start at once | 2.16 s | 57.2 s | 1.37 | 2.16 | 42.3 % |
| Engine, wait | 2.16 s | 20.6 s | 1.12 | 2.16 | 42.3 % |
| Engine, wait, with the 100 ms rule | 1.70 s | 14.6 s | 0.60 | 1.70 | 31.9 % |
| Current server fails, start at once | 12.39 s | 37.8 s | 1.02 | 2.38 | 39.8 % |
| Current server fails, wait | 16.05 s | 13.2 s | 0.87 | 2.38 | 39.6 % |

- **Waiting has a price when a server fails:** 3.7 s more interruption per trip, because less often a server is
  already prepared. The last two rows are without the 100 ms rule.
- Table run again with the merged code on 2026-12-31 (`RidmalChamod`, agreed by `samadhiniperera`): small changes only.
- When the current server fails, the patient history is not on the new server yet in 0.74 of the trips (wait) and 0.57 (at
  once). Open question in 0020.
- B5 knows no route, so it has no time to wait for: the engine starts at once for B5.

### 2026-12-30 — Task 2: timing trigger (`samadhiniperera`)
- `src/mediedge/trigger.py`, values in `configs/trigger.json`. `check_trigger_timing.py` now uses it and gives the same
  numbers as in 0020 on the 180 trips.
- Spread of the preparation time: read as a standard deviation of 20 % (normal distribution), so a 10 s preparation is
  planned as 13.3 s.
- After the review of #101: starts at once when the ambulance is already in the chosen server's area. In 0020: what
  `needed_in_s` means for a free neighbour, "no prediction" is not a changed choice, and cancelling at once is an extra
  check.

### 2026-12-30 — Plan agreed (`samadhiniperera`, #89)
- 0020 accepted with the changes from the review of #98: a full target is cancelled after 5 s instead of at once, the
  100 ms rule is a setting and rejected plans are counted, PREPARE without a time waits, 5 s is the main cancel time,
  `reason` added to the Action table.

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
