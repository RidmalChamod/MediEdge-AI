# Experiments

Every simulation run whose results we might use (thesis, paper, a decision) gets an entry here.
Starts being used from the phases that produce results.

## Rules
- One section per experiment, `EXP-NNN — Name`, copied from the [template](#template) and added at the bottom.
- Record the **git commit** and **architecture version** used, so the result can be reproduced.
- Raw result files stay out of git; write where they are stored.
- Save figures in `docs/img/`.
- A failed experiment is still recorded: it explains why something changed.

## Index
| ID | Name | Phase | Date | Result in one line |
|---|---|---|---|---|
| [EXP-001](#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay) | Simu5G NR multicell example: handovers, SINR, delay | 0 | 2026-11-29 | Each handover pauses data ~80 ms; SINR depends on load; overload → seconds of delay, 58 % loss |
| [EXP-002](#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform) | Colombo scenario: SINR with the real tower layout, HetNet vs uniform | 1 | 2026-12-10 | SINR now realistic (median 4–10 dB at 47 % load); HetNet worse than uniform (more interference, small cells serve ~10 %); loss 5–39 % was the error model: rerun with MIESM (0012, 2026-12-11) gives 1.6–2.8 % |
| [EXP-003](#exp-003--paper1732-macro-only-1732-m-grid-run-time-and-handovers) | Paper1732: macro only, 1732 m grid, run time and handovers | 1 | 2026-12-19 | 7 min per trip (5× faster), SINR median 11 dB, loss 0.22 %; only 1 tower-site change per trip (4 handovers, 3 within one site) |
| [EXP-004](#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network) | Task 4 traces: 180 ambulance trips on the Paper1732 network | 1 | 2026-12-20 | 36,726 trace rows; 667 handovers, 402 site changes (1.07 real ones per trip), 51 % ping-pong; 99.84 % packets |
| [EXP-005](#exp-005--task-5-road-graph-route-eta-and-next-tower) | Task 5 road graph: route, ETA and next tower | 1 | 2026-12-20 | Route right on 180/180 trips; ETA error 5.6 s median (limits: 28 s); next site change seen 94 % within 60 s, right site 96 %, ±2.1 s |
| [EXP-006](#exp-006--a3-handovers-vs-simu5gs-for-several-a3-values) | A3 handovers vs Simu5G's, for several A3 values | 2 | 2026-12-26 | Provisional. A3 ≥ 2 dB: no ping-pong (402 → 178–186 site changes), same ~1 real move per trip, about 2 s later per dB; peak ≈ off-peak |
| [EXP-007](#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts) | HMM vs baselines B0–B4b, held-out seeds, both layouts | 3 | 2026-12-30 | Provisional. HMM about equal to B4b at 800 m (4.4 vs 5.0 % wasted), B4b slightly better at 1732 m; with a wrong route the HMM wastes 22 % instead of 48 % (road graph) |
| [EXP-008](#exp-008--800-m-layout-one-trip-test) | 800 m layout: one-trip test | 1 | 2026-12-28 | Signal, loss and delay as at 1732 m; 8 site changes and 3 migrations instead of 1 site change; no ping-pong with A3 (one route only) |
| [EXP-009](#exp-009--simple-baselines-b0b4-on-the-a3-labels) | Simple baselines B0–B4 on the A3 labels | 2, 3 | 2026-12-28 | Provisional. Road graph (B4) is the one to beat: no migration missed, close to perfect on interruption, but 36 % of its preparations wasted, mostly by predictions of 5 s or less |
| [EXP-010](#exp-010--800-m-traces-180-trips-and-the-a3-check) | 800 m traces: 180 trips and the A3 check | 1, 2 | 2026-12-29 | 180 trips complete, 99.8 % packets; A3 3 dB / 0 s: 3.6 % ping-pong (limit 5 %), 563 real moves, 441 migrations (2.5 per trip); 800 m and 3 dB / 0 s confirmed |
| [EXP-011](#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces) | Road map and baselines B0–B4 on the 800 m traces | 2, 3 | 2026-12-29 | Road graph (B4) still the one to beat: right next edge 97.5 %, 1.1 % missed, but 32.9 % wasted; 91 % of that waste is the edge server the ambulance has just left |
| [EXP-012](#exp-012--simple-methods-for-choosing-the-server-tuned-and-scored) | Simple methods for choosing the server: tuned and scored | 4 | 2026-12-31 | Provisional, main case. Looking at the server load halves the cost (B6 124, always move 287, never move 280); B6 with the response time (123) is the one LinUCB has to beat |
| [EXP-013](#exp-013--linucb-with-the-road-graphs-predictions-against-the-simple-methods) | LinUCB with the road graph's predictions, against the simple methods | 4 | 2026-12-31 | Provisional, main case. LinUCB 126.6, B6 with the response time 122.7: the simple rule is about 3 % better. First reward rule: 165.7 |
| [EXP-014](#exp-014--linucb-and-b6-with-the-hmms-predictions) | LinUCB and B6 with the HMM's predictions | 4 | 2026-12-31 | Provisional, main case. About equal to the road graph. LinUCB 125.4, B6 with the response time 123.8 |
| [EXP-015](#exp-015--start-a-preparation-at-once-or-wait) | Start a preparation at once or wait | 5 | 2027-01-01 | Provisional. Without a failure the cost is about equal and waiting reserves the new server 62 % less (B6); when the current server fails, starting at once saves 1.2 s interruption per trip (B6) |
| [EXP-016](#exp-016--predictions-and-simple-methods-on-detours-and-hospital-changes) | Predictions and simple methods on detours and hospital changes | 4 | 2027-01-02 | Provisional. Detours hurt little (road graph misses 2.1 %); a hospital change is the hard case (misses 16 %, being told at the turn cuts the waste 41 → 27 %). B6 with the response time stays the best simple method; being told hardly changes its cost |

---

## EXP-001 — Simu5G NR multicell example: handovers, SINR, delay

| | |
|---|---|
| **Date** | 2026-11-29 |
| **Who** | RidmalChamod |
| **Phase** | 0 (task A3, issue #10) |
| **Git commit** | n/a: Simu5G's own example, no repository code |
| **Architecture version** | v3.1 |
| **Tools** | OMNeT++ 6.4.0, INET 4.7.0, Simu5G v1.8.1 ([setup.md §2](setup.md#2-omnet--inet--simu5g)) |

### Question
What does Simu5G output, how do we read it, and what do handovers and traffic load do to SINR, delay and loss?

### Setup
Example `simulations/nr/standalone_multicell`, config `CBR-DL`, run 1:
2 gNBs 500 m apart (46 dBm, 2 GHz, 50 RBs, interference **on** in the example's `omnetpp.ini`),
10 UEs moving in straight lines at 3–14 m/s, server sends a constant downlink stream to each UE, 20 s simulated.

| Run | Traffic per UE | Command (in `~/simulators/simu5g/simulations/nr/standalone_multicell`) |
|---|---|---|
| **light** | 100 B every 20 ms (40 kbit/s) | `./run -u Cmdenv -c CBR-DL -r 1 --result-dir=results/step10-default` |
| **heavy** | 1500 B every 1 ms (12 Mbit/s) | same + `--*.server.app[*].packetSize=1500B --*.server.app[*].samplingTime=0.001s --result-dir=results/step10-heavy` |

Statistics used: `servingCell:vector` (UE `nrConnectionControl`), `rcvdSinrDl:vector` (UE `nrChannelModel`),
`cbrFrameDelay`, `cbrFrameLoss`, `cbrReceivedThroughput`. Exported with
`opp_scavetool export -F CSV-R -f 'name=~servingCell:vector OR ...'` (no quotes around the patterns).
Ping-pong = back to the previous cell within 2 s. Raw results stay in WSL under `results/` (not in git).

### Results
| | Light | Heavy |
|---|---|---|
| Handovers (UEs with ≥ 1) | 4 (3 of 10) | 1 (1 of 10) |
| Ping-pong | 1 (UE6: cell 1 → 2 at 14.05 s, back at 15.05 s) | 0 |
| DL SINR mean / median / worst 5 % | 47.5 / 47.3 / 30.8 dB | 36.3 / 38.9 / **4.9** dB |
| Packet delay | 4.8 ms mean, max 78.7 ms | **~3.8 s** mean, max 14.6 s |
| Packet loss | ~0 % | **58 %** |
| Received throughput per UE | 40 kbit/s (all) | ~5 Mbit/s of 12 offered |

**Handover = short interruption** (light run): ~37 ms after each handover, the packets held during it arrive together.

| UE | Handover at | Delays of the held packets |
|---|---|---|
| UE1 | 4.050 s | 77.5, 57.5, 37.5, 17.5 ms |
| UE6 | 14.050 s | 75.5, 55.5, 35.5 … ms |
| UE9 | 13.050 s | 78.7, 58.7, 38.7, 18.7 ms |

![SINR and delay, light vs heavy traffic](img/exp-001-sinr-delay.png)

### Conclusion
1. **Each handover pauses the data for ~80 ms**, and ping-pong handovers happen. For an ambulance this means short gaps in patient data: fewer or better-timed handovers matter for the decision engine.
2. **Interference depends on load:** Simu5G counts a neighbour's interference only when it transmits on the same RBs at the same time. Under heavy load the worst 5 % of SINR drops from 31 to 5 dB.
3. The median SINR stays high (~39 dB) here because there are only **2 cells**, UEs are close to them, and Simu5G's default antenna gain is 18 dBi. The Colombo layout (~80 sites, [decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population)) will have far more interference: check SINR levels in Phase 1.
4. **Overload** (demand > capacity) turns delay from milliseconds into seconds and loses more than half the packets: ambulance traffic needs priority.
5. The handover count changed between runs (4 → 1) because heavy traffic changes the random event order: **real experiments need several repetitions (seeds) and averages**.

**Lessons for running experiments**
- Every run writes to `results/<config>` and **overwrites** the previous one (the Qtenv run of Step 3 overwrote the Cmdenv results). Always use `--result-dir=results/<experiment-name>`.
- An earlier explanation, "high SINR because interference was off", was wrong: corrected in [decision 0005](decisions.md#0005--radio-model-and-parameters).

---

## EXP-002 — Colombo scenario: SINR with the real tower layout, HetNet vs uniform

| | |
|---|---|
| **Date** | 2026-12-10 |
| **Who** | RidmalChamod (runs and analysis by Claude Code on request) |
| **Phase** | 1 (task 2, issue #41) |
| **Git commit** | `402afc7` (branch `feat/41-exp-002`) |
| **Architecture version** | v3.1 |
| **Tools** | OMNeT++ 6.4.0, INET 4.7.0, Simu5G v1.8.1 + the 3 patches of [setup.md](setup.md) (steps 2, 2b, 2c), Veins 5.4, SUMO 1.28 |

### Question
With the task 1 tower layout and loaded cells, are the ambulance's SINR levels realistic (EXP-001 and the first
Colombo run gave 37–47 dB)? How do the HetNet and the uniform macro layout compare for the ambulance?

### Setup
Scenario [`sim/omnetpp/colombo`](../sim/omnetpp/colombo/README.md): one ambulance, NW corner of the study area → Gate 1
(545 s), light downlink stream 100 B every 20 ms (40 kbit/s, as EXP-001 "light"), no X2 (patch 2c).

| | Uniform | HetNet |
|---|---|---|
| Cells (sites within 500 m of the route) | 42 macro (14 sites) | 42 macro + 42 small (28 sites) |
| Radio | [0005](decisions.md#0005--radio-model-and-parameters), [0010](decisions.md#0010--antenna-gain-noise-and-cell-range-expansion): 18 dBi all gNBs, thermal noise −101.4 dBm, no CRE | same; small cells per [0008](decisions.md#0008--small-cell-layer-values) |
| Load ([0011](decisions.md#0011--background-load-level)) | 3 background UEs per cell, 1500 B / 2 ms, fixed CQI 7 → **47 %** of RBs | same |
| Seeds | 0, 1, 2 | 0, 1, 2 |

Commands (WSL, in `sim/omnetpp/colombo`, after `make_simu5g_cells.py --layout uniform --bg-ues 3` and `--layout hetnet --bg-ues 3`):
`opp_run -u Cmdenv -c Uniform -r 0..2 --repeat=3 --result-dir=<dir> ...` (and `-c Hetnet`), with `veins_launchd` as in the
scenario README. `--repeat=3` is needed: `omnetpp.ini` defines one repetition.
Load = mean `avgServedBlocksDl` over all gNBs ÷ 51. Ping-pong = back to the previous cell within 2 s. Loss = packets
not received of ~26,900 sent. Raw results: WSL `~/results/exp-002/{Uniform,Hetnet}/run-{0,1,2}.{sca,vec}` (not in git).
SUMO network built before #51 (junction fix near Gate 1). With the fixed network the same seed gives a slightly
different drive (same route and arrival time; SUMO's random driver variation changes), so reruns are not bit-identical.
The analysis scripts are not in the repository yet (they become part of the task 4 export).

### Results
| | Uniform | HetNet |
|---|---|---|
| Time on small cells | — | **56 s (~10 % of the trip)**, 4–5 visits (S10, S11, S21), all seeds |
| Handovers (ping-pong) | 13.3 (1.3) | 18.3 (1.7) |
| DL SINR median (per seed) | **8.6 dB** (10.1 / 7.2 / 8.4) | **3.9 dB** (5.6 / 1.7 / 4.4) |
| DL SINR worst 5 % | −6.7 dB | −8.5 dB |
| Delay median / p99 | 2.8 ms / 0.13 s | 3.8 ms / 1.3 s |
| **Packets lost** (per seed) | **20.8 %** (4.7 / 27.7 / 30.0) | **28.8 %** (22.8 / 39.2 / 24.6) |
| Run time per trip (3–4 runs in parallel, laptop) | 41–79 min | 111–138 min |

Earlier runs, same route (one seed each), for comparison:

| Run | Load | SINR median | Loss |
|---|---|---|---|
| HetNet, 5 dBi small cells, no load (0010 test) | ~0 % | 45.3 dB | 0.3 % |
| Uniform, 30 / 50 / 80 % load (0011 calibration) | 29 / 47 / 75 % | 11.5 / 7.2 / 4.2 dB | 7.3 / 13.1 / 44.5 % |

**Where the packets are lost:** in gaps of 1–7 s in which the ambulance receives nothing. The gNB counters show
**radio decoding failures**: a packet fails all 4 HARQ attempts (`maxHarqRtx = 3`) and is dropped. Per serving cell
this happens to 0–16 % of packets in Uniform seed 0, but to 10–40 % in most cells of the other runs (up to 68 %), and to ~95 % on
some short small-cell visits (S10-2, S21-3). It is not the scheduler starving the ambulance (that was the cause at
75 % load).

### Conclusion
1. **SINR is now realistic:** median 4–10 dB with the real layout and 47 % load (was 37–47 dB). The SINR question
   of #41 is answered.
2. **HetNet is worse than uniform for the ambulance** at equal load: twice as many busy cells interfere, and the small
   cells serve only ~10 % of the trip. This matches TR 36.839: small cells without interference coordination (eICIC)
   mostly add interference. For the thesis: a denser network helps the ambulance only if the cells are coordinated.
3. **The packet loss (5–39 %) is too high to be realistic** (real networks keep loss after HARQ well below 1 %) and
   varies a lot between seeds. Likely causes, not yet checked: the channel quality the ambulance reports is out of date
   when the data is sent (busy neighbours change their RBs every TTI), and the handover rule (one beacon per second,
   no time-to-trigger) sometimes keeps the ambulance on a bad cell. **To investigate before task 4 (#43)**, whose
   traces would carry the same losses. → Investigated in #52: neither guess was the cause; it was the error model
   (see [Rerun with MIESM](#rerun-with-miesm-2026-12-11-52) below).
4. **Run time:** ~35 min (uniform) and ~70 min (HetNet) per trip alone (HetNet: 60 s of the trip took 8 min on its
   own, 2026-12-10; uniform has half the cells); with 3–4 runs in parallel each took 41–138 min.
   Fine for tens of trips; hundreds of trips (task 4) need parallel runs or several ambulances per run.

### Rerun with MIESM (2026-12-11, #52)
**Why:** #52 found the cause of the loss: Simu5G judged each RB of a transport block on its own, so one RB in a fading
dip lost the whole block. [Decision 0012](decisions.md#0012--error-model-one-effective-sinr-per-transport-block-miesm)
replaces this with one effective SINR per block (MIESM, Simu5G patch 2d).

**What changed from the runs above:** git commit `73d16b2` (branch `fix/52-error-model`), patch 2d with
`**.useMiesm = true`, and the SUMO network rebuilt after #51 (slightly different drive, same route). Everything else
the same; load 47.4 % in every run. Raw results: WSL `~/results/exp-002-miesm/{Uniform,Hetnet}/` (not in git).

| | Uniform | HetNet |
|---|---|---|
| Time on small cells | — | 39 s (10 / 51 / 57 s per seed) |
| Handovers (ping-pong) | 12.7 (0.3) | 15.7 (0.7) |
| DL SINR median (per seed) | **6.6 dB** (9.8 / 4.1 / 5.9) | **0.9 dB** (2.3 / −1.1 / 1.4) |
| Delay median (per seed) | 3.0 / 2.5 / 2.5 ms | 3.5 / 5.5 / 3.0 ms |
| Delay p99 (per seed) | 0.53 / 0.12 / 0.11 s | 0.22 / 15.9 / 0.30 s |
| **Packets lost** (per seed) | **2.8 %** (7.6 / 0.3 / 0.4) | **1.6 %** (0.9 / 2.8 / 1.1) |
| Blocks lost after 4 HARQ attempts | ~0 | ~0 |
| Run time per trip (4 runs in parallel) | 36–60 min | 130–134 min |

**Notes**
- **SINR is not comparable with the first runs:** with patch 2d Simu5G records the SINR of every decode attempt;
  before, the worst attempts (one RB below −14 dB) were never recorded, so the old medians were too high.
- **The remaining loss** (Uniform seed 0, HetNet seed 1) comes with delays of 15–21 s: the ambulance's data waited in
  a queue, not lost on the radio. Likely cause, not verified: the default scheduler serves the background UEs (CQI 7)
  before the ambulance at a cell edge (CQI 1), and the queue at the old cell is dropped at a handover (no X2). This is
  the open scheduler question of [0011](decisions.md#0011--background-load-level).

**Conclusion of the rerun**
1. **#52 is solved:** loss after HARQ is now ~0; the total loss is under 1 % in 4 of 6 runs (real networks: well
   below 1 %).
2. **HetNet is still worse than uniform** for the ambulance (SINR median 0.9 vs 6.6 dB): conclusion 2 stands.
3. Seconds of queueing at a cell edge remain; whether the ambulance gets priority is a design decision for later.

---

## EXP-003 — Paper1732: macro only, 1732 m grid, run time and handovers

| | |
|---|---|
| **Date** | 2026-12-19 |
| **Who** | RidmalChamod (run and analysis by Claude Code on request) |
| **Phase** | 1 |
| **Git commit** | `bcdab8c` (branch `sim/paper-1732-macro`) |
| **Architecture version** | v3.1 |

### Question
Is the 5G-LENA urban parameter set ([0013](decisions.md#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set))
fast enough, and does the ambulance still change cells often enough to study agent migration?

### Setup
Same scenario as EXP-002 (one ambulance, NW corner → Gate 1, 545 s, 100 B every 20 ms, no X2, MIESM). Config
`Paper1732`: all 7 sites / 21 cells of the box, values in 0013, 3 background UEs per cell at 750 B / 2 ms. Seed 0,
one run alone on the laptop (WSL). Commands:
```bash
python scripts/sim/tower_layout.py --bbox 6.9364 6.9002 79.8891 79.8529 --macro-isd 1732 --macro-height 30 --macro-power 43 --tag _isd1732
python scripts/sim/make_simu5g_cells.py --layout uniform --tag _isd1732 --macro-isd 1732 --radius 10000 --bg-ues 3
opp_run -u Cmdenv -c Paper1732 -r 0 --result-dir=results ...   # as in the scenario README
```
Raw results: `sim/omnetpp/colombo/results/Paper1732/run-0.{sca,vec}` (git-ignored). Layout map:
[tower-layout_isd1732.png](img/tower-layout_isd1732.png).

### Results
| | **Paper1732** (seed 0) | Uniform 500 m (EXP-002 MIESM, 3 seeds) |
|---|---|---|
| Run time per trip | **7 min 03 s** (alone) | ~35 min alone, 36–60 min in parallel |
| Cells simulated | 21 (7 sites) | 42 (14 sites near the route) |
| Load (RBs in use) | 48 % (25.0 of 52) | 47 % |
| DL SINR median / worst 5 % / best 5 % | **11.0 / −10.9 / 41.3 dB** | 6.6 dB median |
| Delay median / p99 / max | 5.0 ms / 17 ms / 1.0 s | 2.5–3.0 ms / 0.11–0.53 s |
| Packets lost | **0.22 %** | 2.8 % |
| Handovers (ping-pong) | **4** (0) | 12.7 (0.3) |

Serving cells: M01-1 (1 s) → M01-3 (2 s) → M01-1 (317 s) → M01-2 (370 s) → **M04-3 (504 s)**. Only the last one
changes the tower site.

### Conclusion
1. **Fast enough:** 7 min per trip; 30 trips take ~3.5 h one by one.
2. **Radio quality is good:** low loss, short delays; 750 B gives the same ~50 % load as 0011.
3. **Few migrations:** one tower-site change on this route. Compensate with the 30 trips of 0009; open questions
   for the supervisor in 0013.

---

## EXP-004 — Task 4 traces: 180 ambulance trips on the Paper1732 network

| | |
|---|---|
| **Date** | 2026-12-20 |
| **Who** | RidmalChamod (runs and analysis by Claude Code on request) |
| **Phase** | 1 (task 4, #43) |
| **Git commit** | `2eeed17` (branch `sim/43-trace-export`) |
| **Architecture version** | v3.1 |

### Question
Do all 180 trips of 0009 run on the Paper1732 network, and do they give enough handovers and tower-site changes to
train and test the decision layer?

### Setup
6 runs (off-peak / peak × seeds 1–3), each with the 30 ambulances of that seed plus SUMO background traffic; network
and radio as EXP-003 (Paper1732, MIESM, no X2), patch 2e for every cell's beacon. One 100 B / 20 ms downlink stream
per ambulance. All 6 runs in parallel on the laptop (WSL). Commands: [data.md §7](data.md#7-ambulance-traces-simu5g).
Raw results: `sim/omnetpp/colombo/results/Trace-<level>-s<seed>/` (git-ignored). Traces (in git):
`data/processed/traces/`.

### Results
| | Off-peak | Peak |
|---|---|---|
| Run time (6 in parallel) | 1 h 53 min – 2 h 00 min | 2 h 02 min – 2 h 06 min |
| Trips / ambulance-seconds | 90 / 18,236 | 90 / 18,490 |
| Handovers / site changes | 331 / 201 | 336 / 201 |
| Ping-pong handovers (back within 10 s) | 169 (51 %) | 172 (51 %) |
| Packets received while the stream runs | 99.83–99.86 % | 99.79–99.88 % |

All 180 trips: median 3 handovers per trip; site changes per trip: 31 none, 77 once, 10 twice, 62 three or more;
192 site changes if site visits shorter than 10 s are ignored (1.07 per trip; 33 trips stay on one site). Every
handover second loses a few packets (median 48 of 50; no X2). Delay median 5.8 ms, 99 % of per-second maxima under
33 ms. 42 seconds in 31 trips exceed 500 ms (most about 1.0 s, worst 1.36 s in `peak-s3-amb30` at 128 s): deep fades
without a handover (serving SINR around −6 dB), where packets are held and delivered late in a burst, not lost.
Serving SINR (beacon) median 21 dB, worst 5 % 5.4 dB; data SINR median 12 dB.

First attempt (2026-12-19) sent no packets: Simu5G's `CbrSender` counts `startTime` from the moment the car
appears, and absolute times were used. Fixed in `make_trace_runs.py` and rerun; handovers did not change.

Review fixes (PR #60, 2026-12-20, export only, no rerun):
- **Start-up attach removed.** Simu5G attaches each new car to cell 1 before the first beacon; the first export
  counted that as a handover in most trips (833 handovers, 532 site changes, 41 % ping-pong, 1.75 real site changes
  per trip, "every trip changes site"). The numbers above are without it.
- **Cell names** are read from the cell list the generator writes (`generated/uniform_isd1732_cells.csv`), with a
  check, instead of assuming the tower file's row order.
- **`stream_on` column.** In the Veins run ambulances arrive up to 57 s earlier or later than in task 3's SUMO run;
  the stream stops at the planned arrival, so 46 late trips have no stream in their last seconds (612 rows). The
  first export counted those as lost packets (98–99.7 %).

### Why so much ping-pong
Simu5G's handover rule (decision 0013, parameter table): the car moves to the cell with the best beacon SINR as soon
as it beats the serving cell by SINR ÷ 10 (`hysteresisFactor = 10`, often under 1 dB), checked at every beacon, with
**no time-to-trigger**. Real networks and our v3 design use 3GPP A3: about 3 dB margin held for a time-to-trigger.
So the ping-pong rate here is higher than a real network would show; it comes from the handover settings, not from
the roads or the tower layout.

### Conclusion
1. **Enough events, but fewer than first reported:** 1.07 real site changes per trip, and 33 of 180 trips stay on
   one site. The decision layer has real migrations to predict and time, and also trips where the right decision is
   "do not move".
2. **Ping-pong is common** (51 % of handovers, caused by Simu5G's small margin and no time-to-trigger, see above).
   Kept and marked in the traces: a "move the agent at every handover" baseline will waste migrations on them,
   which the decision layer should avoid. A 3 dB margin is still possible later (one patch, one overnight rerun).
3. **Peak vs off-peak hardly differ** in handovers (ambulances use bluelight, §6).
4. The traces are ready for Phase 2; the network does not need to run again for development.

---

## EXP-005 — Task 5 road graph: route, ETA and next tower

| | |
|---|---|
| **Date** | 2026-12-20 |
| **Who** | RidmalChamod (analysis by Claude Code on request) |
| **Phase** | 1 (task 5, #44) |
| **Git commit** | `3431038` (branch `data/44-road-graph`) |
| **Architecture version** | v3.1 |

### Question
Can the decision engine, from the ambulance's road alone, know its route to Gate 1, when it arrives, and which tower
site comes next and when (decision 0014)?

### Setup
`RoadGraph` (`src/mediedge/road_graph.py`) on SUMO's network; speeds and road → cell map learned from the 180 traces
of EXP-004 ([data.md §8](data.md#8-road-graph-speeds-and-road--cell-map)). Checks on every trace row (36,726). ETA and
tower checks are leave one seed out: learn from two seeds, test on the third, all three rotations, both traffic
levels. Commands: `python scripts/sim/make_road_speeds.py`, `python scripts/sim/make_road_cells.py`.

### Results
**Route:** 180/180 trips drove exactly the route from their first road, in order (321 roads ≤ 14 m were crossed
between two 1 s samples).

**ETA** (estimate − real time left):

| Speeds | Median error | 90 % within | Bias | By time left (<1 / 1–3 / >3 min) |
|---|---|---|---|---|
| Speed limits | 28.3 s | 68.2 s | −28.3 s | 5 / 31 / 64 s |
| From traces | **5.6 s** | **17.0 s** | +2.0 s | 1 / 7 / 10 s |

Off-peak 5.3 s, peak 5.8 s. A first version averaged per-second speeds; it lost the time spent crossing junctions
and was always ~15 s early. Measuring seconds per road fixed it.

**Next tower** (`next_site_change`, horizon 60 s):

| | |
|---|---|
| Site of the current road right | 97.5 % |
| Real site change within 60 s seen within 60 s | 94.3 % |
| … with the right next site | 95.9 % |
| … time error | median 2.1 s, 90 % within 8.9 s |
| False alarm (no change within 120 s) | 0.3 % |

Without the nearest-road fallback, 11–17 % of test rows were on roads the training seeds never drove; the current
site was then right in only ~85 %. One site per road vs pieces of the road: time error 2.2 s (road), 2.6 s (50 m),
1.9 s (25 m), so one site per road is kept.

Example (offpeak-s1 amb01, real handover M03 → M04 at trip second 147): predicted M04 in 50.8 s at second 98,
27.6 s at 120, 7.8 s at 140.

### Conclusion
1. The road graph gives the decision engine about a minute of warning of the next site change, with ~2 s timing
   error, from the road position alone. Enough to prepare the agent before the handover (Phase 2, Time step).
2. ETA from trace speeds is good to ~6 s; speed limits are not usable (always ~25 % early).
3. Misses come from ping-pong and roads where two sites compete (26 roads with share < 0.8); the signal of all 21
   cells in the traces can cover these in the Predict step.
4. Task 5 is done; `road_cells.csv` is the first input (prior) for Phase 2's Predict step.

## EXP-006 — A3 handovers vs Simu5G's, for several A3 values

| | |
|---|---|
| **Date** | 2026-12-26 |
| **Who** | Dilumi26 |
| **Phase** | 2 (task 3, issue #65) |
| **Git commit** | branch `exp/65-a3-vs-simu5g` on `75ffc3a` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0014 (0013 Proposed) |

**Provisional:** the traces are from the 1732 m network; the working layout is now 800 m (1000 m fallback), and the
A3 values are proposed in [decision 0015](decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2)
(3 dB / 0 s, fallback 3 dB / 1 s if 5 % or more of the handovers are ping-pong at 800 m), agreed in #63 as
provisional. Rerun for every new layout.

### Question
How do the handovers change when the 3GPP A3 rule (margin + time-to-trigger) replaces Simu5G's own rule (best SINR
+ SINR ÷ 10, no time-to-trigger, 51 % ping-pong in EXP-004)? Which A3 values are worth choosing in the design
session (#63)?

### Setup
- Traces: the 180 trips of [EXP-004](#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)
  (2 traffic levels × 3 seeds × 30), 1 s rows, beacon SINR of all 21 cells.
- A3: `src/mediedge/a3.py` (task 2, [data.md §10](data.md#10-a3-handovers-replayed-on-the-traces)), started on
  Simu5G's first serving cell. Candidates (offset 0 dB): hysteresis 0, 1, 2, 3, 4, 5 dB; time-to-trigger 1 s
  (also 0 s for 0, 2 and 3 dB; 2 s for 3 dB). Ping-pong window 10 s.
- Site changes and real moves: the label rules of [data.md §9](data.md#9-site-change-labels-ground-truth) (site visits
  under 10 s ignored), the same for both rules. One edge server per site (the supervisor now wants one per group of
  sites; that changes the migrations, not the handovers compared here).
- Matched real moves: an A3 real move with the same trip, from site and to site as a Simu5G real move (nearest in
  time); "A3 later by" is the median time difference A3 − Simu5G.
- Command: `python scripts/sim/compare_a3_simu5g.py` (about 1 min; the 0 s rows for 2 and 3 dB added 2026-12-26). Output: `results/exp006/a3_vs_simu5g.csv` (not in git).

### Results
All 180 trips:

| Rule | Handovers | Site changes | Ping-pong handovers | Real moves (per trip) | Trips without a real move | Same cell as Simu5G | A3 later by (median) |
|---|---|---|---|---|---|---|---|
| **Simu5G** | 667 | 402 | 341 | 192 (1.07) | 33 | 100 % | |
| A3 0 dB / 0 s | 454 | 230 | 43 | 202 (1.12) | 33 | 97.3 % | −1 s |
| A3 1 dB / 1 s | 406 | 207 | 6 | 204 (1.13) | 33 | 97.0 % | 2 s |
| A3 2 dB / 0 s | 381 | 186 | 0 | 186 (1.03) | 33 | 96.8 % | 3 s |
| A3 2 dB / 1 s | 381 | 186 | 0 | 186 (1.03) | 33 | 96.1 % | 4 s |
| **A3 3 dB / 0 s** | 372 | 178 | 0 | 178 (0.99) | 35 | 95.7 % | 5 s |
| A3 3 dB / 1 s | 372 | 178 | 0 | 178 (0.99) | 35 | 94.7 % | 6 s |
| A3 3 dB / 2 s | 373 | 178 | 0 | 178 (0.99) | 35 | 93.6 % | 7 s |
| A3 4 dB / 1 s | 359 | 167 | 0 | 167 (0.93) | 36 | 93.2 % | 8 s |
| A3 5 dB / 1 s | 355 | 167 | 0 | 167 (0.93) | 36 | 91.8 % | 9 s |

Off-peak vs peak (90 trips each), site changes / real moves: Simu5G 201 / 95 and 201 / 97; A3 3 dB / 1 s 89 / 89
and 89 / 89; A3 2 dB / 1 s 93 / 93 and 93 / 93. The two traffic levels differ by at most 4 real moves for every
rule (ambulances use bluelight, §6).

From 2 dB on, every A3 real move matches a Simu5G real move (same trip, same sites): A3 makes the same tower-site
moves, only later.

### Conclusion
1. **A3 removes ping-pong from 2 dB on.** Simu5G: 402 site changes for 192 real moves; A3 ≥ 2 dB: every site change
   is a real move. The ping-pong in EXP-004 comes from Simu5G's rule, not from the roads or the layout.
2. **The real moves stay about the same** (0.93–1.13 per trip for all values, Simu5G 1.07), so the decision layer
   has about one migration per trip to predict whichever rule is chosen.
3. **A higher margin moves later:** about 2 s per dB (2 dB: 4 s, 3 dB: 6 s, 5 dB: 9 s after Simu5G). The
   time-to-trigger hardly matters (3 dB: 0 s → 1 s → 2 s adds 1 s each; 2 and 3 dB give no ping-pong even with
   0 s), because the traces have one value per second.
4. **Peak and off-peak hardly differ.**
5. For the design session (#63): 2 or 3 dB give no ping-pong with 0 s or 1 s time-to-trigger; 3 dB matches the v3
   design and the top of the 3GPP range (TR 36.839: −1 … 3 dB). Decision 0015 proposes **3 dB / 0 s** (in bold
   above), with 3 dB / 1 s as the fallback if a denser layout brings ping-pong back. The chosen row becomes the A3
   labels (`make_site_labels.py --source a3`).

---

## EXP-008 — 800 m layout: one-trip test

| | |
|---|---|
| **Date** | 2026-12-28 |
| **Who** | RidmalChamod (run and analysis by Claude Code on request) |
| **Phase** | 1 (layout), for Phase 2 task 6 (#68) |
| **Git commit** | `049d882` (branch `sim/layout-800`) |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0014, 0016 Proposed |

(EXP-007 is reserved for the Phase 3 validation.)

### Question
Does the 800 m layout of [0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips) run in
Simu5G, with good signal, more tower-site changes than 1732 m and no ping-pong under A3?

### Setup
The trip of EXP-002 / EXP-003 (one ambulance, NW corner → Gate 1, 545 s). Config `Isd800`: 38 sites / 114 cells, radio
values of 0013. Three random seeds in parallel (`-r 0,1,2 --repeat=3`). A3 replayed on the beacon SINR
(`src/mediedge/a3.py`), migrations with `edge_groups_isd800.csv`. Raw results: WSL `~/results/isd800-test/` (not in git).

### Results
| | 800 m (3 seeds) | 1732 m (EXP-003, seed 0) |
|---|---|---|
| Data SINR median / worst 5 % | 11.2–12.4 / −9.8 … −16.1 dB | 11.0 / −10.9 dB |
| Packets lost: sent minus received / Simu5G `cbrFrameLoss` | 0.08–0.10 % / 0.28–0.30 % | 0.22 % |
| Delay median / p99 / max | 5–6 ms / 17–18 ms / 41–275 ms | 5 ms / 17 ms / 1.0 s |
| Load (RBs in use) | 25.0 of 52 (48 %) | 48 % |
| Memory per run | ~250 MB | not recorded |

| Rule (800 m) | Handovers | Site changes | Ping-pong handovers | Real moves | Migrations |
|---|---|---|---|---|---|
| Simu5G | 13 / 12 / 11 | 11 / 11 / 9 | 5 / 5 / 0 | 7 | 3 |
| A3 2 or 3 dB, 0 or 1 s (all four) | 9 | 8 | **0** | 7 | 3 |

(Three values = seeds 0 / 1 / 2; one value = the same for all three.) Migrations: `E-01 → E-02 → E-04 → E-H`, ending
on the hospital's own edge server. At 1732 m the same trip had 4 handovers and 1 site change.

**Run time.** The three test runs took about 2 h each, but the laptop was also running other Docker containers and slowed
down to half speed. Timed again with Docker empty, on 45 s copies of the six trace runs (Windows power mode Balanced):

| Runs in parallel | Simulated seconds per second, each run | Estimate for the first 180 trips (six runs of 2,468–2,730 s) |
|---|---|---|
| 3 | 0.154 | ~10 h (3 + 3) |
| **6** | **0.112** | **~7 h** |

The speed did not drop during the 7 min of the second test, but a whole night can be slower (heat): plan for 7–12 h.
These short runs also checked the new run folders and `export_traces.py --isd 800` (beacon SINR of all 114 cells).

### Conclusion
1. **800 m works in Simu5G:** no errors, and signal, loss and delay as at 1732 m.
2. **Many more decisions per trip:** 8 site changes instead of 1, and 3 migrations.
3. **No ping-pong with A3** from 2 dB, also with a time-to-trigger of 0 s.
4. **Limits:** one route, and the three seeds give nearly the same moves, so this is not three independent tests. The
   trip is also long (545 s; the average trip is 204 s). Check ping-pong and migrations again on the first 180 trips.

---

## EXP-009 — Simple baselines B0–B4 on the A3 labels

| | |
|---|---|
| **Date** | 2026-12-28 |
| **Who** | samadhiniperera (code and analysis by Claude Code on request) |
| **Phase** | 2 (task 5, #67) and 3 (task 5a, #78) |
| **Git commit** | branch `feat/67-simple-baselines` on `b8db801` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0017 |

**Provisional:** 1732 m traces, 7 sites, one edge server per site. Rerun on the 800 m traces (#80).

### Question
How well do the simple methods of [decision 0017](decisions.md#0017--metrics-and-baselines-for-the-decision-layer)
prepare the next edge server? This is what the HMM and the agents must beat.

### Setup
- 180 trips, answer key `site_labels_a3.csv` (A3 3 dB / 0 s): 178 migrations; every method uses A3's serving site.
- Metrics and preparation rule of 0017. Preparation times 5–30 s are test values; switch time 0 (not measured, 0007).
- B1 and B2 cannot say *when*, so they always expect a change now. B3 fits the signal trend and predicts the tower that
  passes the A3 margin first; its window (60, 60 and 90 s for held-out seeds 1, 2, 3) is tuned on the other seeds. B4
  learns its road → site map on the other seeds.
- "Perfect" knows the labels: the best possible score, not a baseline.
- Commands: [data.md §11](data.md#11-next-site-predictions-and-scores). Output: `results/scores/baselines_a3.csv`
  (not in git).

### Results
Interruption = seconds per trip, for four preparation times:

| Method | Preparations | Wasted | Accuracy | Missed | Lead (median) | 5 s | 10 s | 20 s | 30 s |
|---|---|---|---|---|---|---|---|---|---|
| B0 A3 only | 0 | – | 0 % | 100 % | 0 s | 4.94 | 9.89 | 19.78 | 29.67 |
| B1 nearest tower | 780 | 77.2 % | 100 % | 0 % | 61 s | 0.00 | 0.02 | 0.94 | 3.17 |
| B2 strongest signal | 691 | 74.2 % | 100 % | 0 % | 34.5 s | 0.00 | 0.02 | 0.78 | 2.54 |
| B3 A3 trend | 246 | 31.7 % | 94.4 % | 5.6 % | 31 s | 0.28 | 0.70 | 2.76 | 6.65 |
| **B4 road graph** | 278 | 36.0 % | 100 % | 0 % | 53 s | 0.00 | 0.02 | 0.30 | 1.70 |
| Perfect | 178 | 0 % | 100 % | 0 % | 60 s | 0.00 | 0.02 | 0.30 | 1.54 |

Scoring tool (task 2), next site; the next edge server is the same here:

| Method | Seen | Right site | Time error (median) | False alarms | Missed | Warned ≥ 15 s ahead |
|---|---|---|---|---|---|---|
| B0 A3 only | 0 % | – | – | 0 % | 100 % | 0 % |
| B1 nearest tower | 100 % | 78.6 % | – | 100 % | 3.4 % | 85.4 % |
| B2 strongest signal | 99.6 % | 76.3 % | – | 99.5 % | 0 % | 92.1 % |
| B3 A3 trend | 57.4 % | 95.8 % | 6.5 s | 4.1 % | 5.6 % | 80.3 % |
| **B4 road graph** | 95.6 % | 98.3 % | 3.2 s | 3.2 % | 0 % | 97.2 % |

Off-peak and peak differ by at most 2.2 points in wasted preparations and 0.44 s per trip in interruption.

**B4's waste:** 76 of its 100 wasted preparations come from predictions that last 5 s or less; 60 of the 100 are for M01.

**B3's window:** a short window reacts to noise. A fixed 20 s misses nothing but wastes 52 % (371 preparations).

### Conclusion
1. **B4 is the one to beat**, as 0017 expected. Its interruption is almost that of perfect prediction, so at 1732 m a
   better method can only win on **wasted preparations**.
2. **B1 and B2 reach low interruption by preparing almost everything:** three of four preparations are wasted. This is
   why 0017 reports both numbers together.
3. **B3 wastes slightly less than B4 but warns later** and misses 5.6 %. It needs no route, so signal and route may
   complement each other in the HMM.
4. **Idea for the HMM or the trigger:** ignore predictions that last only a few seconds. Not applied to B4 here.
5. Accuracy is easy with 7 sites; the real test is 800 m (38 sites, 11 edge servers).

---

## EXP-010 — 800 m traces: 180 trips and the A3 check

| | |
|---|---|
| **Date** | 2026-12-28 (run) / 2026-12-29 (analysis) |
| **Who** | RidmalChamod (run and analysis by Claude Code on request) |
| **Phase** | 1 (traces), 2 (task 6, #68) |
| **Git commit** | `main` after PR #81 (layout, trips and scripts) |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0017 |

### Question
Do the 180 trips at 800 m confirm the layout ([0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips))
and the A3 values 3 dB / 0 s ([0015](decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2))? The
limit was fixed before the run: 5 % or more ping-pong handovers means 3 dB / 1 s.

### Setup
Trips batch 1 of 0016: off-peak seeds 1–3 and peak seeds 4–6, 30 ambulances each, 180 different pickups. Six Simu5G runs
in parallel (configs `Trace-isd800-<level>-s<seed>`), 2,468–2,730 simulated seconds each. Commands:
[data.md §7](data.md#7-ambulance-traces-simu5g), §9 and §10. Data in git: `data/processed/traces_isd800/`, `a3_isd800/`,
`site_labels_isd800_a3.csv`, `site_labels_trips_isd800_a3.csv`.

### Results
**Run:** all six finished without errors in 6 h 52 min (~0.10 simulated seconds per second each), up to 350 MB per run.

**Traces:** 180 trips, 37,647 rows, no missing seconds.

| | 800 m | 1732 m (EXP-004) |
|---|---|---|
| Packets received while `stream_on` | 99.80–99.83 % | 99.79–99.88 % |
| Data SINR median / worst 5 % | 12.5 / −6.4 dB | 12 dB / – |
| Delay median / worst | 6.3 ms / 0.81 s | 5.8 ms / 1.36 s |
| Seconds with a delay over 500 ms | 3 (2 trips) | 42 (31 trips) |

**Handover rules** (180 trips, offset 0 dB):

| Rule | Handovers | Site changes | Ping-pong handovers | Real moves (per trip) | Later than Simu5G (median) |
|---|---|---|---|---|---|
| Simu5G | 1,059 | 796 | 266 (25.1 %) | 569 (3.16) | |
| A3 2 dB / 0 s | 862 | 614 | 40 (4.6 %) | 569 (3.16) | 0 s |
| **A3 3 dB / 0 s** | **839** | **587** | **30 (3.6 %)** | **563 (3.13)** | 2 s |
| A3 2 dB / 1 s | 844 | 603 | 26 (3.1 %) | 565 (3.14) | 2 s |
| A3 3 dB / 1 s | 826 | 585 | 13 (1.6 %) | 563 (3.13) | 3 s |

Ping-pong per run at 3 dB / 0 s: off-peak 3.5 / 2.3 / 7.5 % (seeds 1–3), peak 5.1 / 0.0 / 3.4 % (seeds 4–6). It comes from
12 of the 180 trips.

**Migrations** (A3 3 dB / 0 s, 11 edge servers): **441, 2.45 per trip**; one trip has none (1732 m: 178, one edge server per
site, 35 trips without). Off-peak 209, peak 232.

| To edge server | `E-H` | `E-02` | `E-04` | `E-06` | `E-05` | `E-01` | `E-09` | `E-10` | `E-07` | `E-03` | `E-08` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Migrations | 179 | 111 | 48 | 45 | 36 | 8 | 5 | 4 | 3 | 1 | 1 |

### Conclusion
1. **800 m and 3 dB / 0 s are confirmed.** Ping-pong is 3.6 %, under the 5 % limit. 3 dB / 1 s gives the same real moves
   with less ping-pong (1.6 %) and stays the fallback.
2. **Enough decisions to learn from:** 2.5 times the migrations of 1732 m, and nearly every trip has one.
3. **Limits:** 179 of the 441 migrations go to the hospital's own server, which is easy to predict: report them separately
   (0017). Of the other 262, most go to four edge servers; six edge servers get 8 or fewer, too few to
   learn or score each on its own.
4. **Next:** road speeds and road → cell map, baselines and HMM on these traces (#80).

---

## EXP-011 — Road map and baselines B0–B4 on the 800 m traces

| | |
|---|---|
| **Date** | 2026-12-29 |
| **Who** | RidmalChamod (code and analysis by Claude Code on request) |
| **Phase** | 2 (task 6, #68) and 3 (task 6, #80) |
| **Git commit** | branch `feat/80-isd800-baselines` on `9268707` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0017 |

### Question
How good are the simple methods of [EXP-009](#exp-009--simple-baselines-b0b4-on-the-a3-labels) on the working layout (38
sites, 11 edge servers), and what is left for the HMM to improve?

### Setup
- 180 trips and answer key of [EXP-010](#exp-010--800-m-traces-180-trips-and-the-a3-check): 441 migrations. Metrics and
  preparation rule of [0017](decisions.md#0017--metrics-and-baselines-for-the-decision-layer).
- Whole seeds held out (6 seeds). B4 learns its road speeds **and** its road → site map on the other five seeds
  (`--holdout-speeds`; at 1732 m the speeds came from all trips). B3's window: 30 s for every held-out seed.
- Commands: [data.md §12](data.md#12-rebuild-everything-for-another-tower-layout).

### Results
**Road graph:** route right on 180/180 trips; ETA error median 5.8 s, 90 % within 17.6 s (1732 m: 5.6 / 17.0 s).

**Metrics of 0017** (interruption = seconds per trip for four test preparation times):

| Method | Preparations | Wasted | Missed | Lead (median) | 5 s | 10 s | 20 s | 30 s |
|---|---|---|---|---|---|---|---|---|
| B0 A3 only | 0 | – | 100 % | 0 s | 12.25 | 24.50 | 49.00 | 73.50 |
| B1 nearest tower | 1,088 | 59.5 % | 0 % | 22 s | 0.07 | 2.46 | 12.29 | 24.90 |
| B2 strongest signal | 1,107 | 60.2 % | 0 % | 19 s | 0.23 | 2.08 | 11.35 | 25.76 |
| B3 A3 trend | 619 | 29.7 % | 1.4 % | 12 s | 0.57 | 4.35 | 18.57 | 38.86 |
| **B4 road graph** | 650 | 32.9 % | 1.1 % | 51 s | 0.23 | 0.58 | 2.19 | 5.69 |
| Perfect | 441 | 0 % | 0 % | 58 s | 0.03 | 0.14 | 1.26 | 3.96 |

**Scoring tool, next edge server / next site:**

| Method | Seen | Right | Time error (median) | False alarms |
|---|---|---|---|---|
| B1 nearest tower | 83.1 / 100 % | 60.0 / 54.8 % | – | 79.6 / 100 % |
| B2 strongest signal | 84.0 / 99.5 % | 53.6 / 41.3 % | – | 79.2 / 99.9 % |
| B3 A3 trend | 39.7 / 46.0 % | 70.2 / 64.6 % | 5.4 / 6.4 s | 1.5 / 2.0 % |
| **B4 road graph** | 90.7 / 97.3 % | 97.5 / 90.2 % | 3.2 / 3.4 s | 5.8 / 6.1 % |

- **Hospital (`E-H`):** all 179 migrations are prepared by B1–B4, none wasted. So all of B4's waste is on the other edge
  servers: 214 of 471 preparations (45 %).
- **Off-peak / peak (B4):** wasted 33.9 / 32.0 %, missed 0 / 2.2 % (5 migrations).
- **Speeds:** with speeds learned on all trips instead, B4's 0017 metrics are the same.

**Where B4's waste comes from.** In 194 of the 214 wasted preparations (91 %) B4 predicts the edge server the ambulance
**left at most 5 s before**. Likely reason: the map has one site per road, but A3 can switch in the middle of one, so
just after a switch the current road still belongs to the old site. Half of these predictions last 2 s or less.

Two simple filters on B4, to see how much this matters (**values chosen on the same trips, so not a baseline**):

| B4 with | Preparations | Wasted | Missed | 5 s | 10 s | 20 s | 30 s |
|---|---|---|---|---|---|---|---|
| nothing (as above) | 650 | 32.9 % | 1.1 % | 0.23 | 0.58 | 2.19 | 5.69 |
| no return to an edge server left ≤ 10 s ago | 458 | 4.8 % | 1.1 % | 0.32 | 0.91 | 2.95 | 7.11 |
| prediction held for 3 s in a row | 527 | 17.8 % | 1.8 % | 0.28 | 0.70 | 2.72 | 6.67 |

### Conclusion
1. **800 m is a harder test than 1732 m:** next site right 90.2 % instead of 98.3 %, and signal-only methods (B1–B3)
   warn too late for preparation times of 20 s and more.
2. **B4 is still the one to beat,** close to perfect on interruption.
3. **B4's waste is mostly an artefact, not a prediction problem.** One rule takes it from 33 % to 5 %. An HMM that only
   beats plain B4 on waste would prove little. **To decide in #74:** add "B4 + no quick return" as a baseline (its
   value tuned on the training seeds).
4. **Limits:** synthetic layout, all ambulances follow the shortest route the road graph also uses, preparation times
   are test values (0007).

---

## EXP-007 — HMM vs baselines B0–B4b, held-out seeds, both layouts

| | |
|---|---|
| **Date** | 2026-12-30 |
| **Who** | Dilumi26 (code and analysis by Claude Code on request) |
| **Phase** | 3 (task 5b, #79, and task 6, #80) |
| **Git commit** | branch `exp/79-exp007` on `80fa72e` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0018 |

**Provisional:** 180 trips per layout, a synthetic layout, preparation times are test values and the switch time is 0
([0007](decisions.md#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed)). Re-run when the trip count and these values are final.

### Question
Does the HMM predict the next site and the next edge server better than the simple methods (B0–B3), the road graph (B4)
and the road graph with "no quick return" (B4b, [0018](decisions.md#0018--hmm-design-choices-for-the-next-site-predictor))?
How often does it give false alarms, and what does it add when the road graph is wrong?

### Setup
- Answer key, metrics and preparation rule of [0015](decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2)
  and [0017](decisions.md#0017--metrics-and-baselines-for-the-decision-layer): A3 3 dB / 0 s; real moves only (visits under
  10 s ignored); a migration is a change of edge server; prepare at probability ≥ 0.6 within 60 s.
- **800 m:** 38 sites, 11 edge servers, 180 trips (seeds 1–3 off-peak, 4–6 peak), 441 migrations (179 to the hospital's
  `E-H`). **1732 m:** 7 sites, one edge server each, 180 trips (seeds 1–3), 178 migrations.
- **Whole seeds held out** (6 folds at 800 m, 3 at 1732 m). Everything learned is learned on the other seeds: road → site
  map, road speeds (new: `--holdout-speeds` for B4 and the HMM), transitions, HMM beta and road_ratio, B3's window, B4b's
  window.
- **B4b** (new, `scripts/sim/predict_b4b.py`): B4, minus predictions of the edge server the ambulance left at most w s
  ago (live A3 serving site). w from `configs/baselines.json` by f1 on the training seeds: **10 s** on five 800 m folds,
  7 s on one; 7 s on all 1732 m folds.
- Checks: HMM without the road graph; road graph given a wrong next site on 30 % of the stays (HMM, road graph alone and
  B4b on the same wrong routes); calibration.
- Commands: [data.md §11](data.md#hmm-next-site-predictor) and [§12](data.md#12-rebuild-everything-for-another-tower-layout).
  Raw results (not in git): `results/predictions/`, `results/scores/baselines<tag>_a3*.csv`, `results/scores/stay_forecast_isd800.csv`.

### Results
**Metrics of 0017**, all trips (interruption = seconds per trip, for two test preparation times):

| 800 m | Preparations | Wasted | Missed | Lead (median) | 10 s | 20 s |
|---|---|---|---|---|---|---|
| B0 A3 only | 0 | – | 100 % | 0 s | 24.50 | 49.00 |
| B1 nearest tower | 1,088 | 59.5 % | 0 % | 22 s | 2.46 | 12.29 |
| B2 strongest signal | 1,107 | 60.2 % | 0 % | 19 s | 2.08 | 11.35 |
| B3 A3 trend | 619 | 29.7 % | 1.4 % | 12 s | 4.35 | 18.57 |
| B4 road graph | 650 | 32.9 % | 1.1 % | 51 s | 0.58 | 2.19 |
| **B4b** road graph + no quick return | 459 | 5.0 % | 1.1 % | 51 s | 0.93 | 2.98 |
| **HMM** | 451 | **4.4 %** | 2.3 % | 52 s | 0.76 | 2.61 |
| Perfect | 441 | 0 % | 0 % | 58 s | 0.14 | 1.26 |

| 1732 m | Preparations | Wasted | Missed | Lead (median) | 10 s | 20 s |
|---|---|---|---|---|---|---|
| B0 A3 only | 0 | – | 100 % | 0 s | 9.89 | 19.78 |
| B1 nearest tower | 780 | 77.2 % | 0 % | 61 s | 0.02 | 0.94 |
| B2 strongest signal | 691 | 74.2 % | 0 % | 34.5 s | 0.02 | 0.78 |
| B3 A3 trend | 246 | 31.7 % | 5.6 % | 31 s | 0.70 | 2.76 |
| B4 road graph | 278 | 36.0 % | 0 % | 57 s | 0.02 | 0.30 |
| **B4b** | 196 | **9.2 %** | 0 % | 57 s | 0.02 | 0.37 |
| **HMM** | 204 | 13.7 % | 1.1 % | 58 s | 0.18 | 0.83 |
| Perfect | 178 | 0 % | 0 % | 60 s | 0.02 | 0.30 |

**HMM vs B4b**, paired bootstrap over trips (5,000 draws), HMM minus B4b per trip:

| | Interruption (20 s) | Wasted preparations | Verdict |
|---|---|---|---|
| 800 m | −0.38 s (95 %: −0.83 to +0.06) | −0.017 (−0.056 to +0.017) | about equal |
| 1732 m | +0.46 s (+0.13 to +0.87) | +0.056 (+0.011 to +0.100) | B4b better |

**Scoring tool** (next edge server / next site; at 1732 m both are the same):

| | Seen | Right | Time error (median) | False alarms | Missed |
|---|---|---|---|---|---|
| 800 m B3 | 39.7 / 46.0 % | 70.2 / 64.6 % | 5.4 / 6.4 s | 1.5 / 2.0 % | 2.0 / 4.4 % |
| 800 m B4 | 90.7 / 97.3 % | 97.5 / 90.2 % | 3.2 / 3.4 s | 5.8 / 6.1 % | 1.1 / 3.2 % |
| 800 m B4b | 86.8 / 93.2 % | 98.3 / 90.8 % | 3.2 / 3.4 s | 1.4 / 1.1 % | 1.1 / 5.7 % |
| 800 m HMM | 90.0 / 95.4 % | 98.1 / 91.2 % | 3.2 / 3.3 s | 5.8 / 5.9 % | 2.5 / 5.0 % |
| 1732 m B4 | 96.3 % | 98.3 % | 3.3 s | 3.2 % | 0 % |
| 1732 m B4b | 95.7 % | 98.5 % | 3.3 s | 2.2 % | 0 % |
| 1732 m HMM | 94.4 % | 98.2 % | 3.2 s | 2.6 % | 1.1 % |

**Peak / off-peak and the hospital (800 m):**

| | Off-peak: wasted, missed, 20 s | Peak: wasted, missed, 20 s | To `E-H`: wasted, missed |
|---|---|---|---|
| B4 | 33.9 %, 0 %, 1.52 | 32.0 %, 2.2 %, 2.87 | 0 %, 0 % |
| B4b | 4.6 %, 0 %, 2.11 | 5.4 %, 2.2 %, 3.86 | 0 %, 0 % |
| HMM | 3.7 %, 1.4 %, 1.91 | 5.1 %, 3.0 %, 3.30 | 0.6 %, 1.7 % (3 of 179) |

Peak is harder for every method. All methods but B0 prepare almost every move to the hospital.

**PREPARE / STANDBY tiers of the HMM** (per second; tier from the probability of the predicted site only):

| | 800 m | 1732 m |
|---|---|---|
| PREPARE (prob ≥ 0.6) | 29,765 s (79.1 %) | 20,606 s (56.1 %) |
| – with a time ≤ 60 s: next site right / real move within 60 s | 23,543 s: 90.2 % / 96.0 % | 9,283 s: 97.3 % / 92.6 % |
| – with a time > 60 s: real move within 60 s | 4,710 s: 16.2 % | 5,926 s: 7.0 % |
| – **without a time**: next site right / real move within 60 s | 1,512 s: 55.1 % / 11.3 % | 5,397 s: 95.1 % / 1.2 % |
| STANDBY (0.2–0.6): real move within 60 s | 4,900 s (13.0 %): 12.4 % | 12,014 s (32.7 %): 1.6 % |
| monitor (< 0.2) | 2,982 s (7.9 %) | 4,106 s (11.2 %) |
| Preparations (0017) / wasted | 451 / 20 | 204 / 28 |

False alarms of PREPARE when it says "within 60 s": 4.0 % (800 m) and 7.4 % (1732 m) of those seconds. PREPARE
without a time is mostly not a near move (11.3 % / 1.2 %).

**Checks: what the HMM adds beyond the road graph** (0017, all trips):

| | 800 m: wasted, missed, 20 s | 1732 m: wasted, missed, 20 s |
|---|---|---|
| HMM | 4.4 %, 2.3 %, 2.61 | 13.7 %, 1.1 %, 0.83 |
| HMM without road graph | 8.0 %, 6.3 %, 18.16 | 7.7 %, 12.9 %, 4.13 |
| Wrong route: HMM | **21.9 %**, 16.6 %, **10.18** | **34.4 %**, 20.8 %, **4.83** |
| Wrong route: road graph alone | 48.3 %, 22.4 %, 12.26 | 51.5 %, 28.1 %, 5.74 |
| Wrong route: B4b | 36.0 %, 24.5 %, 13.85 | 39.9 %, 28.1 %, 5.78 |

- **Calibration (800 m):** probability 0.8–1.0: mean 0.96, right 0.89; 0.6–0.8: 0.70 vs 0.65. Below 0.6 the HMM is
  too unsure (0.2–0.4: says 0.34, right 0.60). At 1732 m the low bins have few seconds. File: `results/hmm<tag>_calibration.csv`.
- **Road speeds held out:** the HMM at 800 m before (speeds of all 1732 m trips) 450 / 4.4 % / 97.5 % / 2.66 s, now 451 /
  4.4 % / 97.7 % / 2.61 s; B4 unchanged (650, 32.9 %). The speeds do not change the results.
- **Stay forecast (800 m, Phase 4 columns, [data.md §13](data.md#13-coverage-stays-per-site-and-edge-server)):** next edge server right 93.1 % (road graph 96.2 %);
  stay error median 5.3 s, 90 % within 19.7 s, 70 % within 10 s; server after that right 96.2 %.

### Conclusion
1. **The road graph does most of the work.** Without it the HMM warns too late (lead 11 s at 800 m, 18 s interruption at
   20 s preparation). B1–B3 are far behind on both layouts.
2. **On normal trips the HMM is not better than B4b.** At 800 m the two are about equal (both intervals include 0); at
   1732 m B4b is slightly but clearly better. Both cut B4's waste (33 % → about 5 % at 800 m) for 0.4–0.8 s more
   interruption per trip.
3. **The HMM's value is when the route is wrong, and its probability.** With a wrong next site on 30 % of the stays it
   wastes 21.9 % instead of 48.3 % (road graph) or 36.0 % (B4b) and loses less time. It also gives a probability the agents
   can use; B4b gives none. This supports keeping the HMM as the Network Agent's tool (0018), with B4b as the baseline to
   report next to it.
4. **PREPARE needs a time as well as a probability.** PREPARE seconds without a time, or with a time over 60 s, are rarely
   followed by a move within 60 s. Phase 5 (0020) should trigger on "prob ≥ 0.6 **and** time ≤ 60 s" and treat the rest
   as STANDBY.
5. **Peak traffic is harder** (HMM missed 3.0 % vs 1.4 %), and at 800 m the HMM's misses are a little higher than B4's.
6. **Limits:** synthetic layout; every ambulance drives the shortest route, which is the route the road graph assumes
   (so the wrong-route check is made up); 180 trips; preparation times are test values and the switch time is 0. Re-run
   with more trips and the final values before using these numbers in the thesis.

---

## EXP-015 — Start a preparation at once or wait

| | |
|---|---|
| **Date** | 2027-01-01 |
| **Who** | samadhiniperera (code and analysis by Claude Code on request) |
| **Phase** | 5 (task 7, #116) |
| **Git commit** | branch `feat/116-timing-comparison` on `1dd9a8e` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0020 |

**Provisional:** as EXP-012. The server failures are test cases too: we do not know how often servers fail.

### Question
Is it better to start preparing the chosen server at once, or to wait as in
[0020](decisions.md#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation) (preparation time + 10 s before the move)?
With and without server failures, for all test values.

### Setup
- 180 trips at 800 m × 5 load repeats, `road_next` predictions with held-out road speeds, Phase 5 engine, scores of 0019.
- Two methods choose the server: always move, and B6 with the response time (weights 0.05 / 0 / 0, chosen on all six folds in
  EXP-012).
- Main case of 0019: the AI keeps running on the old server, 30 ms AI, 10 ms delay per area, 20 s preparation, 1 s switch, no 100 ms
  rule.
- All preparation times (5, 10, 20, 30 s) with no failure, with the current server failing and with the target server failing. One
  server fails once in **every** trip of a failure case and stays down. "The AI stops" with all preparation times, without failures.
- One value changed at a time from the main case: switch time 0 and 2 s, 20 % spread of the preparation time, cancel after
  1, 3 and 10 s, 100 ms rule on. Each without a failure and with the current server failing.
- All plays scored for 8 / 30 / 50 ms AI and 5 / 10 / 20 ms per area. B6 itself always decides with 30 and 10 ms.
- "At once" only needs a chosen server: it does not look at the predicted time or at the 0.60 probability (`at_once` in
  `engine.py`). So the two rules differ in more than the waiting time (RidmalChamod, review of #129).
- "Idle": seconds in which the new server is ready but not used yet. Not part of the cost.
- Command: `python scripts/sim/compare_timing.py --jobs 3` (about 30 minutes).

### Results
Main case, per trip. Lower is better.

| Method | Failure | Start | Interruption | Over 100 ms | Wasted | Moves | Idle | **Cost** |
|---|---|---|---|---|---|---|---|---|
| B6, response time | none | at once | 0.72 s | 38.2 s | 0.13 | 0.72 | 22.3 s | **122.1** |
| | | wait | 0.71 s | 38.4 s | 0.11 | 0.71 | 8.6 s | **122.7** |
| | current server | at once | 8.62 s | 32.2 s | 0.12 | 1.02 | 16.7 s | **183.3** |
| | | wait | 9.78 s | 32.1 s | 0.10 | 1.02 | 6.3 s | **194.9** |
| | target server | at once | 2.13 s | 39.7 s | 0.23 | 0.76 | 20.8 s | **141.0** |
| | | wait | 2.18 s | 39.9 s | 0.17 | 0.75 | 8.1 s | **142.2** |
| Always move | none | at once | 2.16 s | 87.6 s | 1.37 | 2.16 | 57.2 s | **286.9** |
| | | wait | 2.16 s | 87.6 s | 1.12 | 2.16 | 20.6 s | **286.6** |
| | current server | at once | 12.39 s | 78.3 s | 1.02 | 2.38 | 37.8 s | **361.1** |
| | | wait | 16.05 s | 76.4 s | 0.87 | 2.38 | 13.2 s | **391.7** |
| | target server | at once | 1.60 s | 91.7 s | 1.36 | 1.20 | 29.2 s | **293.0** |
| | | wait | 1.69 s | 91.6 s | 0.89 | 1.20 | 10.2 s | **293.3** |

Wait − at once, for every preparation time (95 %, paired bootstrap over trips, 5,000 draws). Above 0: waiting is worse.

| Method | Preparation | Idle, no failure | Cost, no failure | Interruption, current server fails | Cost, current server fails |
|---|---|---|---|---|---|
| B6, response time | 5 s | −22.3 s | 0.07 (0.00 to 0.17) | 0.48 s (0.38 to 0.58) | 4.7 (3.8 to 5.8) |
| | 10 s | −19.4 s | 0.16 (0.02 to 0.36) | 0.84 s (0.67 to 1.03) | 8.3 (6.6 to 10.2) |
| | **20 s** | −13.7 s | 0.65 (0.04 to 1.79) | 1.17 s (0.91 to 1.45) | 11.5 (8.9 to 14.3) |
| | 30 s | −8.7 s | −0.03 (−0.23 to 0.17) | 1.13 s (0.88 to 1.42) | 11.2 (8.6 to 14.0) |
| Always move | 5 s | −65.7 s | −0.37 (−0.45 to −0.30) | 1.55 s (1.38 to 1.72) | 12.5 (11.0 to 14.0) |
| | 10 s | −54.7 s | −0.19 (−0.36 to 0.03) | 2.61 s (2.31 to 2.92) | 21.5 (18.8 to 24.4) |
| | **20 s** | −36.6 s | −0.26 (−0.44 to −0.11) | 3.65 s (3.17 to 4.15) | 30.7 (26.6 to 34.9) |
| | 30 s | −21.9 s | −0.09 (−0.36 to 0.24) | 3.29 s (2.80 to 3.78) | 28.2 (24.0 to 32.5) |

- **Target server fails:** waiting adds at most 0.09 s interruption; the cost differs by −0.3 to 1.1.
- **The AI stops, no failure:** always move: waiting costs 0.3 to 5.6 less. B6: 0.3 to 0.9 more, clear only at 5 s.
- **Other AI speeds and delays:** without a failure and without the 100 ms rule, waiting changes the time over 100 ms by at most
  0.4 s per trip.

Checks at 20 s, cost wait − at once:

| Changed value | B6, no failure | B6, current server fails | Always move, no failure | Always move, current server fails |
|---|---|---|---|---|
| None (main case) | 0.65 | 11.5 | −0.26 | 30.7 |
| Switch time 0 / 2 s | 0.67 / 0.63 | 11.5 / 11.5 | −0.25 / −0.27 | 30.6 / 30.7 |
| Preparation time spread 20 % | 0.25 | 9.4 | −0.08 | 24.1 |
| Cancel after 1 / 3 / 10 s | 0.67 / 0.66 / 0.65 | 11.9 / 11.6 / 11.4 | −0.24 / −0.25 / −0.13 | 31.3 / 31.0 / 29.8 |
| 100 ms rule on | 0.65 | 11.5 | −2.58 | 20.3 |

- The 100 ms rule changes nothing for B6, which already looks at the response time (no plan rejected). For always move it lowers the
  cost from 286.6 to 216.7 (wait).
- **Patient history:** when the current server fails, the history has to come from the ambulance's own copy (0020, #121) 0.47 times
  per trip with waiting and 0.40 with at once (B6); 0.74 and 0.57 (always move). The time to send it is not counted.

**Checks:** without a failure, waiting gives the 286.6 (always move) and 122.7 (B6) of EXP-012. On the same predictions, all 900 runs of B6
are the same as with `tune_baselines.py`. Always move with the current server failing gives the same interruption, wasted
preparations and moves with `score_runs.py`.

### Conclusion
1. **Without a failure, both are about equal in cost.** Waiting keeps a server reserved for much less time: 62 % less idle time with B6,
   64 % with always move (20 s preparation).
2. **When the current server fails, starting at once is clearly better:** 1.2 s less interruption per trip with B6, 3.7 s with
   always move, because a server is more often already prepared. It is better for every preparation time.
3. Waiting does not protect the patient better in any case with a failure. Its only gain is less reserved server time, which the
   cost of 0019 does not count.
4. **Waiting stays the main rule of 0020, and both are reported.** By the cost alone it would not: with B6, at once costs less with
   and without a failure. With always move, at once is better when the current server fails in more than about 0.8 % of the trips
   (0.26 ÷ (0.26 + 30.7); Dilumi26, review of #129). The reason to wait is that a reserved server cannot serve other ambulances,
   which our simulation does not include: with B6 at 20 s, at once reserves 13.7 s more on every trip without a failure.
5. The price of a failure is mostly the preparation from the start: with B6, 2.9 s interruption at 5 s preparation and 12.6 s at 30 s
   (at once). A short preparation time helps more than the start rule.

### Limits
- A failure in every trip is much more than in real life. These rows show what one failure costs, not an average day.
- B6's weights were tuned with waiting, in the main case without failures.
- The preparation, switch and failure values are test values until the Docker test (#109).
- Only the road graph's predictions, and all 180 trips follow the planned route (#111).
- Values were changed one at a time, not in every combination.

---

## EXP-016 — Predictions and simple methods on detours and hospital changes

| | |
|---|---|
| **Date** | 2027-01-02 |
| **Who** | Dilumi26 (code and analysis by Claude Code on request) |
| **Phase** | 4 (task 10, #111) |
| **Git commit** | branch `feat/111-offroute-results` on `810571d` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0021 |

**Provisional:** as EXP-012. Only 50 trips, one seed per kind, off-peak traffic.

### Question
How do the predictors and the simple methods do when the ambulance leaves the planned route? And does it help when the road
graph is told about the new hospital?

### Setup
- 30 detour trips (seed 7) and 20 hospital-change trips (seed 8) at 800 m, A3 3 dB / 0 s (data.md §15, #127, #133).
- **Nothing learned on these trips.** Road speeds, the road → site map, the HMM's transitions, beta and road ratio are learned on all
  180 normal trips (`predict_hmm.py --test-traces`, beta 0.01, road ratio 1.5). B4b uses the 10 s the normal trips chose on five of
  six folds. B6 keeps the weights of EXP-012.
- **Never told:** the road graph always leads to Gate 1. It finds the shortest way there from wherever the ambulance is, so a detour
  is "seen" once the ambulance is on it. **Told** (hospital changes only): from the second the ambulance leaves the route to Gate 1,
  the road graph leads to the second hospital (`--told`). All 20 trips end on that road.
- Predictors scored with the 0017 measures (`score_baselines.py --only-pred`). Methods played with the main case of EXP-012
  (`score_offroute.py`): 5 load repeats, Phase 5 engine, 20 s preparation, 1 s switch, no 100 ms rule.
- The Network Agent's rules (data.md §16) on the same predictions.

### Results
Predictors. Interruption: seconds per trip with 20 s preparation.

| Trips | Predictor | Wasted | Missed | Lead (median) | Interruption |
|---|---|---|---|---|---|
| Normal (EXP-011, EXP-014) | Road graph | 32.9 % | 1.1 % | 51 s | 2.2 s |
| | B4b | 5.0 % | 1.1 % | 51 s | 3.0 s |
| | HMM | 4.4 % | 2.3 % | 52 s | 2.6 s |
| Detour | Road graph | 31.4 % | 2.1 % | 39 s | 5.1 s |
| | B4b | 17.7 % | 3.1 % | 36 s | 8.8 s |
| | HMM | 18.2 % | 6.2 % | 39 s | 11.3 s |
| Hospital change, never told | Road graph | 40.8 % | 15.9 % | 14 s | 28.2 s |
| | B4b | 40.0 % | 28.4 % | 13 s | 38.1 s |
| | HMM | 42.2 % | 33.0 % | 11 s | 42.8 s |
| Hospital change, told | Road graph | 26.5 % | 18.2 % | 24 s | 24.5 s |
| | B4b | 21.8 % | 30.7 % | 19 s | 34.4 s |
| | HMM | 23.3 % | 21.6 % | 16 s | 31.6 s |

Perfect prediction: 1.3 s (normal), 1.6 s (detour) and 6.9 s (hospital change) interruption.

Methods, cost of 0019 per trip (main case). Lower is better. The detours are the same told and never told.

| Method | Normal (EXP-012) | Detour | Hospital change, never told | Hospital change, told |
|---|---|---|---|---|
| Always move | 286.6 | 403.3 | 349.3 | 346.1 |
| Never move | 280.5 | 421.3 | 346.9 | 346.9 |
| Skip short stays | 285.2 | 394.7 | 340.4 | 343.6 |
| B6 fixed mix | 124.2 | 166.8 | 112.7 | 112.5 |
| **B6 with the response time** | **122.7** | **162.7** | **112.4** | **112.3** |

B6 with the response time: 0.81 s interruption and 51.4 s over 100 ms per trip on the detours; 0.70 s and 35.0 s on the hospital
changes. These trips are longer (274 s on average, normal 209 s), so compare methods within a column, not across.

Network Agent rules, right next server:

| Trips | All seconds | Tools disagree | Without the "road graph behind" rule |
|---|---|---|---|
| Normal (data.md §16) | 93.6 % | 59 % (1,039 s) | 43 % |
| Detour | 76.0 % | 67 % (438 s) | 66 % |
| Hospital change, never told | 47.2 % | 48 % (540 s) | 62 % |
| Hospital change, told | 61.5 % | 71 % (544 s) | 86 % |

`road_graph_right_last_move` is false in only 4 of these seconds (detours) and 0 (hospital changes).

### Conclusion
1. **Detours hurt little.** The road graph finds the new way to Gate 1 from wherever the ambulance is: it misses 2.1 % of the
   migrations (normal 1.1 %). But 32 % of the migrations here go back to the server just left (normal 12 %, #133), so B4b and the
   HMM, which drop or doubt that server, waste more (18 % instead of 5 %) and miss more.
2. **A hospital change is the hard case.** Never told, the road graph misses 16 % of the migrations, and the interruption is 28 s
   per trip with 20 s preparation (normal 2 s). Being told cuts the waste from 41 % to 27 % and gives 10 s more warning (lead 14 →
   24 s), but misses no fewer: the road graph is told only when the ambulance turns. Told earlier would help more.
3. **B4b and the HMM are worse than the plain road graph on these trips.** What helps on normal trips (ignoring a quick return)
   hurts when the ambulance really goes back.
4. **For choosing the server, little changes.** B6 with the response time is still the best simple method on both kinds, in the same
   order as on the normal trips, and being told changes its cost by 0.1. B6 moves about 0.7 times per trip, and in the main case the
   AI keeps running on the old server while a preparation is late, so a wrong prediction costs it little.
5. **For the Network Agent (Phase 6, #138, #141):** its rules are right in 76 % (detour) and 47–62 % (hospital change) of the
   seconds. The "road graph behind" rule hurts on hospital changes (62 → 48 %, told 86 → 71 %). The `off_route` alert almost never
   fires, because the road graph is right about the last move even on a detour. `off_route` needs another signal, e.g. "the
   ambulance is on a road that is not on its planned route", which code can check as `--told` does.

### Limits
- 50 trips, one seed per kind, off-peak traffic only. One second hospital.
- "Told" only at the moment the ambulance turns, not earlier.
- LinUCB is not played: it needs the models trained on the normal trips (`train_linucb.py`). Task 7 of Phase 6 (#142) compares all
  methods on these trips.
- Costs per trip depend on the length of the trip and the servers on its way.
- Results in `results/predictions/*_isd800_offroute_a3.csv`, `results/scores/baselines_isd800_offroute_a3*.csv` and
  `results/scores/offroute_methods.csv` (not in git).

---

## Template

```markdown
## EXP-012 — Simple methods for choosing the server, tuned and scored

| | |
|---|---|
| **Date** | 2026-12-31 |
| **Who** | RidmalChamod (code and analysis by Claude Code on request) |
| **Phase** | 4 (task 5, #106) |
| **Git commit** | branch `feat/106-tune-baselines` on `aa53297` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0020 |

**Provisional:** simulated loads, delays and AI speed, synthetic layout, test values for preparation and switch time (0019).

### Question
How good are simple rules at choosing the edge server for the AI? Which one does LinUCB have to beat?

### Setup
- 180 trips at 800 m × 5 load repeats, `road_next` predictions, main case: the AI keeps running on the old server, 30 ms AI, 10 ms
  delay per area, 20 s preparation, 1 s switch.
- Phase 5 engine (0020) without the 100 ms rule and without server failures.
- B5 and B6: candidates in `configs/choosers.json` (5 and 60). One seed left out in turn; the weights with the lowest cost of
  0019 (10 / 3 / 1 / 0.5) on the other five are used on it. If the largest candidate is chosen, one more is tried.
- B6 also with the response time instead of the load (capped at 500 ms), the input LinUCB gets.
- These rules were fixed before the results. Command: `python scripts/sim/tune_baselines.py --jobs 6`.

### Results
Per trip, seeds left out. Lower is better.

| Method | Interruption | Over 100 ms | Wasted | Moves | 95th percentile | **Cost** |
|---|---|---|---|---|---|---|
| Always move | 2.16 s | 87.6 s (42.3 %) | 1.12 | 2.16 | 1,625 ms | **286.6** |
| Never move | 0 s | 93.5 s (44.7 %) | 0 | 0 | 2,149 ms | **280.5** |
| Skip short stays | 1.99 s | 88.0 s (42.5 %) | 0.41 | 1.99 | 1,636 ms | **285.2** |
| B5 signal + load | 1.25 s | 41.2 s (19.8 %) | 3.31 | 1.25 | 788 ms | **140.2** |
| B6 fixed mix | 0.81 s | 38.5 s (18.5 %) | 0.15 | 0.81 | 658 ms | **124.2** |
| **B6 with the response time** | 0.71 s | 38.4 s (18.4 %) | 0.11 | 0.71 | 659 ms | **122.7** |

Differences in cost, paired bootstrap over trips (5,000 draws): B6 − B6 with the response time 1.4 (95 %: 0.2 to 2.7);
B5 − B6 16.0 (11.3 to 20.9); never − B6 156 (140 to 173); always − never 6.2 (−7.9 to 19.8).

Weights chosen: B5 `load_db` 80 on all six folds (160 also tried); B6 move 0.2, signal 0, route 0 on four folds and 0.1 on two;
B6 with the response time move 0.05, route 0, signal 0 on all six.

### Conclusion
1. Moving the AI only because the ambulance moves does not help here: always, never and skipping short stays cost about the same.
2. Looking at the load halves the cost. The time over 100 ms makes up most of it.
3. The signal got weight 0 in B6 every time. So did the distance in B6 with the response time: the response time already
   includes the delay per area (Dilumi26, review of #123).
4. LinUCB has to beat B6 with the response time.

### Limits
- The gain comes from the simulated loads: every server has its own random average (0019). If real servers differ less, it is smaller.
- Only one case. The other values follow in the final comparison (#110).

---

## EXP-013 — LinUCB with the road graph's predictions, against the simple methods

| | |
|---|---|
| **Date** | 2026-12-31 |
| **Who** | RidmalChamod (code and analysis by Claude Code on request) |
| **Phase** | 4 (task 6, #107) |
| **Git commit** | branch `feat/107-linucb`: first version `479170f`, changed reward in the commit after it |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0020 |

**Provisional:** as EXP-012. The reward rule was changed after the first result (agreed by all three, 0019).

### Question
Does LinUCB choose the edge server better than B6 with the response time, the best simple method of EXP-012?

### Setup
- Trips, loads, predictions, main case, engine and scoring as in EXP-012, so the costs can be compared.
- Inputs, learning and exploring values as in [0019](decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4).
  One seed left out in turn; LinUCB learns the other 750 runs once, in 5 random orders, and is frozen on the seed left out.
- With and without the signal as an input. No exploring (0) is only an extra check.
- **Run twice.** First run: a decision is judged until the next decision. Second run: it is judged while the ambulance is in the
  area the decision is about. Nothing else was changed.
- Command: `python scripts/sim/train_linucb.py --jobs 7`, after `tune_baselines.py`.

### Results
Per trip, seeds left out, average of the 5 orders (standard deviation between the orders). Lower is better.

| Method | Interruption | Over 100 ms | Wasted | Moves | **Cost** |
|---|---|---|---|---|---|
| B6 fixed mix (EXP-012) | 0.81 s | 38.5 s | 0.15 | 0.81 | **124.2** |
| **B6 with the response time** (EXP-012) | 0.71 s | 38.4 s | 0.11 | 0.71 | **122.7** |
| LinUCB, first reward rule, with signal | 0.42 s | 53.7 s | 0.20 | 0.42 | **165.7** (4.1) |
| LinUCB, first reward rule, without signal | 0.43 s | 54.3 s | 0.20 | 0.43 | **167.6** (1.5) |
| LinUCB, changed reward rule, with signal | 0.65 s | 39.8 s | 0.17 | 0.65 | **126.6** (1.6) |
| LinUCB, changed reward rule, without signal | 0.65 s | 39.9 s | 0.15 | 0.65 | **126.6** (0.4) |

No exploring: 167.1 and 161.8 with the first rule, 127.0 and 126.7 with the changed one (with and without signal).

Differences in cost, paired bootstrap over trips (5,000 draws), changed rule:

| Difference | Cost | 95 % |
|---|---|---|
| LinUCB with signal − B6 with the response time | 3.8 | 2.5 to 5.2 |
| LinUCB with signal − B6 fixed mix | 2.4 | 0.9 to 4.1 |
| LinUCB with − without signal | −0.05 | −0.6 to 0.5 |

Per seed left out, with signal:

| Seed | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| B6 with the response time | 135.4 | 128.5 | 118.5 | 111.4 | 138.6 | 104.2 |
| LinUCB | 137.5 | 133.5 | 120.7 | 113.6 | 145.9 | 108.1 |
| Exploring value kept | 0.1 | 0.5 | 1 | 1 | 2 | 1 |

- Choices, with signal: first rule stay 83 %, next 5 %, neighbour 12 %; changed rule stay 77 %, next 6 %, neighbour 17 %.
- Cost while learning (changed rule, with signal, per 150 runs): 141.7, 129.6, 124.4, 127.0, 127.0. Most is learned in the first
  50–100 runs.

Cost on the training trips per exploring value, changed rule, average of all seeds and orders (asked by Dilumi26, review of #124).
The value hardly matters:

| Exploring | 0 (check) | 0.1 | 0.5 | 1 | 2 |
|---|---|---|---|---|---|
| With signal | 126.2 | 125.8 | 126.2 | 125.4 | 126.4 |
| Without signal | 125.7 | 125.6 | 125.6 | 126.1 | 125.7 |

**Checks:** B6's rule played through the LinUCB code gives EXP-012's 122.7 again. Four trainings repeated with the same seed gave
identical weights and costs.

### Conclusion
1. LinUCB does not beat the simple rule here. It is about 3 % worse than B6 with the response time, on all six seeds.
2. It does learn from the costs alone, without hand-set weights, to get close to it, and it costs less than half of always or never
   moving (287 and 280).
3. The first rule was the reason for the poor first result: most of the counted seconds were before the switch, so LinUCB saw the
   price of a move but not its benefit.
4. The signal as an input makes no difference, as in EXP-012.
5. More of the same trips would probably not help: the cost is flat after about 100 runs.

### Limits
- The reward rule was changed after seeing the result on these same six seeds, so the second result is not fully independent. The new
  trips (#111) are a fresh test. No more changes to LinUCB before that.
- The intervals cover the trips, not the choice of the six seeds.
- Only the main case, and only the road graph's predictions. The HMM follows in #108, the other values in #110.

---

## EXP-014 — LinUCB and B6 with the HMM's predictions

| | |
|---|---|
| **Date** | 2026-12-31 |
| **Who** | RidmalChamod (code and analysis by Claude Code on request) |
| **Phase** | 4 (task 7, #108) |
| **Git commit** | branch `feat/108-linucb-hmm` on `af3c769` |
| **Architecture version** | v3.2 proposed + decisions 0001, 0003–0020 |

**Provisional:** as EXP-012.

### Question
Do the HMM's predictions and their probability make the choice of the edge server better than the road graph's?

### Setup
- As EXP-012 and EXP-013, with the HMM's next server, time, stay and `pred_edge_prob`. Nothing in LinUCB was changed.
- B6 with the response time gets the HMM's predictions too and is tuned again. Otherwise a gain could come from the HMM or from LinUCB.
- Road speeds held out for both predictors. The road graph's file is identical to the one of EXP-012 and EXP-013.
- Commands: `predict_hmm.py` ([data.md §12](data.md)), then `tune_baselines.py --jobs 7 --pred hmm` and `train_linucb.py --jobs 7 --pred hmm`.

### Results
Cost per trip, seeds left out. LinUCB: average of 5 orders (standard deviation between the orders). Lower is better.

| Method | Road graph | HMM |
|---|---|---|
| Always move | 286.6 | 286.8 |
| Never move | 280.5 | 280.5 |
| Skip short stays | 285.2 | 285.6 |
| **B6 with the response time** | **122.7** | **123.8** |
| LinUCB with signal | 126.6 (1.6) | 125.4 (0.8) |
| LinUCB without signal | 126.6 (0.4) | 125.5 (0.7) |

The four measures with the HMM:

| Method | Interruption | Over 100 ms | Wasted | Moves |
|---|---|---|---|---|
| B6 with the response time | 0.71 s | 38.7 s | 0.08 | 0.71 |
| LinUCB with signal | 0.67 s | 39.5 s | 0.08 | 0.67 |
| LinUCB without signal | 0.66 s | 39.5 s | 0.08 | 0.66 |

Differences in cost, paired bootstrap over trips (5,000 draws):

| Difference | Cost | 95 % |
|---|---|---|
| B6: HMM − road graph | 1.0 | −1.2 to 3.2 |
| LinUCB with signal: HMM − road graph | −1.1 | −3.6 to 1.1 |
| With the HMM: LinUCB with signal − B6 | 1.7 | 1.0 to 2.5 |
| With the HMM: LinUCB without signal − B6 | 1.8 | 0.9 to 2.7 |
| With the HMM: LinUCB with − without signal | −0.1 | −0.7 to 0.5 |

- With the HMM, LinUCB is worse than B6 on all six seeds, by 1.0 to 3.8.
- Usable predictions (within 60 s, at least 60 % sure): 52.5 % of the seconds with the HMM, 58 % with the road graph. When usable, the
  HMM's probability is nearly always high (5 % to 95 %: 0.89 to 0.99).
- What LinUCB learned: the scaled weight of the response time is 0.72 to 0.89 in all three models. Every other input is 0.12 or
  less, the probability at most 0.04.
- B6's weights: move 0.05, route 0, signal 0 on all six folds, the same as with the road graph.
- No exploring (check): 127.2 with and 126.5 without signal.

**Checks:** B6's rule played through the LinUCB code gives the same 123.8 (HMM) and 122.7 (road graph). Four trainings repeated (two per
predictor) gave identical weights. EXP-012's scores come out the same with the changed scripts.

### Conclusion
1. The HMM and the road graph give about the same cost on these trips. Neither difference is clear.
2. LinUCB does not beat B6 with the response time with the HMM either. It is about 1.4 % worse.
3. LinUCB mostly learned one thing: choose the server with the lowest expected response time. B6 has this rule built in. This is
   probably why it is hard to beat here.
4. The probability hardly helps, because it is nearly always high when a prediction is used.

### Limits
- All 180 trips follow the planned route, which suits the road graph. Wrong or changed routes are where the HMM could help: the new
  trips (#111).
- Only the main case. The other values follow in the final comparison (#110).

---

## EXP-NNN — Name

| | |
|---|---|
| **Date** | |
| **Who** | |
| **Phase** | |
| **Git commit** | |
| **Architecture version** | |

### Question
What are we trying to find out?

### Setup
Scenario, method/baseline, parameters, number of trips, random seed, command used.

### Results
Numbers, tables, figures (save figures in `docs/img/`). Where raw results are stored.

### Conclusion
What it means. What we change because of it (link decision records if any).
```
