# Phase 5 — L4 decision engine (Time and Prepare steps)

> **Done** 2027-01-02, see the [Review](#review). Plan agreed by the team on 2026-12-30 ([#89](https://github.com/RidmalChamod/MediEdge-AI/issues/89),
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
- Patient history when the current server fails before the copy: decided, the ambulance keeps its own copy (0020, #121).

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

### 2027-01-02 — Ambulance's own copy, end review (`samadhiniperera`, #121)
- All three agreed: the ambulance keeps its own copy of the patient history. The engine now uses it when the current server fails and
  the copy on the new server is missing or not complete (`backup_own_copy`, before: `backup_no_history`). No other result changes.
- Waiting stays the main rule; the reason is now in 0020. EXP-015: what "at once" checks, and when it becomes better (reviews of #129).
- [Review](#review) written.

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

Written by `samadhiniperera` on 2027-01-02, to be agreed by the team in the review of this PR.

| | |
|---|---|
| **End date** | 2027-01-02 |
| **Architecture version at end** | v3.2 proposed + decisions 0001, 0003–0020 (0020 from this phase) |

### Done
| Task | Result / evidence (link) |
|---|---|
| 1 Plan and open choices | [0020](../decisions.md#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation), agreed by all three (#89, PR #98) |
| 2 Timing trigger | `trigger.py`: starts 10 s + the preparation time before the move; gives the numbers of 0020 (#100) |
| 3 Preparation steps | `preparation.py`: preparing, ready, used, failed or cancelled (#112) |
| 4 Patient history | `patient_history.py`: copy, send the changes, check, then switch (#113). When the current server fails, the ambulance's own copy is used (#121) |
| 5 Safety check, cancel rule, backup plan | `safety.py`: every rule of 0020 has a unit test (#114) |
| 6 Connection to the test runner | `engine.py`: with "start at once" and no 100 ms rule, all 188,250 rows equal the simple step (#115) |
| 7 Comparison | [EXP-015](../experiments.md#exp-015--start-a-preparation-at-once-or-wait), repeated in part by `RidmalChamod` with the same numbers (#116, PR #129) |

Main result, 20 s preparation, B6 with the response time, per trip (EXP-015):

| Start | Cost, no failure | Interruption, current server fails | New server reserved but not used, no failure |
|---|---|---|---|
| At once | 122.1 | 8.62 s | 22.3 s |
| **Wait (main rule)** | 122.7 | 9.78 s | 8.6 s |

### Not done
| Task | Why | Moved to |
|---|---|---|
| Real preparation, switch and copy times | No GPU computer yet; all times are test values | Phase 4 task 8 ([#109](https://github.com/RidmalChamod/MediEdge-AI/issues/109)), then run EXP-015 again |
| Timing on trips that leave the planned route | The traces of the new trips do not exist yet | After Phase 4 task 10 ([#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111)) |
| Time to send the ambulance's own copy of the history | Its size and the sending time are not measured | After the Docker test ([#109](https://github.com/RidmalChamod/MediEdge-AI/issues/109)) |
| Several ambulances that need the same server | The simulation has one ambulance at a time | Phase 6 plan ([#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126)) |

### What we learned
- **Waiting does not make the service better for one ambulance.** Its gain is less reserved server time. The cost of 0019 does not
  count that, so the reason has to be written down (0020).
- **A failure of the current server is the expensive case.** With B6 the interruption goes from 0.7 to 8.6–9.8 s per trip, mostly
  because a new server is prepared from the start. A shorter preparation helps more than a better start rule.
- **Short changes of the prediction are normal.** "No prediction" must not count as a changed choice, or ready preparations are
  thrown away (#102).
- **A safety rule can hide a weak method.** The 100 ms rule lowers the cost of always move from 287 to 217 and changes nothing for B6.
  So it stays a setting and is reported.
- **Comparing with a simpler version finds mistakes.** The engine was checked row by row against the simple step before any new
  rule was judged.
- **Old prediction files give slightly different numbers.** Rebuild them with data.md §12 before an experiment.

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| Timing margin 10 s instead of v3's 5 s | 0020 | None: details inside the L4 tools; v3.2 stays proposed |
| v3's three smaller AI models are not used (architecture open question 7) | 0020 | None |
| The ambulance keeps its own copy of the patient history | 0020 (#121) | None; the team can add it to the architecture when v3.2 is confirmed |

### Input for the thesis
- EXP-015: start at once or wait, with and without server failures, as a trade between interruption and reserved server time.
- The failure cases: how the interruption grows with the preparation time.
- The rules of 0020 as the safe fallback for the agents (Phase 6).
- Limits: test values for all times and failures, one ambulance at a time, all trips follow the planned route.
