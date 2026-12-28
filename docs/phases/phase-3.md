# Phase 3 — HMM build + validate (Predict step)

> **DRAFT** (written 2026-12-28 by `Dilumi26`). Goal, tasks and owners are proposals for the team meeting. Nothing
> here is decided until the team agrees; open values are listed, not chosen.
>
> **Runs in parallel with the end of Phase 2 and the new simulations.** The A3 values (decision 0015) and the metrics
> (#63) are not decided yet, and `RidmalChamod` is re-running the simulations for the denser layouts the supervisor
> asked for: the working layout is now **800 m** (38 sites / 114 cells, one at the hospital), with 1000 m as the
> fallback. Phase 3 code is built on the current 1732 m traces (7 sites) with the proposed A3 values (3 dB / 0 s);
> results are **provisional** and are re-run when the values or the traces change. The code stays.

| | |
|---|---|
| **Planned weeks** | 2–5 in the work plan (overlaps Phase 2) |
| **Start date** | after the team meeting that agrees this plan |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0014 (0013 Proposed), 0015 Proposed |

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

### Tasks (draft)
"Values" = does the result depend on values still open (A3 values 0015, metrics #63, the gNB layout 0013)?

| # | Task | Priority | Owner | Done when (verification) | Values | Issue |
|---|---|---|---|---|---|---|
| 1 | **Phase 3 meeting:** agree this plan, owners and the open HMM choices below | P1 | Team | Plan agreed; decision record for the HMM design choices | No | [#74](https://github.com/RidmalChamod/MediEdge-AI/issues/74) |
| 2 | **Scoring tool for next-site predictors:** one module that scores any predictor (per second: predicted next site, probability, time) against the site-change labels, at two levels: the **next site** and the **next edge server** (migrations); right site / edge, how early, false alarms, missed moves; a split helper that **holds out whole seeds** (every traffic level of a seed together; any number of seeds). Needed first: tasks 3, 4 and 5 use it | P1 | `Dilumi26` (proposed) | Unit tests on small made-up trips, including a site change inside one edge group (no migration); scores the road graph close to EXP-005 (94 % seen within 60 s, 96 % right site) | Results: yes | [#75](https://github.com/RidmalChamod/MediEdge-AI/issues/75) |
| 3 | **HMM:** states = sites (or cells, task 1); transition probabilities learned from the training trips; emissions from the cell SINR; road graph as prior; forward filter every second; output for the Network Agent: next site, probability and time, plus the PREPARE / STANDBY tier for the fallback plan | P1 | `RidmalChamod` (proposed) | Unit tests; runs on all trips; values from a config file, not in the code | Results: yes | [#76](https://github.com/RidmalChamod/MediEdge-AI/issues/76) |
| 4 | **Coverage analyser:** entry, exit and dwell time per site along the route; skip sites the ambulance only passes briefly (v3 rule, prep time from decision 0007 when measured) | P2 | `samadhiniperera` (proposed) | Dwell table per trip; checked against the labels (real moves) | Results: yes | [#77](https://github.com/RidmalChamod/MediEdge-AI/issues/77) |
| 5a | **Simple baseline predictors:** strongest signal now, A3 trend (the neighbour closest to the A3 margin), road graph only; same output format as the HMM so the scoring tool reads them. Continues Phase 2 task 5 (#67) | P1 | `samadhiniperera` (proposed) | Each baseline runs on all trips and is scored with task 2 | Results: yes | [#78](https://github.com/RidmalChamod/MediEdge-AI/issues/78) |
| 5b | **Validation, EXP-007:** hold out whole seeds (k-fold over seeds; a held-out seed is held out for every traffic level, because peak and off-peak currently share seeds and routes); HMM vs road graph vs the baselines of 5a, for the next site and the next edge server; peak and off-peak; PREPARE / STANDBY counts | P1 | `Dilumi26` (proposed) | EXP-007 in [experiments.md](../experiments.md), marked provisional | Results: yes | [#79](https://github.com/RidmalChamod/MediEdge-AI/issues/79) |
| 6 | **Re-run on the denser layouts:** tasks 2–5 on the new traces (800 m, 38 sites / 114 cells, 11 edge groups; 1000 m if 800 m fails) when they exist | P1 | `RidmalChamod` (proposed; makes the new traces) | EXP-007 extended with one row set per layout; no code change needed | Needs new traces | [#80](https://github.com/RidmalChamod/MediEdge-AI/issues/80) |

Proposed split: `RidmalChamod` tasks 3 and 6 · `Dilumi26` tasks 2 and 5b · `samadhiniperera` tasks 4 and 5a · task 1 the
whole team. If tasks 3 + 6 are too much next to the new simulations, `Dilumi26` takes task 3 and `RidmalChamod` task 2: **to
decide at the meeting** (task 1).
Order: task 2 first (everyone scores with it), then 3, 4 and 5a in parallel, then 5b; task 6 when the traces exist.

### Open values (to decide in this phase, with sources)
- HMM states: sites or cells.
- Observations: SINR of all cells, of the strongest few, or differences to the serving cell.
- How much weight the road graph prior gets.
- Tier thresholds for the fallback plan: v3 uses 0.60 (PREPARE) and 0.20 (STANDBY).
- Prediction horizon: EXP-005 uses 60 s.
- Site → edge group map (11 groups at 800 m): from `RidmalChamod` / the supervisor.
- Number of seeds and trips: not fixed. Peak and off-peak share seeds now (90 distinct routes in 180 trips);
  `RidmalChamod` plans own seeds for peak (4–6) and more trips. The code must not assume a count.
- Minimum dwell time for the coverage analyser: v3 uses max(prep_time + margin + 5, 15) s.

### Depends on
- Phase 1: traces ([data.md §7](../data.md#7-ambulance-traces-simu5g)), road graph and road → cell map
  ([data.md §8](../data.md#8-road-graph-speeds-and-road--cell-map), EXP-005).
- Phase 2: A3 site-change labels ([data.md §9](../data.md#9-site-change-labels-ground-truth), `--source a3`), A3
  values ([decision 0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2), Proposed),
  metrics and baselines (design session #63).
- New simulations for the denser layouts (`RidmalChamod`).
- Decision 0007 (Docker timings) for the preparation time in task 4.

### Risks
| Risk | What we do if it happens |
|---|---|
| The 1732 m traces (7 sites) make prediction too easy; the HMM looks perfect | Report it as a limitation; the real test is task 6 on 800 m (38 sites) |
| The HMM is no better than the road graph | Still a result: report it; the HMM can be kept for trips that leave the usual route |
| A3 values or metrics change after #63 | Re-run tasks 2–5 (seconds to minutes); the code reads values from config files |
| New traces are late | Develop and test on the 1732 m traces; run task 6 when they arrive |
| 1 s traces, v3 updates every 500 ms | Use 1 s; state it in the thesis |
| Overfitting to the training trips | Always score on seeds the model did not learn from |
| Same route in training and test (peak and off-peak share seeds) | Hold out whole seeds, every traffic level together |
| 800 m does not work in Simu5G | Use the 1000 m fallback; the code reads sites, cells and edge groups from files |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue. Write when something is finished, blocked or learned.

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
