# Phase 3 — HMM build + validate (Predict step)

> **Done** 2026-12-30; end review 2027-01-01 (#117, led by `Dilumi26`). Plan and owners agreed by the team (PR #73); HMM
> design choices in [0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor) (PR #90). Since
> 2026-12-29 `Dilumi26` owned all open tasks of this phase.
>
> **Results are at 800 m** (38 sites, 11 edge servers, [0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)),
> with the 1732 m layout (7 sites) as a second set, in [EXP-007](../experiments.md#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts).
> They are provisional like all simulation results: synthetic layout, test values for the preparation time. Summary in
> the [Review](#review).

| | |
|---|---|
| **Planned weeks** | 2–5 in the work plan (overlaps Phase 2) |
| **Start date** | 2026-12-28 |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0017 (0013 replaced by 0016, Proposed) |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
An **L4 prediction tool for the Network Agent**: every second of a trip, the probability of each tower site the
ambulance moves to next, and when (e.g. "next site M04, 0.82, in about 35 s"). In v3.2 the agents decide the
preparation and use L4 as tools ([decision 0006](../decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip));
the PREPARE / STANDBY tiers are the **safe fallback plan**, used when the agents' plan fails the safety check or they
do not answer in time. The tool is scored on the A3 site-change labels (Phase 2) with a scoring tool that any
predictor can use, and compared with the road graph (EXP-005) and simple baselines.

### Architecture review
- v3.2 ([architecture.md](../architecture/architecture.md), from decision 0006): the L5 agents decide the preparation
  on every trip; L4 gives them the numbers (HMM, ETA / road graph, LinUCB, trigger) and the fallback plan. The HMM is
  the Network Agent's tool. So Phase 3 builds and validates the **tool**; how the agents use it is a later phase
  (LLM agents). The tool's output must be easy for an agent to read: next site, probability, time.
- v3 ([v3.md](../architecture/v3.md), L4 item 1): "Probabilistic HMM route planner: states = gNBs, observations =
  RSRP; Network Agent updates every 500 ms. Tiers: P ≥ 0.60 PREPARE, 0.20–0.60 STANDBY, < 0.20 monitor." Item 2:
  "gNB coverage analyser: entry, exit and dwell time per gNB; filter if dwell < max(prep_time + margin + 5, 15)."
- What our data allows (to discuss; the answers become a decision record):
  - **States:** tower **sites** (where the edge servers sit, [data.md §9](../data.md#9-site-change-labels-ground-truth))
    or cells (21 at 1732 m, 114 at 800 m). Sites match what is scored; cells keep more detail.
  - **Observations:** beacon **SINR** of every cell, not RSRP (RSRP is not in the traces, [data.md §7](../data.md#7-ambulance-traces-simu5g)).
  - **Update rate:** 1 s (the trace step), not 500 ms.
  - **Road graph as prior:** the route and the road → site map ([data.md §8](../data.md#8-road-graph-speeds-and-road--cell-map))
    already see 94 % of site changes 60 s ahead (EXP-005). The HMM should combine it with the live signals, not
    replace it.
- **Edge servers:** the supervisor wants one edge server per **group of sites** (11 groups at 800 m), not one per
  site. Only an edge change needs a migration, so tasks 2 and 5b score both the next site and the next edge server.
  The label script already supports a site → edge map (`--edge-map`, [data.md §9](../data.md#9-site-change-labels-ground-truth)).
- With 7 sites (1732 m) the next site is easy to guess; the 800 m layout (38 sites) is the real test (see Risks).

### Tasks
"Values" = does the result depend on values still open (the 800 m traces, 0016; the A3 re-check on them, 0015)?

| # | Task | Priority | Owner | Done when (verification) | Values | Issue |
|---|---|---|---|---|---|---|
| 1 | **Phase 3 meeting:** agree this plan, owners and the open HMM choices below | P1 | Team | Plan agreed; decision record for the HMM design choices | No | [#74](https://github.com/RidmalChamod/MediEdge-AI/issues/74) |
| 2 | **Scoring tool for next-site predictors:** one module that scores any predictor (per second: predicted next site, probability, time) against the site-change labels (done, PR #82; follow-up: the 0017 metrics, interruption time, wasted preparations and accuracy per migration, with the preparation rule of PR #83), at two levels: the **next site** and the **next edge server** (migrations); right site / edge, how early, false alarms, missed moves; a split helper that **holds out whole seeds** (every traffic level of a seed together; any number of seeds). Needed first: tasks 3, 4 and 5 use it | P1 | `Dilumi26` | Unit tests on small made-up trips, including a site change inside one edge group (no migration); scores the road graph close to EXP-005 (94 % seen within 60 s, 96 % right site) | Results: yes | [#75](https://github.com/RidmalChamod/MediEdge-AI/issues/75) |
| 3 | **HMM:** states = sites (or cells, task 1); transition probabilities learned from the training trips; emissions from the cell SINR; road graph as prior; forward filter every second; output for the Network Agent: next site, probability and time, plus the PREPARE / STANDBY tier for the fallback plan; same handover source as the labels (A3) | P1 | `Dilumi26` | Unit tests; runs on all trips; values from a config file, not in the code | Results: yes | [#76](https://github.com/RidmalChamod/MediEdge-AI/issues/76) |
| 4 | **Coverage analyser:** entry, exit and dwell time per site **and per edge server** along the route; skip sites the ambulance only passes briefly (v3 rule, prep time from decision 0007 when measured) | P2 | `Dilumi26` | Dwell table per trip, per site and per edge server; checked against the labels (real moves) | Results: yes | [#77](https://github.com/RidmalChamod/MediEdge-AI/issues/77) |
| 5a | **Simple baseline predictors** ([0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer) B0–B4): A3 only, nearest tower, strongest signal, A3 trend (the neighbour closest to the A3 margin), road graph (`predict_road_graph.py`); same output format as the HMM so the scoring tool reads them. Continues Phase 2 task 5 (#67) | P1 | `samadhiniperera` | Each baseline runs on all trips and is scored with task 2 | Results: yes | [#78](https://github.com/RidmalChamod/MediEdge-AI/issues/78) |
| 5b | **Validation, EXP-007:** hold out whole seeds (k-fold over seeds; a held-out seed is held out for every traffic level, because peak and off-peak currently share seeds and routes); HMM vs road graph vs the baselines of 5a, for the next site and the next edge server; peak and off-peak; PREPARE / STANDBY counts; the 0017 metrics, with migrations to `E-H` also reported separately | P1 | `Dilumi26` | EXP-007 in [experiments.md](../experiments.md), marked provisional | Results: yes | [#79](https://github.com/RidmalChamod/MediEdge-AI/issues/79) |
| 6 | **Re-run on the denser layouts:** tasks 2–5 on the new traces (800 m, 38 sites / 114 cells, 11 edge groups; 1000 m if 800 m fails) when they exist | P1 | `Dilumi26` (traces and baselines at 800 m done by `RidmalChamod`) | EXP-007 extended with one row set per layout; no code change needed | Needs new traces | [#80](https://github.com/RidmalChamod/MediEdge-AI/issues/80) |

Agreed split: `Dilumi26` tasks 2, 3 and 5b · `RidmalChamod` task 6 and the 800 m simulations · `samadhiniperera`
tasks 4 and 5a · task 1 the whole team. The swap option was used: `Dilumi26` takes the HMM (task 3) because
`RidmalChamod` runs the new simulations.
**Changed 2026-12-29** (one owner per phase): `Dilumi26` also takes task 4 and the rest of task 6.
Order: task 2 first (everyone scores with it), then 3, 4 and 5a in parallel, then 5b; task 6 when the traces exist.

### Open values (to decide in this phase, with sources)
Decided since the draft: A3 values 3 dB / 0 s (0015), metrics and baselines (0017), layout and edge groups (0016:
`data/processed/edge_groups_isd800.csv`, 11 edge servers, hospital alone = `E-H`). The list below is decided in
[0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor); kept here as the questions we started with.

- HMM states: sites or cells.
- Observations: SINR of all cells, of the strongest few, or differences to the serving cell.
- How much weight the road graph prior gets.
- Tier thresholds for the fallback plan: v3 uses 0.60 (PREPARE) and 0.20 (STANDBY).
- Prediction horizon: EXP-005 uses 60 s.
- Number of seeds and trips: not fixed. At 800 m, peak uses its own seeds (4–6) and a second batch may follow
  (0016). The code must not assume a count.
- Minimum dwell time for the coverage analyser: v3 uses max(prep_time + margin + 5, 15) s.

### Depends on
- Phase 1: traces ([data.md §7](../data.md#7-ambulance-traces-simu5g)), road graph and road → cell map
  ([data.md §8](../data.md#8-road-graph-speeds-and-road--cell-map), EXP-005).
- Phase 2: A3 site-change labels ([data.md §9](../data.md#9-site-change-labels-ground-truth), `--source a3`), A3
  values ([0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2), values provisional),
  metrics and baselines ([0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer)).
- New simulations for the denser layouts (`RidmalChamod`).
- Decision 0007 (Docker timings) for the preparation time in task 4.

### Risks
| Risk | What we do if it happens |
|---|---|
| The 1732 m traces (7 sites) make prediction too easy; the HMM looks perfect | Report it as a limitation; the real test is task 6 on 800 m (38 sites) |
| The HMM is no better than the road graph | Still a result: report it; the HMM can be kept for trips that leave the usual route |
| A3 values change after the 800 m check (5 % ping-pong rule, 0015) | Re-run tasks 2–5 (seconds to minutes); the code reads values from config files |
| New traces are late | Develop and test on the 1732 m traces; run task 6 when they arrive |
| 1 s traces, v3 updates every 500 ms | Use 1 s; state it in the thesis |
| Overfitting to the training trips | Always score on seeds the model did not learn from |
| Same route in training and test (peak and off-peak share seeds at 1732 m) | Hold out whole seeds, every traffic level together |
| 800 m does not work in Simu5G | Use the 1000 m fallback; the code reads sites, cells and edge groups from files |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue. Write when something is finished, blocked or learned.

### 2026-12-30 — Tasks 5b and 6 done: EXP-007, HMM vs B0–B4b on both layouts (`Dilumi26`, #79, #80)
- [EXP-007](../experiments.md#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts) (provisional): whole seeds
  held out, road speeds now held out too (`predict_hmm.py --holdout-speeds`; no change in the results).
- New baseline **B4b** (`scripts/sim/predict_b4b.py`, 0018): B4 without the edge server left at most w s ago; w = 10 s
  (800 m) and 7 s (1732 m), picked on the training seeds.
- 800 m: HMM 4.4 % wasted, 2.61 s interruption (20 s); B4b 5.0 %, 2.98 s; about equal (bootstrap). 1732 m: B4b
  slightly better (9.2 % vs 13.7 % wasted). With a wrong route the HMM wastes 21.9 % instead of 48.3 % (road graph)
  or 36.0 % (B4b).
- PREPARE / STANDBY counts and false alarms are in EXP-007. PREPARE seconds without a time are rarely followed by a
  move within 60 s: input for Phase 5 (0020).
- All Phase 3 tasks are now done; the Review below is for the end-of-phase meeting.

### 2026-12-29 — Task 4 done: forecast of the next edge server and the stay there (`Dilumi26`, #77, for #88)
- New columns in the HMM and road graph predictions for Phase 4: next edge server, `pred_edge_prob`, `stay_s`,
  `after_edge` ([data.md §11](../data.md#phase-4-columns-next-edge-server-and-the-stay-there-77-88)); forecasts only,
  checked against the real stays of §13. Phase 3 scores unchanged.
- 800 m: stay error median 5 s, 71 % within 10 s, `after_edge` right 96 %. The road graph names the next server more
  often (96 %) than the HMM's summed probabilities (93 %). Short stays are not forecast.

### 2026-12-29 — Task 4: coverage analyser (`Dilumi26`, #77)
- Entry, exit and dwell per site and per edge server for every trip, both layouts
  ([data.md §13](../data.md#13-coverage-stays-per-site-and-edge-server)); matches the answer key move for move.
- 800 m: edge stays between two moves last 57 s (median); 3.1 % are under 15 s (v3 minimum while the preparation time
  is not measured), but 36.6 % would be too short for a 30 s preparation. So the Docker timing (0007) decides how
  often skipping or staying on the old server matters (Phase 4, #88).
- The real stays above are for checking and scoring only; the forecasts came in the entry above.

### 2026-12-29 — Task 3: HMM built and tested; HMM choices proposed (`Dilumi26`, #76, for #74)
- HMM next-site predictor ([data.md §11](../data.md#hmm-next-site-predictor)): predicts the next site only; the edge
  server comes from the fixed map (LinUCB, Phase 4). Values in `configs/hmm.json`, tuned on the training seeds.
- 800 m, held-out seeds: HMM 4.4 % wasted, 97.5 % accuracy, 2.66 s interruption (20 s); road graph (B4) 33.0 %,
  98.6 %, 2.23 s. Less waste, a little more interruption. About equal to B4b (B4 + no quick return, tuned on the
  training seeds: 5.0 %, 2.89 s); the HMM's clear gains are a wrong route and the probability.
- Checks: without the road graph it is late like B1–B3 (the early warning comes from the road graph); with the road
  graph wrong on 30 % of the stays it beats the road graph alone on every metric; probabilities roughly trustworthy.
  Signals of the 5 strongest sites (#74) tested: worse with the road graph, so all sites are kept.
- The gain is small on our data, mainly because every trip follows the shortest route the road graph assumes.
  Suggested for the new simulations: some trips off that route.
- Design choices and results: [0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor), accepted by
  the team in the review of PR #90 (closes #74). Next: EXP-007 (#79) with B4b.

### 2026-12-29 — Task 6, first part: baselines at 800 m (`RidmalChamod`, #80)
- [EXP-011](../experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces): road graph (B4) right next edge server
  97.5 %, 1.1 % missed, 32.9 % wasted. 91 % of that waste is the edge server the ambulance has just left.
- For #74: decide if "B4 + no quick return" becomes a baseline; the HMM should beat that, not only plain B4.
- Still to do in #80: the HMM (#76) and the dwell times (#77) at 800 m.

### 2026-12-29 — 800 m traces and labels ready (`RidmalChamod`, for #80)
- `traces_isd800/`, `a3_isd800/` and `site_labels_isd800_a3.csv`: 180 trips, 441 migrations; A3 values and layout
  confirmed ([EXP-010](../experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check)). New work can use them now.

### 2026-12-28 — Task 5a: baselines B0–B4 (`samadhiniperera`, #78, with Phase 2 task 5 #67)
- `predict_baselines.py` (B0–B3) and `score_baselines.py` (one table, also for other predictors with `--pred`); results in
  [EXP-009](../experiments.md#exp-009--simple-baselines-b0b4-on-the-a3-labels), how to run in
  [data.md §11](../data.md#11-next-site-predictions-and-scores).
- For the HMM (#76): most of B4's wasted preparations come from predictions of 5 s or less.
- The 0017 metrics (planned as a follow-up of task 2) are in `src/mediedge/preparations.py`.
- B3 is built on the signal trend, because the tower closest to the margin at one second is the same as B2: to confirm in
  the review.

### 2026-12-28 — Plan agreed, phase started (PR #73)
- Team agreed the plan; HMM (task 3, #76) moved to `Dilumi26`, `RidmalChamod` keeps task 6 and the 800 m simulations.
- A3 values, metrics, baselines, layout and edge groups decided (0015, 0016, 0017); task 4 also gives dwell time per
  edge server; task 2 done (PR #82).

### 2026-12-28 — Review changes (PR #73, `RidmalChamod`)
- Layout 800 m (38 sites / 114 cells, 1000 m fallback); tasks 2 and 5b also score the next edge server (11 edge
  groups); split holds out whole seeds, number of seeds and trips not fixed; the 2 / 3 swap goes to the meeting.
  Issues #75, #79 and #80 updated to match (`Dilumi26`).

### 2026-12-28 — Issues and v3.2 wording
- Issues #74–#80 created in the Phase 3 milestone and assigned to the proposed owners (`Dilumi26`).
- Goal and HMM task reworded for architecture v3.2 (decision 0006): the HMM is the Network Agent's tool; the
  PREPARE / STANDBY tiers are the fallback plan. `RidmalChamod` is now simulating the 800 m layout.

### 2026-12-28 — Draft plan
- Draft written by `Dilumi26` while Phase 2 waits for the design session (#63) and `RidmalChamod` re-runs the
  simulations for the denser layouts; to be agreed at the team meeting.

---

## Review

Written by `Dilumi26` on 2027-01-01 (#117), to be agreed by the team in the review of this PR.

| | |
|---|---|
| **End date** | 2026-12-30 (last task); review 2027-01-01 |
| **Architecture version at end** | v3.2 proposed + decisions 0001, 0003–0018 (0018 from this phase) |

### Done
| Task | Result / evidence (link) |
|---|---|
| 1 Phase 3 meeting | Plan and owners agreed (PR #73); HMM design choices in [0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor), accepted in PR #90 (#74) |
| 2 Scoring tool | One tool scores any predictor for the next site and the next edge server, with the 0017 metrics; gives EXP-005's 94.3 % seen and 95.9 % right for the road graph (#75) |
| 3 HMM | Next-site predictor with the road graph as prior and the SINR of all cells; values in `configs/hmm.json`, tuned on the training seeds ([data.md §11](../data.md#hmm-next-site-predictor), #76) |
| 4 Coverage analyser | Entry, exit and stay per site and per edge server; forecast of the next edge server and the stay there for Phase 4 ([data.md §13](../data.md#13-coverage-stays-per-site-and-edge-server), #77) |
| 5a Baselines B0–B4 | Same output format as the HMM, scored with task 2 ([EXP-009](../experiments.md#exp-009--simple-baselines-b0b4-on-the-a3-labels), #78) |
| 5b EXP-007 | HMM vs B0–B4b with whole seeds and road speeds held out, both layouts ([EXP-007](../experiments.md#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts), #79) |
| 6 Re-run at 800 m | Traces, labels and baselines by `RidmalChamod` ([EXP-010](../experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check), [EXP-011](../experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces)); HMM and coverage at 800 m in EXP-007 (#80) |

Main result, 800 m, 20 s preparation, held-out seeds (EXP-007):

| Predictor | Wasted preparations | Missed moves | Interruption per trip |
|---|---|---|---|
| Road graph (B4) | 32.9 % | 1.1 % | 2.19 s |
| B4b (B4 without the server just left) | 5.0 % | 1.1 % | 2.98 s |
| **HMM** | **4.4 %** | 2.3 % | 2.61 s |

HMM − B4b: −0.38 s interruption (95 %: −0.83 to +0.06), so about equal. With a wrong route the HMM wastes 21.9 %, the road
graph 48.3 % and B4b 36.0 %.

### Not done
| Task | Why | Moved to |
|---|---|---|
| HMM on trips that leave the planned route | All 180 trips follow the shortest route, which suits the road graph | Phase 4 task 10 ([#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111)) |
| Real preparation time for the coverage analyser (v3 minimum stay) | Not measured yet (0007) | Phase 4 task 8 ([#109](https://github.com/RidmalChamod/MediEdge-AI/issues/109)) |

### What we learned
- **The road graph is hard to beat when every trip follows the planned route.** It sees 94 % of the moves 60 s ahead (1732 m,
  EXP-005). The HMM's gain is small on these trips; its clear gains are a wrong route (22 % instead of 48 % wasted) and a
  probability. Phase 4 found the same: choosing the edge server with the HMM's predictions cost about the same as with the
  road graph's on the normal trips ([EXP-014](../experiments.md#exp-014--linucb-and-b6-with-the-hmms-predictions)).
- **Most waste of the road graph is one simple mistake:** 91 % is the edge server the ambulance has just left (EXP-011).
  A tuned simple rule (B4b) fixes most of it. So every method is compared with a tuned simple rule, not only a plain one.
- **7 sites (1732 m) made prediction too easy.** The denser 800 m layout was the real test, as the Risks table expected.
- **No leaks between training and test:** hold out whole seeds (every traffic level together) and the road speeds too.
- **A time matters as much as the next site:** a PREPARE with a time ≤ 60 s was followed by a move within 60 s 96.0 % of the
  time, without a time only 11.3 %. Phase 5 only prepares with a time (0020).
- **Many stays are short:** 36.6 % of the edge stays at 800 m are too short for a 30 s preparation. This is why Phase 4
  can also stay on the old server (0019).
- **A shared scoring tool first** (task 2) let all three members score their work the same way from day one.

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| HMM details differ from v3 L4 item 1: states are sites (not gNBs), observations are the SINR of all cells (not RSRP, which is not in the traces), update every 1 s (not 500 ms) | [0018](../decisions.md#0018--hmm-design-choices-for-the-next-site-predictor) | None: details inside the L4 HMM tool; v3.2 stays proposed |
| New baseline B4b (road graph without the server just left) | 0018 | None |

### Input for the thesis
- EXP-007: the table above, the wrong-route test and the bootstrap intervals; both layouts, to show why the layout matters.
- The road graph's waste: 91 % is the server just left, and how B4b removes it.
- The stay distribution at 800 m (data.md §13), as the reason for staying on the old server in Phase 4.
- The HMM design (0018): road graph as prior, SINR as observation, values tuned on held-out seeds.
- Limit: all 180 trips follow the planned route; the detour trips (#111) test the HMM where it should help most.
