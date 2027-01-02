# Phase 2 — Handover model (A3)

> **Done,** see the [Review](#review). Started 2026-12-22, in parallel with Phase 1. Tasks and owners agreed by `RidmalChamod` on 2026-12-22; the
> team and the supervisor can still change the plan at their next meetings. Open values are listed, not chosen
> (task 1 decides them).
>
> **Working network agreed by the supervisor on 2026-12-30:** the 800 m layout ([0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)). The results on it
> (EXP-010, EXP-011) are the main ones; the earlier 1732 m results stay for comparison.

| | |
|---|---|
| **Planned weeks** | 1–3 in the work plan (overlaps Phase 1) |
| **Start date** | 2026-12-22 |
| **Architecture version at start** | v3.2 proposed (v3.1 + 0006: agents decide, L4 algorithms are their tools) + decisions 0001, 0003–0014 (0013 Proposed) |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
For every one of the 180 trips, a **list of handovers made with the 3GPP A3 rule** (margin + time-to-trigger),
computed in Python from the traces, plus the **metrics and baselines** the decision layer (Predict / Choose / Time)
will be scored on from Phase 3 onwards.

### Architecture review
- v3.1 uses 3GPP A3 (3 dB hysteresis, 10-step time-to-trigger, [v3.md](../architecture/v3.md)). Simu5G uses its own
  rule (best SINR + SINR ÷ 10, no time-to-trigger), which gives 51 % ping-pong
  ([EXP-004](../experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)). Phase 2 adds
  A3 **offline**, on the beacon SINR of all cells already in the traces, without re-running Simu5G.
- Metrics, baselines and the handover "truth" were open at the start; answered in the design session (#63):
  [decision 0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer) and record 0015.

### Tasks
"Layout" = does this task depend on the gNB layout waiting for the supervisor (decision 0013)?

| # | Task | Priority | Owner | Done when (verification) | Layout | Issue |
|---|---|---|---|---|---|---|
| 1 | **Design session:** metrics (e.g. interruption time, wasted preparations, prediction accuracy), baselines (open question 4), what counts as a "handover" for the decision layer | P1 | Team | Decision record(s) accepted; metrics defined with formulas | No | #63 |
| 2 | **A3 replay in Python:** read the per-cell beacon SINR columns of the traces, apply A3 (margin, time-to-trigger), output the serving cell per second and the handover events per trip. Values from a config file, not in the code | P1 | `RidmalChamod` | Unit tests on small made-up traces; runs on all 180 trips | No (code) | #64 |
| 3 | **Compare A3 with Simu5G's handovers:** handovers, site changes and ping-pong per trip, for the A3 values agreed in the meeting | P1 | `Dilumi26` | New entry EXP-006 in [experiments.md](../experiments.md) | Results: yes | #65 |
| 4 | **Ground-truth labels:** per trip, the list of site changes (time, from, to, ping-pong yes/no) the Predict step and baselines are scored on | P1 | `Dilumi26` | Label file + format documented in [data.md](../data.md); checked against task 3 | Results: yes | #66 |
| 5 | **Simple baselines on the traces:** the ones agreed in task 1 that need only the traces (e.g. nearest gNB, strongest signal, A3, road graph of task 5 / EXP-005), scored with the task 1 metrics | P2 | `samadhiniperera` | One table of baseline scores (provisional) | Results: yes | #67 |
| 6 | **Layout re-run path:** one documented list of commands that rebuilds everything after a layout change (layout → Simu5G traces → road → cell map → A3 events → labels → baseline scores); check no code hard-codes cell IDs, site count or the `sinr_M01-1 … sinr_M07-3` columns | P1 | `RidmalChamod` | Commands in [data.md](../data.md); a check that the code reads the cell list from the generated cell file | **Yes** | #68 |

### Open values (to decide in this phase, with sources)
- A3 margin (hysteresis) and time-to-trigger. Reference ranges: v3 (3 dB, 10 steps); 3GPP TR 36.839 Table 5.3.2.1
  (offset −1 … 3 dB, TTT 40 … 480 ms), listed in [decision 0010](../decisions.md#0010--antenna-gain-noise-and-cell-range-expansion).
- A3 measurement: beacon SINR (in the traces) or RSRP (not in the traces now).
- Ping-pong window (the traces use 10 s) and whether short site visits are ignored.
- Which baselines and metrics (task 1).

### Depends on
- Phase 1: traces ([data.md §7](../data.md#7-ambulance-traces-simu5g)), road graph and road → cell map
  ([data.md §8](../data.md#8-road-graph-speeds-and-road--cell-map)), decisions 0013 and 0014.
- **Supervisor answers on 0013**: the layout itself, and "one edge server per site or per group of sites?" (sets
  what a migration is, so it changes tasks 1, 4 and 5).

### Risks
| Risk | What we do if it happens |
|---|---|
| Supervisor changes the gNB layout (0013) | Task 6: re-run the pipeline, then tasks 3–5; code unchanged |
| Supervisor asks for small cells / HetNet again | Trace columns change (more `sinr_*` columns); code reads them by name, so only the re-run is needed. Simu5G run time is the real cost (~70 min per trip, EXP-002) |
| Traces are 1 s, but 3GPP time-to-trigger is 40–480 ms | Time-to-trigger can only be modelled in whole seconds from these traces. Discuss at the meeting: accept 1 s steps, or export beacon SINR more often (one Simu5G re-run) |
| Results tuned to the 1732 m layout | Do not fine-tune values to these traces; final check on the 500 m network (0013 validation plan) |
| Edge-server question (per site / per group) not answered | Score per site for now; keep the site → edge server mapping in one config file |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue. Write when something is finished, blocked or learned.

### 2026-12-29 — Task 6 done: one rebuild list and baselines at 800 m (`RidmalChamod`, #68)
- [data.md §12](../data.md#12-rebuild-everything-for-another-tower-layout): every command from towers to scores.
  `make_road_speeds.py` and `make_road_cells.py` now take another layout; the 1732 m files stay the same.
- Baselines on the 800 m traces: [EXP-011](../experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces).

### 2026-12-29 — Task 6: 180 trips at 800 m simulated and checked (`RidmalChamod`, #68)
- Six Simu5G runs without errors (6 h 52 min): [EXP-010](../experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check).
- A3 3 dB / 0 s: 3.6 % ping-pong, under the 5 % limit: values and layout confirmed (0015, 0016). 441 migrations
  between 11 edge servers (2.5 per trip), 179 of them to the hospital's server.
- Traces, A3 handovers and labels in git (`*_isd800`). Next: road graph and baselines on them (#80).
- `tower_layout.py --macro-only` skips the unused hetnet file (review of PR #81).

### 2026-12-28 — Task 5: simple baselines scored (`samadhiniperera`, #67)
- B0–B4 of [0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer) on all 180 trips with the A3 answer
  key and the 0017 metrics: [EXP-009](../experiments.md#exp-009--simple-baselines-b0b4-on-the-a3-labels) (provisional).
- The road graph (B4) is the one to beat: 0 of 178 migrations missed, 36 % of its preparations wasted.
- The metrics are in `src/mediedge/preparations.py`, any predictor can use them. Cells and sites come from the files.

### 2026-12-28 — Task 4: A3 answer key made (`Dilumi26`, #66)
- `make_a3_handovers.py` with the values of [0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2)
  (3 dB / 0 s), then `make_site_labels.py --source a3`: 178 real moves (0.99 per trip), 0 ping-pong, 35 trips without
  a move, as EXP-006. `site_labels_a3.csv` is the answer key ([data.md §9](../data.md#9-site-change-labels-ground-truth));
  the road graph (B4) on it: 98.3 % right site, 0 moves missed, median lead 53 s. The 800 m labels follow with #80.

### 2026-12-28 — Decision 0015 accepted, values provisional (`Dilumi26`, PR #72)
- After #63: [0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2) Accepted. A3
  3 dB / 0 s; fallback 3 dB / 1 s if 5 % or more of the handovers are ping-pong on the 180 trips at 800 m; a
  migration is an A3 site change where the edge server also changes (0016 groups). Merged with main (0016, 0017).

### 2026-12-28 — Task 1: design session answered (team, #63)
- Truth: A3, 3 dB / 0 s, provisional until the 800 m traces are checked (record 0015, PR #72).
- Five metrics and the baselines B0–B6: [0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer). Main results: interruption time and
  wasted preparations.

### 2026-12-28 — Task 6: 800 m layout and new trips prepared (`RidmalChamod`, #68)
- Supervisor: free choice of layout, one edge server per group of sites. Choice: 800 m, 38 sites / 114 cells, 11 edge
  servers ([0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips), Proposed).
- One-trip test passed ([EXP-008](../experiments.md#exp-008--800-m-layout-one-trip-test)): 8 site changes, 3
  migrations, no ping-pong with A3.
- Peak trips now use seeds 4–6 (180 different pickups). `make_trace_runs.py` and `export_traces.py` take `--isd 800`.
- Next: the first 180 trips at 800 m, then re-run tasks 2–5 on them.

### 2026-12-28 — Decision 0015 review changes (`Dilumi26`, PR #72)
- From `RidmalChamod`'s review: edge servers removed from "not decided" (supervisor: one per group of sites, 11 at
  800 m); 0015 now re-checks the time-to-trigger as well as the margin on the new layout (800 m, 1000 m fallback),
  with 3 dB / 1 s as the fallback; EXP-006 now marks 3 dB / 0 s, matching 0015.

### 2026-12-26 — Decision 0015 proposed: A3 values and handover truth (`Dilumi26`, for #63)
- [0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2) (Proposed): A3 as the truth,
  3 dB hysteresis, 0 dB offset, time-to-trigger 0 s (alternative 1 s), ping-pong 10 s; evidence EXP-006 (0 s rows for
  2 and 3 dB added). Metrics, baselines and edge servers stay open for the design session.

### 2026-12-26 — Task 3: A3 vs Simu5G for several A3 values, EXP-006 (`Dilumi26`, #65)
- `scripts/sim/compare_a3_simu5g.py` replays A3 for 0–5 dB (time-to-trigger 1 s, also 0 s and 2 s) and compares with
  Simu5G, peak and off-peak: [EXP-006](../experiments.md#exp-006--a3-handovers-vs-simu5gs-for-several-a3-values).
- A3 ≥ 2 dB: no ping-pong, every site change a real move (178–186), about 1 per trip as with Simu5G (192); A3 moves
  about 2 s later per dB. Input for the design session (#63); provisional until the values and 0013 are decided.
- `make_site_labels.py --source a3` reads the A3 replay output (task 4, #66), with the same rules as Simu5G.

### 2026-12-24 — Task 2: A3 replay code (`RidmalChamod`, #64)
- `src/mediedge/a3.py` (A3 rule, per-neighbour time-to-trigger, flags as in the traces), `scripts/sim/make_a3_handovers.py`
  (all trips, A3 vs Simu5G totals) and `tests/test_a3.py` (16 unit tests, `python -m unittest discover tests`).
  Method and output in [data.md §10](../data.md#10-a3-handovers-replayed-on-the-traces).
- Values in `configs/a3.json` are **empty** until task 1 (#63); the script stops until they are set. Runs on all 180
  trips (~4 s) with test values; no output committed yet.
- Cell list read from the `sinr_` columns and a cell file (default: the tower file in git; `--cells` for another
  layout), not hard-coded (part of task 6, #68). Each trip starts on Simu5G's first serving cell.
- For the design session: time-to-trigger only in whole seconds; no L3 filter; ping-pong window is a config value too.

### 2026-12-24 — Task 4: site-change labels, source simu5g (`Dilumi26`, #66)
- `scripts/sim/make_site_labels.py` writes `data/processed/site_labels.csv` (402 site changes) and
  `site_labels_trips.csv` (180 trips); format in [data.md §9](../data.md#9-site-change-labels-ground-truth).
- 192 real moves (site visits under 10 s ignored), 1.07 per trip, 33 trips without one: same as EXP-004.
- One edge server per site by default; `--edge-map` groups sites. Works for any layout (`--traces`, `--tag`), for the
  other inter-site distances the supervisor asked for. Source `a3` follows when task 2 (#64) is ready.

### 2026-12-22 — Phase 2 started in parallel with Phase 1 (`RidmalChamod`)
- Started while Phase 1's working network (decision 0013) waits for the supervisor. Work uses the current traces;
  results are provisional until 0013 is accepted (task 6 re-runs them if the layout changes).
- Owners: task 1 team · tasks 2, 6 `RidmalChamod` · tasks 3, 4 `Dilumi26` · task 5 `samadhiniperera`.
- GitHub: milestone "Phase 2 — Handover model (A3)", label `phase-2`, issues #63–#68 (one per task).
- Next: task 1 design session (#63).

### 2026-12-22 — Draft plan
- Draft written by `RidmalChamod` while Phase 1 (decision 0013) waits for the supervisor.

---

## Review

Draft by `RidmalChamod` on 2027-01-02 (#117), to be agreed by the team in the review of this PR.

| | |
|---|---|
| **End date** | 2026-12-29 (last task); supervisor agreed with the 800 m layout 2026-12-30; review 2027-01-02 |
| **Architecture version at end** | v3.2 proposed + decisions 0001, 0003–0017 (0015–0017 from this phase) |

### Done
| Task | Result / evidence (link) |
|---|---|
| 1 Design session | Handover truth in [0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2); five metrics and the baselines B0–B6 in [0017](../decisions.md#0017--metrics-and-baselines-for-the-decision-layer) (#63) |
| 2 A3 replay | `a3.py` applies the 3GPP A3 rule to the traces, without running Simu5G again ([data.md §10](../data.md#10-a3-handovers-replayed-on-the-traces), #64) |
| 3 A3 against Simu5G | From 2 dB on, A3 has no ping-pong at 1732 m and makes the same real moves ([EXP-006](../experiments.md#exp-006--a3-handovers-vs-simu5gs-for-several-a3-values), #65) |
| 4 Answer key | List of real site changes per trip, for every layout ([data.md §9](../data.md#9-site-change-labels-ground-truth), #66) |
| 5 Simple baselines | B0–B4 scored with the 0017 metrics ([EXP-009](../experiments.md#exp-009--simple-baselines-b0b4-on-the-a3-labels), #67) |
| 6 Re-run path | One list of commands from towers to scores ([data.md §12](../data.md#12-rebuild-everything-for-another-tower-layout)), used for the 180 trips at 800 m ([EXP-010](../experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check), [EXP-011](../experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces), #68) |

Main result, A3 with 3 dB / 0 s:

| | 1732 m | **800 m (main)** |
|---|---|---|
| Sites / edge servers | 7 / 7 (one per site) | 38 / 11 (one per group of sites) |
| Migrations | 178 (0.99 per trip) | **441 (2.45 per trip)** |
| Trips without a migration | 35 of 180 | 1 of 180 |
| Ping-pong handovers | 0 % | 3.6 % (limit 5 %) |

### Not done
| Task | Why | Moved to |
|---|---|---|
| Trips batch 2 of 0016 (180 more) | Batch 1 gave enough migrations; the trips with detours and hospital changes tell us more ([#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111)) | Skipped for now |
| EXP-006 again for all A3 values at 800 m | EXP-010 checked 2 and 3 dB with 0 and 1 s, which was enough to confirm the choice | Not planned |
| Time-to-trigger of 40–480 ms, as in 3GPP | The traces have one row per second | Limit for the thesis |

### What we learned
- **The handover rule matters.** With Simu5G's own rule 51 % (1732 m) and 25 % (800 m) of the handovers were ping-pong; with A3
  0 % and 3.6 % (EXP-006, EXP-010).
- **Fix the limit before the run.** The 5 % ping-pong limit was set before the 800 m simulation, so the result could not change it.
- **The road graph (B4) is a strong simple method:** it missed 1.1 % of the migrations at 800 m, but wasted 32.9 % of its
  preparations.
- **Look at where the errors come from.** 91 % of that waste was the edge server the ambulance had just left. This led to
  the simple rule B4b in Phase 3.
- **A documented re-run path pays off.** The layout changed during the phase, and the same commands rebuilt everything.

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| One edge server serves a group of sites, so a migration is a change of edge server, not of tower | [0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips) | None: a value of the simulated world |
| Handovers follow the 3GPP A3 rule (3 dB / 0 s; v3: 3 dB / 10 steps) | [0015](../decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2) | None |

### Input for the thesis
- EXP-006: A3 against Simu5G's rule, with the ping-pong numbers.
- The table above: why the layout was changed from 1732 m to 800 m.
- EXP-011: why the road graph wastes a third of its preparations.
- Limits: 179 of the 441 migrations go to the hospital's own server and are easy to predict; six of the 11 edge servers get 8 or
  fewer migrations. The layout is synthetic.
