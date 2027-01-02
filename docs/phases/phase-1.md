# Phase 1 — Road graph & simulator: the Colombo simulation map

> **Done,** see the [Review](#review). Plan drafted 2026-11-29 by `RidmalChamod`; owners agreed 2026-12-08. Tasks 1–5 done (see the
> [Log](#log)). The supervisor agreed with the working network on 2026-12-30: 800 m layout ([0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)) with the
> radio values of 0013.

| | |
|---|---|
| **Planned weeks** | ~2 (work plan: weeks 0–2) |
| **Start date** | 2026-12-08 (owners agreed) |
| **Architecture version at start** | v3.1 + decisions 0001, 0003–0005 |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
A working **Colombo simulation map**: SUMO drives ambulances from patient locations to the National Hospital (Gate 1)
inside the study area, Simu5G gives each ambulance a 5G connection over the planned tower layout, and every trip
produces a **per-second trace** that the Python decision engine can read.

### Architecture review
Built on the Phase 0 decisions:
[0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators) (hybrid: traces first, via Veins),
[0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) (study area),
[0004](../decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population) (HetNet layout),
[0005](../decisions.md#0005--radio-model-and-parameters) (radio model).
To discuss at the meeting: do these decisions make a new architecture version (v3.2)?

### Tasks (draft)
| # | Task | Priority | Owner | Done when (verification) | Issue |
|---|---|---|---|---|---|
| 1 | **Tower layout script:** macro hex grid (UMa, 500 m) + small cells in high-population zones (WorldPop) + optional 4G-only sites; every cell gets an ID | P1 | `Dilumi26` | Site list (ID, position, type, height, power) + map image; uniform-grid baseline too | #40 |
| 2 | **Simu5G Colombo scenario:** network with the gNBs from task 1, `omnetpp.ini` with the decision-0005 values, Veins manager on the Colombo SUMO network (based on `nr/cars`) | P1 | `RidmalChamod` | One car drives through the scenario with 5G; SINR levels checked (EXP-002) | #41 |
| 3 | **Ambulance trips:** pickup points (patient homes, e.g. sampled from WorldPop) → Gate 1, with background traffic; SUMO ambulance type | P1 | `Dilumi26` | N trips generated and driven in SUMO without stuck vehicles | #42 |
| 4 | **Trace export:** per trip and seed, one row per second: time, position, road, speed, serving cell, RSRP/SINR of nearby cells, handover events, delay | P1 | `RidmalChamod` | CSV traces readable by Python; format documented | #43 |
| 5 | **Road graph for the decision engine:** SUMO's network via `sumolib` (decision 0014; was: OSMnx graph matched to SUMO road IDs), travel times and road → cell map from the traces | P2 | `RidmalChamod` | Route from any pickup point to Gate 1 computed in Python and in SUMO, same road sequence; ETA and next-tower check (EXP-005) | #44 |
| 6 | **Phase 0 leftovers:** E1–E6, Q5, PR reviews #20–#30 | P1 | `Dilumi26` ✅ done 2026-12-08; `samadhiniperera` (joined 2026-12-08) | All merged; issues #5–#19 closed | #5–#19 |

### Open values (to decide in this phase, with sources)
- Small cells: population threshold and number; share of 4G-only sites; sectors per site.
- Number of trips and seeds; background traffic level; time of day.
- Ambulance behaviour: SUMO "bluelight" device (other cars give way) or not.
- Which Simu5G statistics go into the trace, and the trace interval.

### Depends on
Phase 0: tools, Colombo road network, Gate 1, decisions 0001/0003/0004/0005, Simu5G #316 patch.

### Risks
| Risk | What we do if it happens |
|---|---|
| Simu5G too slow with ~80 sites × 3 sectors | Simulate only sites near each route; shorter trips; fewer seeds first |
| Veins problems on the Colombo map | Fallback from decision 0001: SUMO trajectory → BonnMotion trace file |
| Simu5G release changes the #316 code | Keep v1.8.1 + patch for the whole project unless the team decides to upgrade |
| Teammates not set up yet | Phase 0 catch-up first (task 6); the leads help |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue.

### 2026-12-20 — Task 5: road graph, ETA and next tower (`RidmalChamod`, #44)
- [Decision 0014](../decisions.md#0014--road-graph-for-the-decision-engine-sumos-network-via-sumolib) accepted by the team: SUMO's network via `sumolib` instead of OSMnx matching.
- `src/mediedge/road_graph.py`: route, ETA, roads ahead, `cell_of()`, `next_site_change()`; `make_road_speeds.py` and `make_road_cells.py` build `road_speeds.csv` and `road_cells.csv` from the traces ([data.md §8](../data.md#8-road-graph-speeds-and-road--cell-map)).
- [EXP-005](../experiments.md#exp-005--task-5-road-graph-route-eta-and-next-tower): route right on 180/180 trips; ETA error 5.6 s median; next site change seen ~1 min ahead in 94 %, right site 96 %, ±2.1 s.
- Next: Phase 2 design session (metric, baselines, plan).

### 2026-12-20 — Task 4: traces for all 180 trips (`RidmalChamod`, #43)
- Network: [decision 0013](../decisions.md#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set) (macro only, 1732 m, 5G-LENA urban set; Proposed, waiting for the supervisor), [EXP-003](../experiments.md#exp-003--paper1732-macro-only-1732-m-grid-run-time-and-handovers): 5× faster.
- Simu5G patch 2e records every cell's beacon SINR ([setup.md](../setup.md)). **Everyone applies 2e.**
- `make_trace_runs.py` (6 runs, 30 ambulances each) and `export_traces.py`: traces in `data/processed/traces/`, format in [data.md §7](../data.md#7-ambulance-traces-simu5g).
- [EXP-004](../experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network): 36,726 rows; 667 handovers, 402 site changes (~1.07 real ones per trip, 33 trips stay on one site), 51 % ping-pong (kept, marked); 99.84 % packets while streaming. Numbers after the review fixes on PR #60 (start-up attach removed, `stream_on` column, cell list check).
- Phase 2 (decision and agent layers) can start on the traces.

### 2026-12-11 — #52: packet loss under load solved, MIESM (`RidmalChamod`, #52)
- Cause: Simu5G judged each RB of a transport block on its own (one faded RB lost the block); not handovers.
- [Decision 0012](../decisions.md#0012--error-model-one-effective-sinr-per-transport-block-miesm) (MIESM) accepted by the team; Simu5G patch 2d and `scripts/sim/make_miesm_tables.py` in [setup.md](../setup.md). Everyone applies 2d before task 4.
- [EXP-002 rerun](../experiments.md#rerun-with-miesm-2026-12-11-52): loss 2.8 % Uniform / 1.6 % HetNet (was 21 / 29 %); HetNet still worse than Uniform. Remaining loss is queueing at cell edges (scheduler question, later).

### 2026-12-10 — Task 2: tower layout in Simu5G, EXP-002 (`RidmalChamod`, #41)
- `scripts/sim/make_simu5g_cells.py` builds the Simu5G cells from the task 1 layout (HetNet 84 cells, Uniform 42, near the route), with background UEs for load; Simu5G patches 2b (per-gNB radio) and 2c (X2 optional) in [setup.md](../setup.md).
- Decisions 0010 (18 dBi for all gNBs, thermal noise −101.4 dBm, no CRE) and 0011 (load ~50 %) accepted by the team.
- [EXP-002](../experiments.md#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform), 3 seeds per layout: SINR now realistic (median 8.6 dB Uniform, 3.9 dB HetNet); HetNet worse than Uniform (more interference, small cells serve ~10 % of the trip). Run time ~35 / ~70 min per trip.
- Open: packet loss 5–39 % under load (radio decoding failures), too high to be realistic; investigate before task 4 (#43).

### 2026-12-09 — Task 3: ambulance trips (`Dilumi26`)
- `scripts/sumo/make_ambulance_trips.py` (#42): 30 WorldPop-weighted pickups per seed → Gate 1, bluelight ambulances,
  background traffic at two levels. 3 seeds × 2 levels: **180/180 ambulances arrive**, 0 ambulance teleports,
  median 3.1–3.2 min. Values proposed in [decision 0009](../decisions.md#0009--ambulance-trip-values);
  details in [data.md §6](../data.md#6-ambulance-trips-sumo).
- Found and fixed a SUMO deadlock at De Soysa (Lipton) Circus and Union Place (tiny roundabouts with traffic lights):
  `sim/sumo/colombo/fixes.nod.xml`, applied by `build_sumo_net.py` ([data.md §1](../data.md#known-issues)).
  **Everyone rebuilds the network once** (Windows and WSL).

### 2026-12-09 — Task 2: Simu5G Colombo scenario runs with 3 test gNBs (`RidmalChamod`, #41)
- New scenario [`sim/omnetpp/colombo/`](../../sim/omnetpp/colombo/README.md): Simu5G + Veins on the Colombo SUMO network, decision 0005 values, one ambulance NW corner → Gate 1, light downlink stream.
- 3 **test** gNBs placed by hand along the route (~1.5 km apart), until task 1 delivers the tower layout.
- First run: serving cell 1 → 2 → 1 → 2 → 3 (one ping-pong); delay 2.5 ms, 35–39 ms at each handover; loss 0.2 %. SINR is too high to trust (median 36.6 dB, max 90 dB: only 3 cells, almost no load).
- Still open: EXP-002 (SINR check with the real towers; Simu5G defaults not covered by 0005, listed in the scenario README).

### 2026-12-09 — Task 1: tower layout script (`Dilumi26`)
- `scripts/sim/tower_layout.py` (#40): HetNet = 67 macro (UMa, 500 m hex grid) + 25 small cells (UMi, WorldPop ≥ P90),
  3 sectors each → 92 sites / 276 cells; baseline = 67 sites / 201 cells. Macro density 4.2 sites/km² (OpenCelliD Dialog: 3.9).
- Small-cell values proposed in [decision 0008](../decisions.md#0008--small-cell-layer-values); site lists and map in
  [data.md §5](../data.md#5-tower-layout-synthetic-hetnet-sites). Task 2 (#41) can now use `towers_hetnet.csv`.

### 2026-12-08 — Member 3 joined (`samadhiniperera`)
- Samadhini Perera joined the team. She does the Phase 0 catch-up (E1–E6) first; Phase 1 tasks stay with `RidmalChamod` and `Dilumi26`.

### 2026-12-08 — Task 6: Dilumi's Phase 0 catch-up done (`Dilumi26`)
- E1–E6 done (see the [Phase 0 log](phase-0.md#log)). Dilumi starts Task 1 (tower layout script) next.

### 2026-12-08 — Owners agreed (`RidmalChamod`, `Dilumi26`)
- `RidmalChamod`: tasks 2, 4, 5 (Simu5G scenario, trace export, road graph): continues the Simu5G/Veins work from Phase 0 and needs more RAM.
- `Dilumi26`: tasks 1, 3, 6 (tower layout, ambulance trips, Phase 0 catch-up): new areas, Python + SUMO, run on an 8 GB laptop.
- Until task 1 is done, task 2 starts with a plain macro grid (the baseline). Each member reviews the other's PRs by repeating the steps.
- Decision 0006 accepted by the team; our "Medical Agent" is renamed the Triage Agent.
- Decision 0007 (L2/L3: measure with real Docker, simulate, validate on a small Kubernetes testbed) confirmed by the supervisor.
  Action: ask the faculty for GPU machine access (needed in Phases 4–5 and 7).

### 2026-11-29 — Draft plan
- Draft written by `RidmalChamod` at the end of Phase 0; to be agreed at the first team meeting.

---

## Review

Draft by `RidmalChamod` on 2027-01-02 (#117), to be agreed by the team in the review of this PR.

| | |
|---|---|
| **End date** | 2026-12-20 (last task); layout changed to 800 m in Phase 2 (2026-12-28); review 2027-01-02 |
| **Architecture version at end** | v3.1 + decisions 0001, 0003–0014 (v3.2 proposed on 2026-12-22) |

### Done
| Task | Result / evidence (link) |
|---|---|
| 1 Tower layout script | HetNet (67 macro + 25 small-cell sites) and a macro-only baseline, every cell with an ID ([data.md §5](../data.md#5-tower-layout-synthetic-hetnet-sites), #40) |
| 2 Simu5G Colombo scenario | Ambulance, background load and towers on the Colombo roads; signal levels checked in [EXP-002](../experiments.md#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform) (#41, #52) |
| 3 Ambulance trips | 180/180 ambulances reach Gate 1, none teleported ([data.md §6](../data.md#6-ambulance-trips-sumo), #42) |
| 4 Trace export | One row per second and trip, 180 trips, 99.84 % of the packets received ([EXP-004](../experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network), #43) |
| 5 Road graph | Route right on 180/180 trips, median arrival time error 5.6 s, next site change seen in 94 % ([EXP-005](../experiments.md#exp-005--task-5-road-graph-route-eta-and-next-tower), #44) |
| 6 Phase 0 leftovers | All three members set up (#5–#19) |

### Not done
| Task | Why | Moved to |
|---|---|---|
| Use the HetNet layout in the main runs | More interference than macro only, small cells served only about 10 % of a trip, and about 70 min per trip (EXP-002) | Dropped: macro only since 0013 |
| Final check on a 500 m network (0013) | The supervisor allowed a free choice of layout | Dropped in [0016](../decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips) |
| Trips that leave the planned route | Every ambulance follows the shortest route | Phase 4 task 10 ([#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111)) |

### What we learned
- **Check the simulator before using its numbers.** The 5–39 % packet loss came from Simu5G's error model, not from the
  network. With one effective SINR per block (0012) it fell to 1.6–2.8 %.
- **More towers did not mean a better signal.** The HetNet layout was worse than the plain grid, because of interference.
- **The tower spacing decides how useful the data is.** At 1732 m there was about one real site change per trip, and 33 of
  180 trips had none. This led to the 800 m layout in Phase 2.
- **180 trips were only 90 different pickups,** because peak and off-peak used the same seeds. Since 0016 they use different ones.
- **Use one road map for everything.** SUMO's own network (0014) avoids matching the roads of two maps.

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| The agents decide on every trip and use the L4 methods as tools; "Medical Agent" renamed Triage Agent | [0006](../decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip) | v3.2 (proposed) |
| L2 and L3 are simulated with times measured in real Docker | [0007](../decisions.md#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed) | None: answers open question 3 |

### Input for the thesis
- How the simulated world is built: SUMO, Veins and Simu5G, with one trace row per second.
- EXP-002: HetNet against the plain grid, and the error model before and after 0012.
- EXP-003 and 0016: how the tower spacing changes the number of site changes.
- Limits: tower positions are synthetic, not a real operator's network; the traffic is simulated.
