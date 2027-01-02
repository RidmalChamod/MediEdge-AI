# Phase 4 — LinUCB edge scorer (Choose step)

> **Started** 2026-12-29, in parallel with Phase 3. Plan, values and owners agreed by the team
> ([#88](https://github.com/RidmalChamod/MediEdge-AI/issues/88)); the design is
> [0019](../decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4).
>
> **Supervisor agreed on 2026-12-30:** the AI may stay on its current server, and it keeps running on the old server when
> the new one is not ready (main case). Tasks 4–7 and 9 can start.

| | |
|---|---|
| **Planned weeks** | 4–7 in the work plan |
| **Start date** | 2026-12-29 |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0019 (0016 and 0019 Proposed) |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
An **L4 tool that chooses the edge server**: when the ambulance is about to enter another server's area, should the AI
stay, move to the next server, or move to a free neighbour? It is compared fairly with simple rules, on trips it did
not learn from, and gives its choice in a format Phase 5 and the agents can use.

### Architecture review
- v3 ([v3.md](../architecture/v3.md), L4 item 4): a contextual bandit (LinUCB) with 6 arms, one per edge server, and a
  reward graded by the Medical Agent. In v3.2 ([0006](../decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip))
  it is a tool for the agents.
- **Changed for this phase (0019):** 3 choices (stay, next server, free neighbour) instead of one arm per server,
  because 11 arms are too many for 441 migrations; and a reward from measured results with fixed weights, because the
  agents do not exist yet.
- **First check** (180 trips at 800 m, fixed loads, posted in [#88](https://github.com/RidmalChamod/MediEdge-AI/issues/88)):
  neither "always move" nor "never move" is best every time. With an 8 ms AI, the choice matters for the 100 ms limit
  only when a server is nearly full; with 30 or 50 ms it matters much more often.

### Tasks
| # | Task | Priority | Owner | Done when (verification) | Start | Issue |
|---|---|---|---|---|---|---|
| 1 | **Phase 4 meeting:** agree the plan, values and scoring | P1 | Team | This plan and decision 0019 merged; supervisor's answers added | Now | [#88](https://github.com/RidmalChamod/MediEdge-AI/issues/88) |
| 2 | **Simulated edge servers:** load per server and second, neighbour table, delay between servers, response time (rules in 0019) | P1 | `RidmalChamod` | Unit tests; the same seed gives the same loads; averages and ranges as in 0019; values from a config file | Now | [#94](https://github.com/RidmalChamod/MediEdge-AI/issues/94) |
| 3 | **Test runner:** plays each trip second by second with a predictor, a chooser and a simple preparation step; records where the AI runs | P1 | `RidmalChamod` | With "always move", the road graph and the case "AI stops", gives EXP-011's interruption for B4 (or the difference is explained); writes the shared data format | Now | [#95](https://github.com/RidmalChamod/MediEdge-AI/issues/95) |
| 4 | **Scoring with "stay":** the four measures of 0019 and the 95th percentile response time | P1 | `Dilumi26` | Unit tests on small made-up trips, including staying and a quick return | Now | [#105](https://github.com/RidmalChamod/MediEdge-AI/issues/105) |
| 5 | **Simple methods:** always move, never move, skip short stays, B5 (signal + load), B6 (fixed mix) | P1 | `RidmalChamod` | Each runs on all trips and is scored with task 4 | Now | [#106](https://github.com/RidmalChamod/MediEdge-AI/issues/106) |
| 6 | **LinUCB**, first with the road graph's predictions | P1 | `RidmalChamod` | Unit tests; learns on the training seeds only; frozen on the test seeds; same seed, same result | Needs 4 | [#107](https://github.com/RidmalChamod/MediEdge-AI/issues/107) |
| 7 | **Use the HMM** instead of the road graph | P1 | `RidmalChamod`, help from `Dilumi26` | Same runs with the HMM's `pred_edge_prob`; both reported | Needs 6 | [#108](https://github.com/RidmalChamod/MediEdge-AI/issues/108) |
| 8 | **Docker test:** real preparation time and AI response time ([0007](../decisions.md#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed)) | P1 | `RidmalChamod` | Each step measured about 20 times on a GPU computer; mean and spread recorded | When a GPU computer is available | [#109](https://github.com/RidmalChamod/MediEdge-AI/issues/109) |
| 9 | **Final comparison:** all methods, all test values, both cases | P1 | `samadhiniperera`, checked by `Dilumi26` | Experiment entry in [experiments.md](../experiments.md), including the values where a simple rule is as good | Needs 5, 6, 7 | [#110](https://github.com/RidmalChamod/MediEdge-AI/issues/110) |
| 10 | **New trips:** detours, and a hospital change during the trip (20–30 trips) | P2 | `Dilumi26`; Simu5G runs `RidmalChamod` | All ambulances arrive; traces and labels exported; reported separately from the 180 trips | After 4 | [#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111) |

Until Phase 5 has its own timing, task 3 starts a preparation as soon as a move is chosen.

### Shared data format
One row per trip second, with `trip_id` and `t_trip_s`. Agreed in #88.

| Table | From → to | Columns |
|---|---|---|
| Prediction | Phase 3 → 4, 5 | as [data.md §11](../data.md#11-next-site-predictions-and-scores), plus `pred_edge_prob` (HMM site probabilities summed for the most likely **other** server; the share on the current server is `pred_same_edge_prob`; `prob` stays for the site; [data.md §11](../data.md#phase-4-columns-next-edge-server-and-the-stay-there-77-88)), `stay_s` (expected stay in the next area), `after_edge` (the area after that) |
| Server state | Phase 4 → 4, 5 | `repeat`, `edge_id`, `load` (0–1), `up`, `free_gpu_gb` (empty until task 8) |
| Server delay (one fixed table) | Phase 4 → 4, 5 | `from_edge`, `to_edge`, `rtt_ms` |
| Choice | Phase 4 → 5 | `action` (stay / move), `target_edge`, `needed_in_s` (meaning: [0020](../decisions.md#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation)) |
| Action | Phase 5 → 4, scoring | `command` (wait / start / cancel / switch), `prep_edge`, `prep_state` (none / preparing / ready / failed), `ai_edge`, `fallback` (empty / stay / prepared / plan / neighbour, `src/mediedge/engine.py`), `reason` (short text, e.g. `target_down`) |

- `cur_edge` (the ambulance's server area) and `ai_edge` (where the AI runs) can be different.
- Phases 4 and 5 run together, second by second: the choice depends on where the AI is now. The files are the record.

### Open values (to decide in this phase, before any result of tasks 5–7)
None left: LinUCB's inputs, its learning and the main case are in
[0019](../decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4) (#107).

### Depends on
- Phase 2: traces, labels and edge groups at 800 m ([0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)).
- Phase 3: road graph and HMM predictions (done, [0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor));
  `stay_s`, `after_edge` (#77) and `pred_edge_prob`.
- A GPU computer for task 8.

### Risks
| Risk | What we do if it happens |
|---|---|
| "Never move" is as good as LinUCB in a 4 × 4 km area | Report it, and show from which load, delay and AI speed moving helps |
| A simple rule is as good as LinUCB | Still a result: report it |
| Too few examples to learn from (441 migrations) | 3 choices only; 5 load repeats per trip; more trips later (0016, batch 2) |
| Load, delay and AI speed are not measured | Test a range and report all of it; add the Docker values (task 8) |
| Someone says we picked values that favour LinUCB | Values and weights are fixed in 0019 before the results |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue. Write when something is finished, blocked or learned.

### 2027-01-02 — Task 10: predictions and methods on these trips (`Dilumi26`, #111)
- Everything learned on the 180 normal trips, then used on the 50 new trips; told and never told about the new hospital
  ([EXP-016](../experiments.md#exp-016--predictions-and-simple-methods-on-detours-and-hospital-changes), data.md §15).
- Detours hurt little: the road graph misses 2.1 % (normal 1.1 %). A hospital change is the hard case: misses 16 %, 28 s
  interruption per trip at 20 s preparation; being told cuts the waste from 41 % to 27 %.
- B6 with the response time stays the best simple method on both kinds; being told hardly changes its cost (112.4 → 112.3).
- For Phase 6: the Network Agent's `off_route` alert almost never fires on these trips, and its "road graph behind" rule hurts on
  hospital changes.

### 2027-01-02 — Task 10: traces of the detours and hospital changes (`RidmalChamod`, #111)
- Both runs of `Dilumi26`'s trips done in Simu5G at 800 m without errors: 50 trips, no missing seconds, 99.81 % of the packets
  received. Traces, A3 handovers and labels in git ([data.md §15](../data.md#15-trips-that-leave-the-planned-route-detours-hospital-change)).
- 184 changes of edge server: 3.2 per detour and 4.4 per hospital change (normal trips: 2.45). 32 % go back to the server just left
  (normal trips: 12 %).
- Ping-pong is 6.9 % of the handovers, but only between cells of the same site, so no edge server changes because of it.
- `make_trace_runs.py` accepts level names with `_`.
- Next: the predictors and the methods on these trips, reported separately, with and without being told about the new hospital.

### 2027-01-01 — Task 10: trips that leave the planned route (`Dilumi26`, #111)
- `scripts/sumo/make_detour_trips.py` ([data.md §15](../data.md#15-trips-that-leave-the-planned-route-detours-hospital-change)):
  30 detour trips (seed 7) and 20 trips with a hospital change (seed 8), off-peak traffic. Every driven route is a fixed list of
  roads, so SUMO and Simu5G play the same trip; `planned_routes.csv` keeps the planned route and where the trip leaves it.
- Run in SUMO: all 50 ambulances arrive, 0 ambulance teleports, 1 of 1,739 background cars (0.06 %), which passes 0009.
  Detours add 208 to 1,645 m (median 728 m).
- Counts, method and second hospital agreed by all three in #111; both "told" and "never told" about the new hospital are
  tested. Next: the Simu5G runs at 800 m (`RidmalChamod`).

### 2026-12-31 — Task 7: LinUCB with the HMM (`RidmalChamod`, #108)
- [EXP-014](../experiments.md#exp-014--linucb-and-b6-with-the-hmms-predictions), main case. Cost per trip with the HMM: LinUCB 125.4, B6
  with the response time 123.8 (road graph: 126.6 and 122.7). The two predictors are about equal on these trips, and B6
  stays the best method.
- B6 also gets the HMM's predictions, so the predictor and the method can be told apart (choice of the owner).
- `--pred hmm` in `tune_baselines.py` and `train_linucb.py`; LinUCB itself is unchanged.
- EXP-013: training cost per exploring value added (Dilumi26, review of #124).
- Next: the final comparison (task 9).

### 2026-12-31 — Task 6: LinUCB built and scored twice (`RidmalChamod`, #107)
- [EXP-013](../experiments.md#exp-013--linucb-with-the-road-graphs-predictions-against-the-simple-methods), main case. Cost per trip:
  first reward rule 165.7, changed rule **126.6**; B6 with the response time 122.7. **LinUCB does not beat it** (3.8 worse,
  95 %: 2.5 to 5.2). The signal makes no difference.
- Reward rule changed after the first result: a decision is judged in the area it is about, not until the next decision (0019).
  Agreed by all three. No more changes to LinUCB on these trips; the new trips (task 10) are the fresh test.
- `src/mediedge/linucb.py`, `configs/linucb.json`, `scripts/sim/train_linucb.py`.
- Next: the same with the HMM (task 7).

### 2026-12-31 — Task 5: B5 and B6 tuned, simple methods scored (`RidmalChamod`, #106)
- [EXP-012](../experiments.md#exp-012--simple-methods-for-choosing-the-server-tuned-and-scored), main case. Cost per trip: always 286.6,
  never 280.5, skip short stays 285.2, B5 140.2, B6 124.2, **B6 with the response time 122.7: the one LinUCB has to beat.**
- `scripts/sim/tune_baselines.py`. Agreed by the owner before any result, also for LinUCB: tuned in the main case only (look
  again in task 9); Phase 5 engine without the 100 ms rule and without failures; one more value when the largest
  candidate is chosen.
- Runner and engine: an old preparation is cancelled at once, not after 5 s, when a free neighbour is chosen for a missed
  move (Dilumi26, review of #118).

### 2026-12-31 — Task 6: LinUCB's open values fixed (`RidmalChamod`, #107)
- Inputs, reward, exploring, training and test seeds, and the main case are in 0019, before any result. Agreed by all three;
  Dilumi26 added the cap, the scaling, the A3 serving cell, the reward of one decision, one model per choice and the
  missing values.
- Next: tune B5 and B6, then build LinUCB.

### 2026-12-30 — Task 4: scoring with "stay" (`Dilumi26`, #105)
- `src/mediedge/stay_scoring.py`, weights in `configs/stay_scoring.json`, `scripts/sim/score_runs.py`
  ([data.md §14](../data.md#14-runner-logs-scored-with-stay)). Reads the runner's log and gives the four measures of 0019
  separately: interruption, time over 100 ms, wasted preparations, moves; and the 95th percentile response time, for every
  AI speed and delay per area. `cost()` is LinUCB's reward with the weights of 0019 (10 / 3 / 1 / 0.5; check 100 / 10 / 1 / 0.5).
- Interruption is split into switch time, server full and preparation late (review of #103).
- Checked against the runner's own totals ("always move", road graph, 20 s preparation, 1 s switch, 5 repeats): the
  same 2.22 s interruption, 1.14 wasted, 2.22 moves per trip, and 15 / 42 / 60 % over 100 ms for an 8 / 30 / 50 ms AI.
- Case "AI stops": 18.2 s per trip = 2.2 switch + 7.6 server full + 8.5 preparation late. About 13 of the
  18.2 s (70 %) come from the load model: with every server free it is 5.3 s. "Late" includes the preparation that starts
  only after a full server gets free (review of #119).
- 95th percentile response time: 430 / 1,609 / 2,682 ms for an 8 / 30 / 50 ms AI (AI keeps running). The seconds near a full
  server (load up to 0.99) dominate it.

### 2026-12-30 — Task 5: simple methods built, not scored yet (`RidmalChamod`, #106)
- `src/mediedge/choosers.py`, values in `configs/choosers.json`: never move, skip short stays, B5 and B6. How they decide
  is in 0019. `options` (the three choices) and `DecideOnce` are also for LinUCB.
- `run_trips.py --method always | never | skip | b5 | b6` plays all 180 trips x 5 repeats; every method gets the same
  predictions (`road_next`, the road graph with the stay in the next area).
- Runner: a chooser now also sees the signal per server and whether a stay is open-ended, and can decide to stay by naming
  the AI's own server. The cancel at once has its own reason, `already_elsewhere` (review of #103).
- After Dilumi26's review of #118: a neighbour chosen for a missed move is used as soon as it is ready (before, the AI waited
  until the ambulance left the area); "stay" on a full server is decided once, not every second; the weights of B5 and
  B6 are in the file names.
- Left: tune the weights of B5 and B6 on the training seeds and score everything, after #105.

### 2026-12-30 — Issues for all open tasks (`RidmalChamod`)
- #105–#111 for Phase 4, #112–#116 for Phase 5, #117 for the end reviews of Phases 1–3.
- Agreed by all three: `Dilumi26` takes task 4 from `samadhiniperera`, and the new task 10 (trips with detours and
  hospital changes).

### 2026-12-30 — Supervisor's answers (`RidmalChamod`, #88)
- Agreed: "stay", the main case (the AI keeps running on the old server), and the 800 m layout with its values. 0016, 0019
  and 0020 are Accepted; no extra 500 m run.
- No fixed rule where the AI models run: it depends on the network condition and the server load. Speed and not
  interrupting the medical agent matter most.
- 0019 now lists what LinUCB looks at, including the ambulance's signal quality.

### 2026-12-30 — Test runner: four changes after the reviews of #101 and #102 (`RidmalChamod`)
- `needed_in_s` as in 0020: 0 when the ambulance is already in the chosen server's area, the time to the next server for a
  free neighbour. Before, it was empty there, and the Phase 5 trigger would never have started 350 of 3,025
  preparations ("always move" with loads, 20 s preparation, 1 s switch).
- A preparation is cancelled at once when the ambulance is already in the area of another chosen server. Check against
  EXP-011 again (B4, 5 / 10 / 20 / 30 s): 0.29 / 0.69 / 2.82 / 7.28 s per trip (was 0.41 / 0.81 / 2.94 / 7.39). HMM:
  0.36 / 0.87 / 2.83 / 6.48 s.
- Fixed, case "AI stops": the AI was counted as running while the server of the new area was full or down. "Always move"
  with loads (20 s, 1 s switch): 18.2 s interruption per trip instead of 11.2. The main case hardly changes (2.22 s, was
  2.21; time over 100 ms the same).
- Limit added to 0019: the runner ignores site visits under 10 s, which a live system cannot know in advance.

### 2026-12-30 — Task 3: test runner (`RidmalChamod`, #95)
- `src/mediedge/runner.py`, values in `configs/runner.json`, `scripts/sim/run_trips.py`. Plays a trip second by second with
  any chooser; "always move" is included. Writes the Choice and Action columns, plus `reason`, `cur_edge`, `running` and
  the `load` of the AI's server. `fallback` comes with Phase 5.
- **Checked against EXP-011** (B4, "AI stops", every server free), interruption per trip for 5 / 10 / 20 / 30 s:
  0017 0.23 / 0.58 / 2.19 / 5.69 s; runner 0.41 / 0.81 / 2.94 / 7.39 s. The runner is stricter: 0017 lets several preparations
  run at once. The 0.75 s at 20 s: +0.58 after a short wrong prediction (the 5 s before it is cancelled), +0.18 because
  the server before was not ready yet, +0.07 starting later, -0.09 because the ambulance had already left again.
  399 of the 441 moves are exactly equal.
- **No prediction is not another choice.** The road graph often stops predicting a few seconds before the ambulance arrives.
  Counting that for the 5 s cancel rule threw away ready preparations (3.54 instead of 2.94 s at 20 s). So: another choice
  cancels after 5 s, no prediction after 60 s (both rules are in 0020).
- "Always move" with the simulated loads (AI keeps running, 20 s preparation, 1 s switch): over 100 ms in 15 / 42 / 60 % of
  the time for an 8 / 30 / 50 ms AI. This is what LinUCB has to beat.
- Switch time 0, 1 and 2 s agreed (#97). Fixed: `check_edge_servers.py` counted one second too many per trip.

### 2026-12-29 — Task 2: simulated edge servers (`RidmalChamod`, #94)
- `src/mediedge/edge_servers.py`, values in `configs/edge_servers.json`. The loads are not stored: they are made again
  from the seed (same seed, trip, repeat and server = same loads). `scripts/sim/check_edge_servers.py` checks them and
  can save one trip to look at.
- Checked on 180 trips x 5 repeats x 11 servers: neighbour table as in 0019. Loads (5-95 % of the time) for averages of
  10 / 50 / 80 / 95 %: 0-26, 34-66, 64-97, 79-99 %. Keeping loads under 99 % lowers the 95 % average to 93 %; such a
  server is full 35 % of the time.
- Time over 100 ms on one server, before any extra delay: with an 8 ms AI 0 / 0 / 12 / 62 % for the four averages; with
  50 ms already 49 % at a 50 % average.
- 0019: three clarifications by Dilumi26 (review of #93) added, and the switch time as a proposal.

### 2026-12-29 — Plan agreed (`RidmalChamod`, #88)
- Values, choices and scoring in 0019; Dilumi26's seven changes included (fixed weights, repeatable load rule, fixed
  neighbour table, 95th percentile, frozen LinUCB, a record that updates 0017, report all values).
- One owner per phase from now on: `Dilumi26` Phase 3, `RidmalChamod` Phase 4, `samadhiniperera` Phase 5.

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
