# Decision records

One section per important decision, numbered in order. Add a new one at the bottom by copying the [template](#template).
Never delete a record; if a decision changes, write a new one and mark the old one *Superseded by NNNN*.

**Every architecture change needs a decision record** (see [architecture.md](architecture/architecture.md#how-to-change-the-architecture)).

These records answer the examiner's favourite question: *"Why did you do it this way?"*

| No. | Title | Status | Date |
|---|---|---|---|
| [0001](#0001--how-the-python-system-connects-to-the-simulators) | How the Python system connects to the simulators | Accepted | 2026-11-29 |
| [0002](#0002--architecture-v31-as-the-working-draft) | Architecture v3.1 as the working draft | Accepted | 2026-11-26 |
| [0003](#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) | Study area: 4 × 4 km box around the National Hospital, Colombo | Accepted | 2026-11-28 |
| [0004](#0004--tower-layout-method-hetnet-grid-driven-by-population) | Tower layout method: HetNet grid driven by population | Accepted (values in 0008) | 2026-11-29 |
| [0005](#0005--radio-model-and-parameters) | Radio model and parameters | Accepted | 2026-11-29 |
| [0006](#0006--agents-decide-the-proactive-preparation-on-every-trip) | Agents decide the proactive preparation on every trip | Accepted | 2026-12-08 |
| [0007](#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed) | L2/L3: measure with real Docker, simulate for experiments, validate on a small Kubernetes testbed | Accepted | 2026-12-08 |
| [0008](#0008--small-cell-layer-values) | Small-cell layer values | Accepted | 2026-12-10 |
| [0009](#0009--ambulance-trip-values) | Ambulance trip values | Accepted (seeds extended by 0016) | 2026-12-10 |
| [0010](#0010--antenna-gain-noise-and-cell-range-expansion) | Antenna gain, noise and cell range expansion | Accepted | 2026-12-10 |
| [0011](#0011--background-load-level) | Background load level | Accepted | 2026-12-10 |
| [0012](#0012--error-model-one-effective-sinr-per-transport-block-miesm) | Error model: one effective SINR per transport block (MIESM) | Accepted | 2026-12-11 |
| [0013](#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set) | Working network: macro only, 1732 m grid (5G-LENA urban set) | Layout replaced by 0016; radio values stay | 2026-12-19 |
| [0014](#0014--road-graph-for-the-decision-engine-sumos-network-via-sumolib) | Road graph for the decision engine: SUMO's network via sumolib | Accepted | 2026-12-20 |
| [0015](#0015--a3-handover-values-and-the-handover-truth-for-phase-2) | A3 handover values and the handover "truth" for Phase 2 | Accepted (values provisional) | 2026-12-28 |
| [0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips) | Working layout: 800 m grid, 11 edge servers, more distinct trips | Accepted | 2026-12-28 |
| [0017](#0017--metrics-and-baselines-for-the-decision-layer) | Metrics and baselines for the decision layer | Accepted | 2026-12-28 |
| [0018](#0018--hmm-design-choices-for-the-next-site-predictor) | HMM design choices for the next-site predictor | Accepted | 2026-12-29 |
| [0019](#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4) | Staying on the current edge server: scoring and test values for Phase 4 | Accepted | 2026-12-29 |
| [0020](#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation) | Phase 5: timing, safety check and backup plan for a preparation | Accepted | 2026-12-30 |
| [0021](#0021--phase-6-how-the-agents-work-and-how-we-test-them) | Phase 6: how the agents work and how we test them | Proposed | 2027-01-02 |

---

## 0001 — How the Python system connects to the simulators

- **Status:** Accepted
- **Date:** 2026-11-25 (updated 2026-11-26; decided 2026-11-29)
- **Decided by:** RidmalChamod (teammates review it in the PR)

### Context
Architecture v3.1 ([decision 0002](#0002--architecture-v31-as-the-working-draft)) uses SUMO + OMNeT++/Simu5G for the simulated world.
Our L4/L5 system is written in Python. How the two are connected is not decided yet.

### Options considered
1. **Full co-simulation:** SUMO + Simu5G run live, the Python decision engine is connected and acts every step.
   + Most realistic; decisions can change the network during a run.
   − Hardest to build; slower runs.
2. **Trace replay:** SUMO + Simu5G produce mobility and RSRP/handover traces for each trip;
   the Python engine replays those traces step by step.
   + Experiments are fast and repeatable; the two halves can be built in parallel.
   − Decisions cannot change the network during a run.
3. **Python-only network model** (as in v3), with SUMO for mobility only.
   + Simplest.
   − Does not use Simu5G (no longer fits: decisions 0004/0005 use Simu5G).
4. **Hybrid** (added 2026-11-29): option 2 for the main experiments, option 1 later only where feedback is needed.
   + Results early, realism added where it matters.
   − Two modes to maintain later.

### Investigation (task A4, 2026-11-29)
- Simu5G's own SUMO example (`simulations/nr/cars`) couples SUMO to Simu5G through **Veins**: Veins' `VeinsInetManager`
  reads the vehicles from SUMO over TraCI every 0.1 s and creates/moves a Simu5G `NrCar` (a 5G UE) for each vehicle.
  Simu5G's "Simu5G_Cars" feature (off by default) enables it.
- [Veins 5.4](https://github.com/sommer/veins/releases/tag/veins-5.4) supports exactly our versions (OMNeT++ 6.4.0, INET 4.7.0, SUMO 1.23–1.28).
- With Simu5G v1.8.1 the example failed: cars created during the run get no data bearer
  (open issue [#316](https://github.com/Unipisa/Simu5G/issues/316)), and a car leaving the road crashes the simulation.
  Cause: Simu5G 1.7's new bearer code only handles UEs present at initialization.
  **Fixed with our own patch** (`sim/patches/simu5g-1.8.1-issue316.patch`, +46 lines): bearer definitions are created for
  a late UE on first use, and the cleanup of a deleted UE checks for already-removed modules.
- Test: the patched `nr/cars` example runs 100 s with 8 cars, 14 handovers, 0 % VoIP loss; the multicell example
  gives identical results with and without the patch ([setup.md §2.9](setup.md#29-veins-connect-sumo-to-simu5g)).

### Decision
**Option 4 — hybrid** (added to the options above): trace replay first, live loop later.
1. **Phases 1–4, trace stage:** SUMO + Veins + Simu5G run the Colombo ambulance trips together and record per-second
   traces (position, serving cell, RSRP/SINR of nearby cells, handovers, delay). The Python decision engine (L4/L5)
   reads these traces. Network and decision parts can be built in parallel.
2. **Later, live loop (only where feedback is needed):** the Python engine connects during the run (e.g. as a second
   TraCI client to SUMO) so decisions can change the simulation.
3. **Coupling:** Veins 5.4 + Simu5G v1.8.1 with our #316 patch (until Simu5G releases a fix).
4. **Fallback** if Veins causes further problems on the Colombo map: run SUMO alone, export the ambulance trajectory,
   and let a normal Simu5G UE follow it (INET `BonnMotionMobility` trace file) — no Veins needed for the trace stage.

### Consequences
- Everyone applies the patch after installing Simu5G ([setup.md §2.9](setup.md#29-veins-connect-sumo-to-simu5g)); remove it when Simu5G fixes #316.
  The cause and the patch were reported upstream as a comment on [issue #316](https://github.com/Unipisa/Simu5G/issues/316) (RidmalChamod, 2026-11-29).
- Phase 1 builds the Colombo Simu5G scenario on top of `nr/cars` (Veins manager + the HetNet layout of 0004/0005).
- Single runs are not enough (EXP-001): trace generation uses several seeds per trip.

### Tool versions
| Tool | Version | Notes |
|---|---|---|
| OMNeT++ | 6.4.0 | WSL `~/simulators` |
| INET | 4.7.0 | |
| Simu5G | v1.8.1 + MediEdge #316 patch | `Simu5G_Cars` enabled |
| Veins | 5.4 (+ veins_inet) | |
| SUMO | 1.28.0 | WSL: PPA; Windows: pip `eclipse-sumo` |
| Python | 3.13.7 (Windows), 3.12.3 (WSL) | |

---

## 0002 — Architecture v3.1 as the working draft

- **Status:** Accepted
- **Date:** 2026-11-26
- **Decided by:** team

### Context
Solution Architecture v3 describes a Python-only simulation. The proposal presentation, made later,
uses SUMO and OMNeT++/Simu5G for the simulated world, Kubernetes for L3 and Docker for L2.
We need one documented "current" architecture to work from.

### Decision
Record two versions:
- **v3:** the original PDF, frozen ([architecture/v3.md](architecture/v3.md)).
- **v3.1:** current working draft = v3 + three changes:
  1. Simulated world: SUMO + OMNeT++/Simu5G connected via TraCI.
  2. L3: Kubernetes in the cloud.
  3. L2: Docker containers on the edge servers.

v3.1 is **not final** and will be revisited in every phase.

### Consequences
- Phase 0 installs OMNeT++/Simu5G and SUMO.
- Open questions remain (study area, Python ↔ simulator link, real vs simulated containers, baselines);
  listed in [architecture.md](architecture/architecture.md#open-questions-for-this-version).

---

## 0003 — Study area: 4 × 4 km box around the National Hospital, Colombo

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** RidmalChamod (teammates review it in the PR)

### Context
All later work (SUMO road network, tower layout, RSRP model, ambulance trips) needs one fixed area.
After the Phase 0 test run, the city was chosen as Colombo around the National Hospital of Sri Lanka
(Phase 0 log, 2026-11-28). The exact box was open (task B2, issue #13).
Requirements: many roads, no sea, a reasonable size, hospital near the middle.

### Options considered
Square boxes centred on the hospital, moved east where needed so they stay at least 150 m from the coastline.
Measured from OpenStreetMap roads (drivable roads, both directions) and the OpenCelliD Sri Lanka file, 2026-11-28:

| Box | Area | Junctions | Road km | Main-road km | Connected | LTE cells | Hospital from W edge |
|---|---|---|---|---|---|---|---|
| 3 × 3 km | 9 km² | 2,014 | 269 | 60 | 87 % | 53 | 50 % |
| **4 × 4 km** | **16 km²** | **3,237** | **462** | **86** | **96 %** | **116** | **43 %** |
| 5 × 5 km | 25 km² | 4,960 | 744 | 121 | 90 % | 126 | 32 % |
| 6 × 6 km | 36 km² | 6,850 | 1,057 | 158 | 92 % | 131 | 24 % |

1. 3 × 3 km: fastest, but trips are at most ~2 km, so few handovers.
2. **4 × 4 km:** dense roads, best-connected network, hospital almost centred, most tower data per km².
3. 5 × 5 / 6 × 6 km: more roads, but slower simulations; the sea forces them east, so the hospital is near the edge; only 10–15 more LTE cells.

### Decision
**4 × 4 km box: N 6.9364, S 6.9002, E 79.8891, W 79.8529** (area name `colombo`). Details in [data.md §1](data.md#study-area).

### Consequences
- All scripts use `--name colombo --bbox 6.9364 6.9002 79.8891 79.8529` (road map B3, tower filter C1).
- The box contains no sea; it contains part of Beira Lake (inland lake).
- OpenCelliD has 0 NR (5G) cells in the box, so the tower layout must be modelled (task C2).
- Changing the box later means re-running every data step: do it only with a new decision record.

---

## 0004 — Tower layout method: HetNet grid driven by population

- **Status:** Accepted (method). Numbers set by [0008](#0008--small-cell-layer-values) (accepted 2026-12-10).
- **Date:** 2026-11-29
- **Decided by:** RidmalChamod (teammates review it in the PR)

### Context
The simulation needs 5G cell sites (gNBs) in the study area ([0003](#0003--study-area-4--4-km-box-around-the-national-hospital-colombo)).
OpenCelliD ([data.md §2](data.md#2-tower-sites-opencellid)) cannot give site positions:
- 0 NR (5G) cells; 119 LTE cells, all with estimated positions (median 4 samples).
- The points lie **along a few roads** (they are averages of where phones measured, not tower positions):
  nearest-neighbour distance only ~100–120 m, and the east half of the box is almost empty.
- It does show the real network **density**: LTE sites in the west half, per operator:

| Operator | Sites (west half) | Density | Same density as a hex grid with spacing |
|---|---|---|---|
| Dialog | 31 | 3.9 / km² | ~550 m |
| Mobitel | 28 | 3.5 / km² | ~575 m |
| Hutch | 20 | 2.5 / km² | ~680 m |

Real networks are not uniform: crowded areas have more sites, quiet areas fewer, and some areas have no 5G yet.

### Options considered
1. OpenCelliD positions directly — real data, but positions are measurement trails, east half empty.
2. OpenCelliD + grid sites to fill gaps — keeps the wrong positions, mixes two methods.
3. Regular hexagonal grid with a 3GPP TR 38.901 spacing (UMa 500 m / UMi 200 m) — standard and comparable, but uniform.
4. Regular grid with the spacing taken from OpenCelliD density (~550 m) — calibrated, but a non-standard number from rough data.

For "crowded", three demand proxies were compared on a 250 m grid ([data.md §4](data.md#4-demand-data-worldpop-population)):
WorldPop 2020 population, OSM buildings, OSM shops/offices/amenities. They disagree (correlation −0.16 to 0.13):
population = where people live; buildings depend on how completely volunteers mapped; POIs = daytime activity.

### Decision
**Heterogeneous network (HetNet) layout, single operator:**
1. **Macro layer:** regular hexagonal grid over the whole box, with the 3GPP spacing of the scenario chosen in Q4 (task C3).
2. **Small-cell layer:** extra small sites only in high-demand zones, where demand = **WorldPop 2020 population** (constrained, 100 m).
3. **5G gaps (optional):** some macro sites are 4G-only, so not every place has 5G.
4. **Baseline scenario:** the uniform macro grid alone is kept for comparison in experiments.

OpenCelliD is used only as a density sanity check, not for positions.

### Still open (decide in Step 9 / Phase 1, with sources)
All settled: macro spacing and small-cell type in [0005](#0005--radio-model-and-parameters), the rest in
[0008](#0008--small-cell-layer-values) (accepted 2026-12-10).
- Macro spacing and small-cell type (from the 3GPP scenario, decision Q4).
- What counts as "high demand" (threshold) and how many small cells.
- Share and placement of 4G-only sites (5G gaps).
- Sectors per site.

### Consequences
- Site positions are synthetic: state this as a limitation in the thesis, supported by the OpenCelliD density check.
- WorldPop shows night-time (residential) population from 2020; daytime crowds (OSM shops/offices) could be tested later as a sensitivity experiment.
- A layout script (grid + demand) is needed in Phase 1.
- Macro spacing and small-cell type are now set by [0005](#0005--radio-model-and-parameters): UMa 500 m macro grid, UMi small cells.

---

## 0005 — Radio model and parameters

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** RidmalChamod, with values proposed by Claude Code on request (teammates review it in the PR)

### Context
RSRP is model-based: no drive test (Phase 0 log, 2026-11-28). Simu5G computes signal strength, SINR and handovers with
3GPP TR 38.901. Decision 0004 chose a HetNet layout (macro grid + small cells) but left the scenario and values open.
The project's research focus is the **decision engine** (L4), so the radio model only has to be **standard and believable**;
values are standard 3GPP assumptions, chosen also for simulation speed.

### Options considered
- Scenario: UMa (macro), UMi street canyon (small cells), RMa (rural, not a city). → UMa + UMi fits the HetNet of 0004.
- Bandwidth: real 100 MHz (273 RBs) vs 20 MHz (51 RBs, ~5× faster, matches the 3GPP calibration setup). → 20 MHz.
- gNB power: TR 38.901 calibration values (for 20 MHz) vs the same power density scaled to 100 MHz. → calibration values.

### Decision

**Spectrum** (one operator)
| Parameter | Value | Simu5G | Source |
|---|---|---|---|
| Operator / band | Dialog, 3400–3500 MHz (5G, 3.5 GHz band) | — | Dec 2025 auction: Dialog and SLT-Mobitel 100 MHz each at 3.5 GHz ([FT.lk](https://www.ft.lk/front-page/Govt-raises-about-Rs-10-b-from-5G-spectrum-auction-Dialog-SLT-Mobitel-secure-licences/44-785838), [TelecomTV](https://www.telecomtv.com/content/5g/5g-arrives-in-sri-lanka-54568/)) |
| Carrier frequency | 3.45 GHz | `carrierFrequency = 3.45GHz` | centre of Dialog's block |
| Bandwidth (simulated) | 20 MHz, 30 kHz subcarrier spacing, 51 RBs | `numerologyIndex = 1`, `numBands = 51` | 3GPP TS 38.101-1 (Table 5.3.2-1); TR 38.901 Table 7.8-1 uses 20 MHz |

**Layout and channel model** (3GPP TR 38.901 v16.1.0, [ETSI copy](https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/16.01.00_60/tr_138901v160100p.pdf))
| Parameter | Macro (UMa) | Small cell (UMi street canyon) | Simu5G | Source |
|---|---|---|---|---|
| Path loss model | TR 38.901 | TR 38.901 | `pathLossType = "Tr38901"` | Simu5G NR default |
| Scenario | Urban macro | Urban micro | `scenario = "URBAN_MACROCELL"` / `"URBAN_MICROCELL"` | Table 7.2-1 |
| Site spacing (ISD) | 500 m | in high-demand zones (0004) | layout script | Table 7.2-1 |
| gNB height | 25 m | 10 m | `nodebHeight` | Table 7.2-1 |
| Sectors per site | 3 | 3 | layout script | Table 7.2-1 |
| Min. gNB–UE distance | 35 m | 10 m | layout script | Table 7.2-1 |
| gNB transmit power | 49 dBm | 44 dBm | `eNodeBTxPower` / `microTxPower` | Table 7.8-1 (20 MHz) |
| Shadowing σ (LOS / NLOS) | 4 / 6 dB | 4 / 7.82 dB | `shadowing = true` | Table 7.4.1-1 |
| LOS / NLOS | dynamic, by 3GPP LOS probability | same | `dynamicLos = true` | TR 38.901 §7.4.2 |
| Fading | Jakes (moving vehicle) | same | `fading = true`, `fadingType = "JAKES"` | Simu5G default |
| Interference from other cells | on (DL and UL) | same | `downlinkInterference = true`, `uplinkInterference = true` | needed for realistic SINR (Simu5G default is off) |

**Ambulance UE**
| Parameter | Value | Simu5G | Source |
|---|---|---|---|
| Transmit power | 23 dBm (power class 3) | `ueTxPower` | TS 38.101-1 §6.2.1 |
| Noise figure | 9 dB | `ueNoiseFigure` (declared with unit dBm in Simu5G) | TR 38.901 Table 7.8-1 |
| Antenna height | 1.5 m | `ueHeight` | TR 38.901 Table 7.4.1-1 (range 1.5–22.5 m) |
| Outdoors | yes | `insideBuilding = false` | ambulance on the road |

**Kept at Simu5G defaults** (source still to confirm, e.g. against ITU-R M.2412, in Phase 1)
| Parameter | Value | Simu5G |
|---|---|---|
| gNB antenna gain | macro 18 dBi, micro 5 dBi | `antennGainEnB`, `antennGainMicro` |
| UE antenna gain | 0 dBi | `antennaGainUe` |
| gNB noise figure | 5 dB | `bsNoiseFigure` |
| Cable loss | 2 dB | `cableLoss` |

### Consequences
- Throughput is lower than a real 100 MHz carrier (20 MHz simulated); RSRP and handover behaviour are not affected by bandwidth.
- No Colombo measurements: state "standard 3GPP assumptions, not calibrated" as a limitation in the thesis.
- Interference must be switched on explicitly (Simu5G default: off). *Correction (2026-11-29, EXP-001):* an earlier
  version of this record said the high SINR (40–60 dB) in the Phase 0 example came from interference being off. That was
  wrong: the example already had it on. The SINR is high there because of light load, only 2 cells and the 18 dBi default
  antenna gain ([EXP-001](experiments.md#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay)). Check SINR levels in the Colombo layout in Phase 1.
- Phase 1 writes these values into the Simu5G `omnetpp.ini` of the Colombo scenario (check each parameter's unit in its NED file).

---

## 0006 — Agents decide the proactive preparation on every trip

- **Status:** Accepted
- **Date:** 2026-12-05 (proposed); accepted 2026-12-08
- **Decided by:** team (proposed by RidmalChamod)

### Context
The problem we solve: a **medical AI service built by someone else** (e.g. a hospital or government) monitors the patient
and advises the paramedics. It must run at the **edge**, because the cloud is too slow. As the ambulance moves, the edge
changes, so the service must be **prepared at the next edge before the ambulance arrives**, with no interruption.
Other services (e.g. a doctor–patient video call) must not drop either. We do not build the medical AI; we build the
infrastructure that keeps it running.

Architecture v3 already answers this problem (proactive preparation, minimal interruption). In v3 the L4 algorithms
(HMM, LinUCB, trigger) make the preparation decisions, and the L5 agents are invoked only on exceptions E1–E10
(2–5 times per trip). The research focus is the agent layer, so the question is whether the agents should decide routinely.

### Options considered
1. **Keep v3 as written:** algorithms decide; agents only on exceptions.
   + Fast, deterministic. − Agents play a small part in the main result.
2. **Agents decide alone:** no algorithms.
   − LLMs are weak at probabilities and numbers; no tools to check the facts.
3. **Hybrid: agents decide on every trip, using the algorithms as tools.** The Network Agent uses the HMM (next gNB) and ETA,
   the Resource Agent checks edge load and GPU, the Coordinator decides which edge to prepare and when.
   + Agents are central, decisions rest on the algorithms' numbers. − More agent calls per trip.

### Decision
**Option 3.** No change to the v3 layers.
- The agents decide **which edge to prepare, for which upcoming gNB, and when**, on every trip; the L4 algorithms are their tools.
- The agents can live anywhere (cloud or edge): the decisions are made seconds ahead (preparation takes several seconds,
  dwell time per cell ≥ 15 s), so LLM response time (~0.2–2 s) is acceptable.
- The network still performs the handover itself (A3); the agents decide the preparation, not which gNB the ambulance connects to.
- v3's safeguards stay: hard-constraint validator on every Coordinator plan, safe fallback (algorithm choice or on-board model), decision logger.

### Consequences
- Evaluation compares: no preparation · algorithms only (v3 method F) · **agents + algorithms (proposed)**.
- Agents need training data per decision type (v3: 2,500 oracle-labelled examples per agent from the simulation).
- Experiments use fixed settings (e.g. temperature 0) and several seeds, because LLM output can vary.
- Whether this is a new architecture version (v3.2) is for the team to decide.
- **Names (2026-12-08):** v3's own L5 "Medical Agent" is renamed the **Triage Agent**: it judges how urgent the patient is
  (CRITICAL / ELEVATED / STABLE) and grades each trip's decisions. The third-party service is the **Medical AI service**.
  "Medical Agent" is no longer used for our own agent.
- Open, to discuss separately:
  - The third-party service is a black box with state (patient context), so v3's model-variant selector may not apply.
  - Video-call continuity is not yet a metric.

---

## 0007 — L2/L3: measure with real Docker, simulate for experiments, validate on a small Kubernetes testbed

- **Status:** Accepted
- **Date:** 2026-12-08
- **Decided by:** team; confirmed by the supervisor on 2026-12-08 (outside the repository; recorded by RidmalChamod)

### Context
Architecture v3.1 ([decision 0002](#0002--architecture-v31-as-the-working-draft)) puts **Docker** on the edge servers (L2) and
**Kubernetes** in the cloud (L3), but leaves open whether they run for real or as simulated timing
([architecture.md](architecture/architecture.md#open-questions-for-this-version), question 3).
The edge workload is the third-party Medical AI service ([0006](#0006--agents-decide-the-proactive-preparation-on-every-trip)).

Problems with real Docker/Kubernetes in the main experiments:
- **Two clocks:** SUMO/Simu5G run in simulated time, containers in real time. If the simulation runs faster than real time,
  every preparation looks too late; if slower, every preparation looks instant. Results would be wrong.
- **Scale:** e.g. 50 trips × 15 scenarios × 9 methods × 5 seeds ≈ 33,750 trips; at ~10 min real time each ≈ 5,600 hours.
  (Rough example with v3's lists; the real numbers are still open.)
- **Hardware:** v3 assumes 6 edge servers with 8–16 GB GPUs; the team has laptops (one with 8 GB RAM).
- **Realism on one machine:** transfers between "edges" go through memory and images get cached, so timings are too fast.
- **Repeatability:** real timings vary run to run, so methods cannot be compared under identical conditions.
- **Moving a running service:** Kubernetes restarts containers elsewhere; moving a running, stateful GPU container needs
  checkpoint/restore tools that are new and limited, a research topic of its own.
- **No real service:** the third-party Medical AI service is not available; a stand-in container is needed anyway.
- **Effort:** a GPU Kubernetes cluster can take 2–4 weeks to set up, time taken from L4/L5 (our contribution).

### Options considered
1. **Real Docker + Kubernetes for all experiments** — most realistic in principle; all the problems above.
2. **Simulated L2/L3 only, with timings from the literature** — fast and repeatable; timings not our own, no proof of realism.
3. **Measure once with real Docker, simulate for the experiments, validate on a small real testbed** — realistic timings,
   fast repeatable experiments, and evidence that the simulation matches reality.

### Decision
**Option 3**, in four steps:
1. **Measure (real Docker, once):** a stand-in Medical AI service container (~3 GB image, uses the GPU, holds patient state).
   On a GPU machine, measure each step about 20 times: image pull, load, GPU initialisation, warm-up, state save and restore.
   Record mean and spread (the spread feeds σ_prep_time of v3's risk-aware trigger). *Changed in #109 (2027-01-02):* the image
   pull is measured 3 times and calculated for other networks, because it mostly measures the internet connection.
2. **Simulate (all experiments):** L2/L3 are a simulated lifecycle in Python on the simulation clock
   (v3 states: PULLING → LOADING → GPU_INIT → WARMING_UP → READY, plus state transfer), using the measured times.
3. **Validate (real Kubernetes, small):** two nodes as Edge E1 and E2; run about 5–10 trips in real time, with our agents
   sending PREPARE; compare the real interruption times with the simulated ones.
4. **Demo (optional):** the same two-node setup shows one live preparation and handover.

### Consequences
- No extra phase: measurement (~1 week) in Phase 4–5; the simulated lifecycle in Phase 5 (the "prepare" step);
  validation (~1–2 weeks) and demo in Phase 7. Add these tasks when those phase plans are written.
- Needs access to **GPU machines** (lab PCs or cloud credit) for steps 1 and 3: ask the faculty early.
- Thesis: state that L2/L3 are simulated with measured timings and validated on a small testbed; the stand-in container is a
  limitation (the real service may differ in size and start-up time).
- Answers open question 3 in [architecture.md](architecture/architecture.md#open-questions-for-this-version).

---

## 0008 — Small-cell layer values

- **Status:** Accepted
- **Date:** 2026-12-09 (proposed); accepted 2026-12-10
- **Decided by:** team (proposed by Dilumi26)

### Context
[0004](#0004--tower-layout-method-hetnet-grid-driven-by-population) chose a HetNet layout (macro grid + small cells
where population is high) but left four values open: sectors per site, the "high demand" threshold, the number of
small cells, and the share of 4G-only sites. [0005](#0005--radio-model-and-parameters) fixed the macro grid
(UMa, 500 m) and the small-cell type (UMi). The macro grid alone gives 67 sites × 3 sectors = 201 cells.

WorldPop 2020 in the study area ([data.md §4](data.md#4-demand-data-worldpop-population)), summed into 250 m cells (256 cells; computed by the layout script):

| Threshold (people/km²) | Cells above it | Share of all people in them |
|---|---|---|
| P75: 15,600 | 64 | 58 % |
| P80: 18,200 | 52 | 51 % |
| P85: 21,000 | 39 | 41 % |
| **P90: 26,900** | **26** | **30 %** |
| P95: 30,300 | 13 | 17 % |

Total ~176,000 people; median 7,400/km², max 54,400/km².

### Options considered
1. **3GPP HetNet density:** 2–4 small cells per macro sector (3GPP TR 36.814) or 3 micro sites per macro site
   (3GPP TR 38.913, dense urban). Standard, but ~220–900 small cells in our box: far too slow for Simu5G on our
   laptops (Phase 1 risk), and spread everywhere instead of where people are.
2. **Small cells only in population hotspots**, as in the 3GPP small-cell studies (3GPP TR 36.872: small cells
   in hotspot areas). Threshold options:
   - P75: over half the box gets small cells, so it is no longer a hotspot layer.
   - **P90:** ~10 % of the area holding 30 % of the people.
   - P95: only 13 cells; leaves out much of the dense north and north-east.

### Decision
| Value | Choice | Source |
|---|---|---|
| Sectors per site | 3 (macro and small cells) | [0005](#0005--radio-model-and-parameters), TR 38.901 Table 7.2-1 |
| Hotspot threshold | 250 m cells with ≥ P90 population density (≈ 26,900 people/km²) | WorldPop 2020; own choice (table above) |
| Small-cell spacing | ≥ 200 m between small cells | UMi ISD, TR 38.901 Table 7.2-1 |
| Small cell to macro site | ≥ 75 m | TR 36.814 (minimum macro–pico distance) |
| Number of small cells | At most one UMi site per hotspot cell, placed from the most populated cell down while the spacing rules hold: **25 small sites (75 cells)**; 1 hotspot cell skipped by the spacing rules | layout script |
| 4G-only sites | 0 % (all sites 5G); the site list keeps a `tech` column so 5G gaps can be tested later | No public data on Dialog's 5G coverage (launched Dec 2025) |

The threshold, spacing and 4G-only share are parameters of the layout script, so they can be changed without
changing the method.

### Consequences
- Fewer small cells than the 3GPP HetNet studies: state as a limitation in the thesis; a denser layout (P75/P80)
  can be run later as a sensitivity experiment.
- Small cells follow night-time (residential) population, as in 0004.
- Result: HetNet 92 sites / 276 cells (67 macro + 25 small); baseline 67 sites / 201 cells. Macro density 4.2 sites/km²
  (OpenCelliD check: Dialog 3.9 sites/km² in the west half, [0004](#0004--tower-layout-method-hetnet-grid-driven-by-population)).
- The layout script (`scripts/sim/tower_layout.py`, task 1, #40) implements these rules and exports `towers_hetnet.csv` and `towers_uniform.csv`.
- When accepted, mark 0004 as "Accepted" (values now set by 0008).

---

## 0009 — Ambulance trip values

- **Status:** Accepted; seeds extended by [0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)
- **Date:** 2026-12-09 (proposed); accepted 2026-12-10
- **Decided by:** team (proposed by Dilumi26)

### Context
Phase 1 task 3 ([#42](https://github.com/RidmalChamod/MediEdge-AI/issues/42)) generates the ambulance trips that
task 4 turns into per-second 5G traces. Open values (phase-1 plan): number of trips and seeds, background traffic
level, time of day, ambulance right of way. "Done when": all trips reach Gate 1 with no stuck vehicles.

Measured with `scripts/sumo/make_ambulance_trips.py` on the Colombo network (after the Lipton Circus fix,
[data.md §1](data.md#known-issues)), 30 trips × 3 seeds per level:

| Background (one new car every …) | Cars | Background avg speed | Ambulances arrived | Ambulance travel (median, max) | Teleports |
|---|---|---|---|---|---|
| 4 s (3 seeds) | ~960 | 35 km/h | 90/90 | 3.1 min, 6.6 min | 1 (0.03 %) |
| 2 s (3 seeds) | ~1,910 | 34.5 km/h | 90/90 | 3.2 min, 6.6 min | 4 (0.07 %) |
| 1.5 s (seed 1) | ~2,500 | 34 km/h | 30/30 | 3.6 min, 7.1 min | 1 |
| 1 s (seed 1) | ~3,640 | 32 km/h | 30/30 | 3.9 min, 7.0 min | 31 (jams) |

Before the network fix, even 1 car / 4 s gave 108 teleports and one ambulance needed 32 min for 1 km.

### Options considered
- **Trips:** few (10) = too few for the decision engine; many (100+) = long Simu5G runs (task 4) on our laptops.
- **Traffic level:** one level, or two (off-peak / peak). Above 1 car / 1.5 s the SUMO network starts to jam
  (teleports), so heavier traffic is not usable.
- **Right of way:** ambulance as a normal car, or SUMO's bluelight device (other cars make a rescue lane, the ambulance
  may cross red lights slowly).

### Decision
| Value | Choice | Source / reason |
|---|---|---|
| Trips per seed | 30 (route to the gate ≥ 500 m) | Own choice: enough trips to compare, still fast in Simu5G |
| Seeds | 3 (1, 2, 3): different pickups and traffic per seed | Common practice: repeat with different random seeds |
| Pickups | Sampled from WorldPop 2020, weighted by population; snapped to the nearest road (≤ 300 m) | Patients live where people live ([data.md §4](data.md#4-demand-data-worldpop-population)) |
| Departures | One ambulance every 60 s after a 600 s warm-up | Traffic is flowing when the first ambulance starts |
| Traffic: off-peak | One new background car every 4 s (`--period 4`) | Real Colombo: ~22 km/h average traffic speed ([World Bank, *Sri Lanka: Toward an Urban Transport Strategy for Colombo*](https://documents1.worldbank.org/curated/en/476731468101389366/pdf/262970Colombo1UT1Strategy1final.pdf)); ~27 km/h off-peak on Galle Road (Ministry of Highways survey, quoted in the same literature). SUMO at this level: 35 km/h |
| Traffic: peak (morning peak) | One new background car every 2 s (`--period 2`) | Real Colombo: 10–15 km/h in peak periods on main arterial roads ([World Bank, *Sri Lanka: Toward an Urban Transport Strategy for Colombo*](https://documents1.worldbank.org/curated/en/476731468101389366/pdf/262970Colombo1UT1Strategy1final.pdf)); ~14 km/h at peak on Galle Road. SUMO cannot reach this without jamming: 2 s is the heaviest level that still flows (34.5 km/h) |
| Right of way | Bluelight device on (`has.bluelight.device`); may cross red at ≤ 20 km/h after waiting | The Motor Traffic Act defines *emergency service vehicles* (ambulance: red light) and exempts motor ambulances from speed limits on an emergency (s. 140; [Motor Traffic (Amendment) Act No. 18 of 2017](https://www.srilankalaw.lk/YearWisePdf/2017/18-2017_E.pdf)). No section requiring other drivers to give way was found; in practice ambulances pass red lights and drivers are asked to make way ([1990 Suwaseriya, FT.lk](https://www.ft.lk/news/1990-Suwaseriya-appeals-to-motorists-to-give-way-to-ambulances/56-722981)). SUMO docs "Emergency vehicles" |
| "No stuck vehicles" | Every ambulance arrives, **0 ambulance teleports**, background teleports < 0.1 % | Measured: 0 ambulance teleports; 5 of 6 background teleports are sublane junction collisions, not stuck cars |

### Consequences
- 2 levels × 3 seeds × 30 trips = **180 ambulance trips** for task 4 (trace export).
- **Background traffic is much faster than real Colombo traffic:** SUMO 34–35 km/h vs. ~22 km/h average and
  10–15 km/h at peak on main roads (World Bank, above). The network jams above 1 car / 1.5 s instead of slowing
  down. Peak and off-peak give almost the same ambulance travel times
  (median 3.2 vs 3.1 min). State as a limitation; the 5G signal along a trip depends more on the route than on the
  traffic level.
- The bluelight device needs SUMO's sublane model (`lateral-resolution 0.8`): slower runs and a few junction collisions
  between background cars (SUMO teleports one of them).
- All values are script options, so other levels or more trips can be run later without changing the method.

---

## 0010 — Antenna gain, noise and cell range expansion

- **Status:** Accepted
- **Date:** 2026-12-09 (proposed); accepted 2026-12-10
- **Decided by:** team: RidmalChamod, Dilumi26, samadhiniperera (values proposed by Claude Code on request)

### Context
[0005](#0005--radio-model-and-parameters) kept four values at Simu5G defaults "until a source is confirmed": gNB antenna
gain (macro 18 dBi, small cell 5 dBi), UE antenna gain 0 dBi, gNB noise figure 5 dB, cable loss 2 dB; thermal noise
(−104.5 dBm) was not listed. The first Colombo HetNet run (task 2, #41, 2026-12-09; 84 cells near the route, no
background load) showed the problem: **the ambulance was never served by a small cell**. A small cell's signal was
~18 dB weaker than a macro's at the same distance (44 vs 49 dBm, 5 vs 18 dBi), so the small cells only added
interference (DL SINR min −12.3 dB vs −3.6 dB in the uniform layout).

How Simu5G v1.8.1 uses these values (checked in the code):
- Received power = Tx power − path loss − cable loss + gNB gain + UE gain − sector pattern, computed with the **full**
  Tx power on every resource block; SINR = that power ÷ (thermal noise + noise figure + interference).
  So `thermalNoise` must be the noise over the **whole channel**.
- Handover: the UE moves to the cell with the best beacon SINR if it beats the serving cell by a hysteresis of
  (SINR ÷ 10) dB; there is no time-to-trigger and no per-cell offset.

### What 3GPP uses
| Item | Value | Source |
|---|---|---|
| gNB antenna (NR, UMa **and** UMi) | element gain 8 dBi; 10 elements per sector → 8 + 10·log10(10) = **18 dBi** | TR 38.901 v16.1.0 Table 7.3-1, Table 7.8-1 ("(M,N,P) = (10,1,1)") |
| UE antenna | 1 element, isotropic (0 dBi) | TR 38.901 Table 7.8-1 |
| LTE HetNet antennas | macro 15 dB incl. cable loss (46 dBm); pico 5 dB, omni (30 dBm) | TR 36.839 v11.1.0 Table 5.2.3.1; TR 36.814 Table A.2.1.1.2-3 |
| Feeder (cable) loss | 2 dB (ITU scenarios) | TR 36.814 v9.0.0, Annex A.2.2 |
| Handover offset / time-to-trigger | A3 offset −1 … 3 dB; TTT 40 … 480 ms | TR 36.839 Table 5.3.2.1 |
| Cell range expansion (CRE) | bias of 4–6 dB *worsens* HetNet mobility unless macro interference is coordinated (eICIC) | TR 36.839 §5.5.6.2 |
| Thermal noise density | −174 dBm/Hz (kT at 290 K) | physics; used by all 3GPP evaluations |

Simu5G's 18 dBi macro default is exactly the TR 38.901 array; its 5 dBi small-cell value is the LTE omni pico
(TR 36.814), which does not match our 3-sector UMi small sites (0005, 0008).

### Options considered
1. **Antenna gain.**
   a. Keep Simu5G defaults (18 / 5 dBi) — LTE pico antenna on an NR 3-sector site; small cells never serve.
   b. **TR 38.901: 18 dBi for macro and small cells** — the same standard as our path loss, powers and sectors.
   c. TR 36.839 LTE HetNet (15 / 5 dB, cable loss included) — LTE, omni picos; does not match 0005.
2. **CRE (handover bias towards small cells).**
   a. **None (0 dB)** — no Simu5G change; TR 36.839 shows CRE without eICIC makes mobility worse.
   b. 3–6 dB bias — more small-cell use; needs a Simu5G patch (a per-cell offset, like `cellIndividualOffset` in
      TS 38.331) and more interference at the small-cell edge.
3. **Thermal noise.** a. Keep −104.5 dBm (= kTB of ~9 MHz, a 10 MHz LTE carrier). b. **−101.4 dBm** = −174 dBm/Hz +
   10·log10(51 RB × 12 × 30 kHz = 18.36 MHz), our simulated channel (0005).

### Test (2026-12-09, HetNet, one run, no background load)
Only the small-cell antenna gain changed (option 1a → 1b):

| | 5 dBi (Simu5G default) | **18 dBi (TR 38.901)** |
|---|---|---|
| Small cells serving | never | 4 times: S10-3 1 s, S11-3 2 s, S21-3 6 s, **S21-2 50 s** (~11 % of the trip) |
| Handovers | 13 | 19 (one ping-pong) |
| DL SINR median / worst 5 % / min | 45.3 / 21.6 / −12.3 dB | 46.4 / 21.6 / −12.3 dB |
| Packets lost at handovers (no X2) | 37 (0.29 %) | 46 (0.33 %) |

### Decision
| Parameter | Value | Simu5G | Source |
|---|---|---|---|
| gNB antenna gain, macro and small cell | **18 dBi** | `antennGainEnB` (small cells: remove the 5 dBi override) | TR 38.901 Table 7.3-1, 7.8-1 |
| UE antenna gain | 0 dBi (unchanged) | `antennaGainUe` | TR 38.901 Table 7.8-1 |
| Cable loss | 2 dB (unchanged) | `cableLoss` | TR 36.814 A.2.2 |
| gNB noise figure | 5 dB (unchanged) | `bsNoiseFigure` | Simu5G default; used only for the uplink, which our experiments do not measure |
| Thermal noise | **−101.4 dBm** | `thermalNoise` | −174 dBm/Hz over 18.36 MHz |
| CRE | **none (0 dB)** | — | TR 36.839 §5.5.6.2 |
| Handover rule | Simu5G's (best SINR + hysteresis SINR/10, no TTT) | `hysteresisFactor = 10` | Simu5G default; differs from 3GPP A3 + TTT |

### Consequences
- `make_simu5g_cells.py` stops writing `antennGainEnB = 5dBi` for small cells; `omnetpp.ini` gets
  `thermalNoise = -101.4dBm` (all channel models). Noise 3.1 dB higher lowers SNR slightly; SINR is mostly
  interference-limited, so the effect is small.
- Small cells now serve part of the trip, so HetNet vs uniform (EXP-002) compares two real layouts.
- Short small-cell visits (1–2 s) appear: with Simu5G's rule (no time-to-trigger) these are optimistic or extra handovers.
  State it as a limitation; a time-to-trigger patch is possible later if ping-pongs distort the results.
- The SINR is still too high (median ~46 dB) because the cells carry no other traffic: background load is the next
  step (TR 36.839 calibrates with 100 % cell load), and is a separate decision.
- CRE stays possible as a later sensitivity experiment (needs a patch).

---

## 0011 — Background load level

- **Status:** Accepted
- **Date:** 2026-12-10 (proposed and accepted)
- **Decided by:** team: RidmalChamod, Dilumi26, samadhiniperera (method and tests by Claude Code on request)

### Context
Without other users the cells are empty: they send almost nothing, so they barely interfere and the ambulance's
downlink SINR is ~46 dB (task 2, #41). Real Colombo cells carry traffic. Simu5G counts interference from another
cell only on the resource blocks (RBs) that cell is using, so the load sets the interference. In our set-up it
also sets competition: background users share the cell's scheduler with the ambulance.

### What 3GPP uses
| Item | Value | Source |
|---|---|---|
| Cell load in HetNet mobility studies | **100 %** (calibration) and 50 % | TR 36.839 v11.1.0 Table 5.3.2.1, Table 5.2.4.1 |
| Definition of load | share of RBs in use | TR 36.839 Table 5.2.4.1, NOTE |

### Options considered
1. **Method.**
   a. **Background UEs with constant traffic and a fixed channel quality (CQI 7)**: the load follows the traffic;
      the ambulance keeps its real channel. Tested: the same load in every cell (±0.1 RB).
   b. Background UEs with their real channel: the load jumps between ~10 % and ~80 % (busy cells lower each other's
      CQI, which needs more RBs, which adds interference). Tested and rejected: not repeatable.
   c. Simu5G background cells (`BackgroundScheduler`, interference only, no competition): not tested.
2. **UEs per cell.** **3** (tested). More UEs cost run time, not load: 10 UEs took 359 s per 20 s simulated, 3 took 51 s.
3. **Level** (packet size every 2 ms per background UE, 3 UEs per cell).
   a. 0 %: fastest; unrealistic SINR.
   b. ~30 % (900 B): light, off-peak.
   c. ~50 % (1500 B): TR 36.839's lower level.
   d. ~75 % (2400 B): closest to TR 36.839's 100 %; the ambulance's stream breaks down (see the test).
   e. Two levels (e.g. 30 % and 75 %) as a sensitivity study: twice the runs.

### Test (2026-12-10, full trip to Gate 1, one run each, method 1a, 3 UEs per cell)
HetNet still with 5 dBi small cells (before [0010](#0010--antenna-gain-noise-and-cell-range-expansion)), so no
small cell served the ambulance.

| | No load (HetNet, 0010 test) | U30 (uniform) | U50 (uniform) | U80 (uniform) | H50 (HetNet) |
|---|---|---|---|---|---|
| Packet size | — | 900 B | 1500 B | 2400 B | 1500 B |
| **RBs in use** (of 51) | ~0 % | 15.0 = **29 %** | 24.2 = **47 %** | 38.1 = **75 %** | 24.2 = **47 %** (all 84 cells) |
| Ambulance SINR median / worst 5 % | 45.3 / 21.6 dB | 11.5 / −8.2 dB | 7.2 / −7.4 dB | 4.2 / −11.5 dB | 5.4 / −8.1 dB |
| Handovers (ping-pong) | 13 | 13 (2) | 11 (0) | 18 (3) | 14 (1) |
| Delay median / p99 | — | 2.5 / 11.5 ms | 3.5 / 36 ms | 4.0 ms / 27 s | 3.5 ms / 16 s |
| Packets lost | 0.3 % | 7.3 % | 13.1 % | **44.5 %** | 8.7 % |
| Run time (4 in parallel) | — | 36 min | 55 min | 82 min | 91 min |

- RB use is linear in the packet size, so other levels can be set without a new calibration.
- The RB use does not depend on the antenna gain (the background CQI is fixed), so it stays valid after 0010; the
  ambulance's results will change.
- At 75 % the ambulance's data waits up to 30 s. Simu5G's default scheduler (`MAXCI`, best channel first) serves the
  background UEs (CQI 7) before the ambulance whenever its channel is worse. This is a likely cause, not yet checked.
  The scheduler was not chosen in [0005](#0005--radio-model-and-parameters).

### Decision
- Method 1a, 3 background UEs per cell (`make_simu5g_cells.py --bg-ues 3`): placed at random (seed 1) in each
  cell's sector, 35–250 m from a macro, 10–100 m from a small cell.
- **Level: ~50 % of resource blocks (option 3c)**, `packetSizeDl = 1500B` in `omnetpp.ini`. Reasons: a level
  TR 36.839 uses; the ambulance's stream still works, so the layouts (EXP-002) can be compared, while at ~75 % the
  scheduler effect above dominates; one level keeps the run time manageable. ~75 % can be added later as a
  sensitivity run once the scheduler question is decided.

### Consequences
- EXP-002 runs use the chosen level; with load, a uniform trip takes ~23 min and a HetNet trip ~50 min run alone
  (more at higher load).
- Results must state the load, the method, and that background users take RBs from the ambulance.
- Open point: the scheduler (Simu5G default `MAXCI`). Whether the ambulance gets priority over other users is a
  design question for a later decision.

---

## 0012 — Error model: one effective SINR per transport block (MIESM)

- **Status:** Accepted
- **Date:** 2026-12-11 (proposed and accepted)
- **Decided by:** team: RidmalChamod, Dilumi26, samadhiniperera (method and tests by Claude Code on request)

### Context
In [EXP-002](experiments.md#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform) the
ambulance lost 5–39 % of its packets at 47 % load. Real networks keep the loss after retransmissions well below 1 %
(#52). A diagnosis run (HetNet seed 0, first 60 s, 2026-12-11) found:
- **No handover problem:** at every beacon the ambulance was on the strongest cell (M01-3); the next one was 1–2 dB
  weaker. It sits at a real cell edge (CQI 1, SINR about −3 dB).
- **The error model drops the data.** Simu5G (`StochasticChannelModel::isReceptionSuccessful`) judges each resource
  block (RB) of a transport block on its own: if one RB is below −14 dB the whole block is lost, and otherwise the
  block survives only if every RB survives (`(1 − BLER)^RBs`). At CQI 1 a block uses 15–20 RBs, so one RB in a fading
  dip is enough: 76.5 % of 16,032 decode attempts failed the −14 dB rule, 11 % the random draw; ~60 % of blocks
  failed all 4 HARQ attempts.

Real receivers decode a block as a whole. System-level simulators therefore map the per-RB SINRs to **one effective
SINR** and look up one error rate (link-to-system mapping).

### Sources
| Item | Source |
|---|---|
| MIESM: average the mutual information (MI) of the RBs, one error rate per block | ns-3 LTE module, design documentation, "Data PHY Error Model" (nsnam.org) |
| MI per coded bit for QPSK / 16QAM / 64QAM (BICM, AWGN) | WiMAX Forum, *WiMAX System Evaluation Methodology*, July 2008 (cited by ns-3) |
| MIESM more accurate than EESM | J. Olmos, S. Ruiz, M. García-Lozano, D. Martín-Sacristán, *Link Abstraction Models Based on Mutual Information for LTE Downlink*, COST 2100 TD(10)11052 (cited by ns-3) |
| EESM needs calibration factors β per CQI from link-level training | Vienna LTE Link Level Simulator documentation (`EESMbetas`: "obtained from extensive training simulations") |
| Modulation per CQI (1–6 QPSK, 7–9 16QAM, 10–15 64QAM) | 3GPP TS 36.213 Table 7.2.3-1 |

### Options considered
1. **Keep Simu5G as it is:** no code change; the loss stays 20–30 %, so the Task 4 traces would be far too
   pessimistic.
2. **Switch off fast fading:** fewer dips, but it removes real signal behaviour. Not tested; rejected.
3. **EESM** (exponential effective SINR): tested (loss < 1 %), but needs β per CQI; no published table was found.
4. **MIESM**: no calibration factor. The MI curves are computed from their definition (Gray-mapped QAM, AWGN),
   checked against a known value: QPSK reaches 0.5 bit per coded bit at 0.19 dB (Shannon limit for rate 1/2).

### Test (2026-12-11, HetNet seed 0, first 60 s, 47 % load, temporary code change)
| | Simu5G as it is | EESM (β not sourced) | **MIESM** |
|---|---|---|---|
| Packets received (of ~2,850 sent) | 632 (22 %) | 2,833 | **2,835 (~99 %)** |
| Blocks lost after 4 HARQ attempts | ~3,100 | 1 | **0** |
| Decoded at the 1st attempt | 19 % | 70 % | 67 % |
| Run time (60 s simulated) | 322 s | 424 s | 319 s |

### Decision
- **MIESM** as a Simu5G patch (**2d** in [setup.md](setup.md)): for each transport block, convert each RB's SINR to
  MI with the curve of the block's modulation, average over the RBs (weighted by RBs), convert back to one effective
  SINR, and take **one** error rate from Simu5G's own BLER table (`BLERvsSINR_15CQI_TU.h`) for the block's CQI.
  Simu5G's HARQ gain (`harqReduction`) stays as it is. The −14 dB limit applies to the effective SINR, not to single RBs.
- The MI tables (−20 to 40 dB, 0.5 dB steps) are generated by a script kept with the patch.

### Consequences
- EXP-002 has to be rerun (Uniform + HetNet, 3 seeds); its loss numbers change. The SINR and layout results
  should stay about the same.
- Everyone applies patch 2d and rebuilds Simu5G before Task 4.
- **Open points:**
  - Simu5G's BLER table does not say whether it gives the error rate of a whole block or of one RB. The old code
    treats it as per RB; the patch as per block. The test results only fit the per-block reading.
  - The ambulance's CQI is still chosen with Simu5G's own SINR average, not MIESM: ~33 % of first attempts fail
    (5G targets ~10 %). HARQ recovers them, so the loss stays low, but the delay of retransmitted blocks is in the
    results.
  - The MI curves are for AWGN; this is the usual MIESM assumption.

---

## 0013 — Working network: macro only, 1732 m grid (5G-LENA urban set)

- **Status:** Layout replaced by [0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips); the radio values stay (supervisor agreed 2026-12-30)
- **Date:** 2026-12-19
- **Decided by:** RidmalChamod, on the supervisor's suggestion (parameter set); values and test by Claude Code on request

### Context
A 500 m Uniform trip takes ~35 min and a HetNet trip ~70 min ([EXP-002](experiments.md#exp-002--colombo-scenario-sinr-with-the-real-tower-layout-hetnet-vs-uniform)).
The decision and agent layers (L4/L5) are the focus of the research and are waiting for the network layer. The
supervisor asked why we use 500 m instead of a published parameter set, and suggested dropping the small cells and
testing a macro-only network first. The decision and agent layers train on saved traces, not inside Simu5G, so the
network only has to run once per trip, but it must be finished soon.

### Sources
| Item | Source |
|---|---|
| Parameter set (hexagonal grid, 3 sectors, 1732 m ISD "Urban", 30 m, 2×2 array of 3GPP elements, 43 dBm/sector, TR 38.901 UMa LOS + NLOS, 2 GHz, 10 MHz, −174 dBm/Hz) | 5G-LENA (CTTC, ns-3 NR module) documentation, REM helper, "Hexagonal deployments – Downlink REM map" |
| 1732 m ISD as a standard macro layout | 3GPP TR 36.814, Case 3 |
| 52 RBs in 10 MHz at 15 kHz | 3GPP TS 38.101-1 |
| 3GPP antenna element gain 8 dBi | 3GPP TR 38.901 Table 7.3-1 |

### Options considered
1. **Keep 500 m (UMa, TR 38.901 Table 7.2-1), macro only:** more realistic for a city, more handovers; ~35 min per
   trip.
2. **5G-LENA urban set, 1732 m, macro only:** a published set; 7 sites / 21 cells for the whole area; fewer
   handovers.
3. Keep the HetNet: slowest, and EXP-002 showed it is worse for the ambulance without interference coordination.

### Test
[EXP-003](experiments.md#exp-003--paper1732-macro-only-1732-m-grid-run-time-and-handovers): one trip, seed 0.
**7 min** per trip (5× faster than 500 m), SINR median 11 dB, loss 0.22 %, load 48 %, **4 handovers, but only 1
change of tower site** (the other 3 are sector changes on site M01).

### Decision
Option 2 as the **working network** for the traces and the decision/agent layers (config `Paper1732` in
`omnetpp.ini`):

| Parameter | Value | Note |
|---|---|---|
| Layout | hexagonal grid, 1732 m ISD, 3 sectors, macro only, all 7 sites of the box | `tower_layout.py --macro-isd 1732 --tag _isd1732` |
| Height / power | 30 m / 43 dBm per sector | 5G-LENA set |
| Carrier | 2 GHz, 10 MHz = 52 RBs, 15 kHz (numerology 0) | 5G-LENA set; TS 38.101-1 |
| Thermal noise | −104.3 dBm | −174 dBm/Hz over 52 × 12 × 15 kHz |
| gNB antenna gain | **14 dBi** | Simu5G has no array model: 8 dBi element + 10·log10(4) = 6 dB array gain (assumption) |
| Background load | 3 UEs per cell, 750 B / 2 ms → **48 %** of RBs | method of [0011](#0011--background-load-level); 750 B because the carrier has half the RBs per ms (measured in EXP-003) |
| Kept from earlier decisions | TR 38.901 UMa path loss, shadowing, Jakes fading, UE 23 dBm / 9 dB NF, MIESM (0012) | not given by 5G-LENA |

### Consequences
- [0005](#0005--radio-model-and-parameters) (3.45 GHz, 20 MHz, 49 dBm, 25 m) and the HetNet of
  [0004](#0004--tower-layout-method-hetnet-grid-driven-by-population) / [0008](#0008--small-cell-layer-values) stay
  in the code as configs `Uniform` / `Hetnet`. 500 m macro only is used for the final validation (below).
- Fewer migrations per trip: about 0–2 tower changes instead of ~10. We compensate with more trips (the 180 trips of
  [0009](#0009--ambulance-trip-values)).
- Thesis: state that 1732 m is a sparse urban layout and that the antenna array is modelled as one gain value.

### Validation plan: 1732 m for development, 500 m for the final check
| | 1732 m (this decision) | 500 m macro only (0005 values) |
|---|---|---|
| Role | Development and training of the decision and agent layers | Final validation of the finished method |
| Trips | All 180 of 0009 (3 seeds × 2 traffic levels × 30), one overnight run | 30 trips × 1 seed, one overnight run |
| Data (estimate) | ~36,000 rows (one per second), ~100–150 tower changes | ~5× more tower changes per trip |

**Why both.** 1732 m is enough to build and compare the methods: the prediction learns from every second of every
trip, and ~100–150 tower changes allow averages with confidence intervals. Its weaknesses:
1. **"Which tower is next" is easy:** only 7 sites, 2–3 near any route, so prediction has little to choose from.
2. **Few migrations per trip:** a typical trip (~3.2 min, ~2 km) is about one site spacing, so many trips have 0–1
   tower changes.
3. **Sparser than a real city:** real Colombo sites are much closer than 1.7 km.

The 500 m run answers "does the method still work in a dense city network?". The code already exists (config
`Uniform` with `--radius` set to keep all sites), so it adds one overnight run, not new work.

**Option for the decision layer (design choice, not decided here):** let the agent also move because of edge-server
load, not only at tower changes. This creates decisions on trips without a tower change and fits the research goal
(keep the agent at the edge without interruption).

### Open, for the supervisor
**Answered:** 1 and 2 by 0016, 3 by 0019 (yes). The 500 m final check is not done: 800 m is dense enough (2026-12-30).

1. Is ~0–2 tower changes per trip enough, with 180 trips, if the method is validated on 500 m at the end?
2. Does one edge server serve one site (3 sectors) or a group of sites? This sets the number of agent migrations.
3. Should the agent also move because of edge-server load, not only at tower changes?

---

## 0014 — Road graph for the decision engine: SUMO's network via sumolib

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decided by:** RidmalChamod (proposed with Claude Code); accepted by the team 2026-12-20

### Context
The decision engine (L4) must look ahead: from the ambulance's current road, which roads come next, when it reaches
them (ETA, every 1 s in [v3](architecture/v3.md)), and therefore which tower comes next. Task 5 (#44) planned this as
the OSMnx graph `colombo.graphml` (v3 design), matched to SUMO's road IDs, with a check that Python and SUMO give the
same route from every pickup to Gate 1.

Since v3.1 ([0002](#0002--architecture-v31-as-the-working-draft)) the ambulance moves in SUMO, and the task 4 traces
([data.md §7](data.md#7-ambulance-traces-simu5g)) give its road as a SUMO edge ID (`road_id`). OSMnx and SUMO are
built from the same `.osm` file but split roads differently (netconvert joins junctions, removes geometry nodes,
splits edges at lane changes), so the IDs do not match one-to-one.

### Options considered
1. **OSMnx graph matched to SUMO edges (original task 5)**: a mapping table OSMnx edge ↔ SUMO edge(s), via the OSM
   way IDs (`osmid` in OSMnx, `origId` in SUMO) and geometry.
   - Pro: OSMnx tools (plots, centrality); the v3 text describes it.
   - Con: many-to-many matching (one OSM way becomes several SUMO edges and the reverse); the route check can fail
     on small differences (turn restrictions, joined junctions, the De Soysa Circus fix of §1); 2–3 days of work,
     and every network rebuild needs the matching again.
2. **SUMO's own network in Python via `sumolib` (proposed)**: the decision engine reads `colombo.net.xml`, the file
   SUMO and Simu5G already use.
   - Pro: same road IDs as the traces and the simulation, by construction; same shortest-path routine as the
     trip generator (`route_to_gate()` in `test_ambulance.py`), so the route check holds by design; lengths, speed
     limits, lanes and connections included; `sumolib` is already in `requirements.txt` and used in task 3.
   - Con: fewer graph-analysis tools than OSMnx/networkx (a `sumolib` net can be converted to networkx if needed);
     the thesis text must say why the v3 OSMnx graph is not used by L4.
3. **No road graph, learn only from signal data**: predict the next tower from SINR trends alone.
   - Pro: no road model.
   - Con: no ETA and no look-ahead beyond a few seconds; loses the main input of the v3 design.

### Decision
**Option 2.** The decision engine's road graph is SUMO's network, read with `sumolib`. OSMnx stays for downloading the
roads and drawing maps only.

Task 5 (#44) becomes:
1. A small Python module that loads `colombo.net.xml` and gives, for any SUMO edge: the route to Gate 1, the ETA
   (remaining travel time) and the edges coming up in the next N seconds.
2. Travel time per edge: length ÷ speed limit first; then the median speed driven on that edge in the task 4 traces
   (ambulances with bluelight drive at their own speed, not the limit).
3. **Edge → cell map**, learned from the traces: which cell serves each edge most often (and how sure). This links
   "next roads" to "next tower" for the Predict step.
4. Check on the 180 traces: the predicted route equals the driven route (should hold by design), and the ETA error
   over the trip (median and 90th percentile).
5. Entry in [data.md](data.md).

### Consequences
- No OSMnx ↔ SUMO matching table; the "same road sequence" check in #44 becomes a check of the module against the
  traces. Update #44 when accepted.
- Every component (simulation, traces, decision engine) uses the same edge IDs. If the SUMO network is rebuilt, the
  edge → cell map and ETA speeds are recomputed from new traces.
- The edge → cell map is a first piece of the Phase 2 Predict step (the v3 HMM can use it as its prior).
- Thesis: say that L4 uses the simulator's road network to avoid a second, mismatched road model; OSMnx is kept for
  data preparation.
- In a real deployment the same idea needs a map-matching step from GPS to road IDs (future work, not needed in
  simulation).

---

## 0015 — A3 handover values and the handover "truth" for Phase 2

- **Status:** Accepted; the values are **confirmed** on the 180 trips at 800 m (2026-12-29,
  [EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check)): 3.6 % ping-pong, below the 5 % limit, so the fallback is not used
- **Date:** 2026-12-28 (proposed 2026-12-26)
- **Decided by:** team, at the Phase 2 design session ([#63](https://github.com/RidmalChamod/MediEdge-AI/issues/63)):
  RidmalChamod, Dilumi26, samadhiniperera (proposed by Dilumi26). Metrics and baselines of the same session:
  [0017](#0017--metrics-and-baselines-for-the-decision-layer).

### Context
Simu5G's own handover rule (best beacon SINR + SINR ÷ 10, no time-to-trigger) gives 51 % ping-pong handovers
([EXP-004](experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)). Phase 2 replays
the 3GPP A3 rule on the traces instead (task 2, [data.md §10](data.md#10-a3-handovers-replayed-on-the-traces)), but
its values in `configs/a3.json` are empty, and tasks 3–5 need to know which handovers the decision layer is scored
on (the site-change labels, [data.md §9](data.md#9-site-change-labels-ground-truth)).

Reference values:

| Item | Value | Source |
|---|---|---|
| A3 hysteresis | 3 dB | v3 architecture ([v3.md](architecture/v3.md)) |
| A3 offset / time-to-trigger in HetNet mobility studies | −1 … 3 dB / 40 … 480 ms | TR 36.839 Table 5.3.2.1 (also in [0010](#0010--antenna-gain-noise-and-cell-range-expansion)) |
| Ping-pong window | 10 s | traces and EXP-004 |

The traces have **one row per second**, so the time-to-trigger can only be whole seconds (`ttt_s`; 0 = hand over at
the first second the condition holds). RSRP is not in the traces, so A3 uses the beacon SINR of every cell.

Evidence from [EXP-006](experiments.md#exp-006--a3-handovers-vs-simu5gs-for-several-a3-values) (all 180 trips, offset 0 dB):

| Rule | Site changes | Ping-pong handovers | Real moves (per trip) | Later than Simu5G (median) |
|---|---|---|---|---|
| Simu5G | 402 | 341 | 192 (1.07) | |
| A3 1 dB / 1 s | 207 | 6 | 204 (1.13) | 2 s |
| A3 2 dB / 0 s | 186 | 0 | 186 (1.03) | 3 s |
| A3 3 dB / 0 s | 178 | 0 | 178 (0.99) | 5 s |
| A3 3 dB / 1 s | 178 | 0 | 178 (0.99) | 6 s |
| A3 4 dB / 1 s | 167 | 0 | 167 (0.93) | 8 s |

### Options considered
**Which handovers are the truth**
1. **Simu5G's handovers.** No extra step, and they are what the simulator did. But half of them are ping-pong
   caused by the rule, not by the roads or the layout; baselines would be scored on artificial events.
2. **A3 handovers, Simu5G kept for comparison.** Standard 3GPP rule, as in the v3 design; same tower-site moves as
   Simu5G without the ping-pong (EXP-006: from 2 dB on every A3 real move matches a Simu5G one).
   − A3 is applied offline on 1 s samples of SINR, not inside the simulator.

**A3 margin (hysteresis + offset)**
1. 1 dB or less: still some ping-pong (6–43 handovers).
2. **2 dB:** no ping-pong, 3–4 s after Simu5G; inside the 3GPP range, below the v3 value.
3. **3 dB:** no ping-pong, 5–6 s after Simu5G; the v3 value and the top of the TR 36.839 range.
4. 4 dB or more: outside the TR 36.839 range, fewer moves and 8–9 s later.

**Time-to-trigger**
1. **0 s:** hand over at the first 1 s sample where the condition holds. Closest to 3GPP's 40–480 ms, which is
   shorter than one trace sample. − One sample above the margin is enough: fine at 1732 m (no ping-pong in
   EXP-006), but a denser layout spends more time near cell edges, so ping-pong could come back.
2. 1 s: the condition must hold in two samples in a row; 1 s later, the same moves. Closer to v3's "10 steps" if a
   step is 100 ms (v3 does not say).
3. 2 s or more: later still, with no further gain (EXP-006).

### Decision
| Value | Choice | Source / reason |
|---|---|---|
| Handover truth | **A3**, for the labels and all scoring; Simu5G's handovers kept as a comparison (`--source simu5g`) | EXP-006 |
| `hysteresis_db` | **3** | v3; top of TR 36.839 |
| `offset_db` | **0** | the margin is the hysteresis alone, as in v3 |
| `ttt_s` | **0** (fallback: 1, by the rule below) | 40–480 ms is below one 1 s sample; EXP-006: 0 and 1 s give the same moves |
| `ping_pong_s` | **10** | EXP-004, data.md §7 and §9 |
| Real move | site visits under 10 s ignored (`MIN_VISIT_S`) | data.md §9; with A3 3 dB every site change is a real move |
| Measurement | beacon SINR of every cell | RSRP is not in the traces (data.md §10) |
| **Fallback rule** | if **5 % or more** of the handovers are ping-pong on the 180 trips at 800 m, use **3 dB / 1 s** | #63; the 5 % limit is our own choice, fixed before the 800 m results are known (also in 0017) |
| **Migration** | an A3 site change where the edge server also changes | #63; edge groups from [0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips) (11 at 800 m) |

Not decided here: the metrics and the baselines ([0017](#0017--metrics-and-baselines-for-the-decision-layer)) and the
layout and edge groups ([0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)). The edge groups
change which site changes are migrations, not the handovers decided here.

### Consequences
- `configs/a3.json` gets these values; then `make_a3_handovers.py` writes `data/processed/a3/` and
  `make_site_labels.py --source a3` writes the A3 labels (`site_labels_a3.csv`, 178 real moves, 0.99 per trip).
  These become the answer key for the Predict step (Phase 3) and the baselines (task 5, #67).
- EXP-006 marks the chosen row; issues #65 and #66 can be closed.
- A3 moves about 5 s after Simu5G; the timing the decision layer must beat comes from A3, not from Simu5G.
- Thesis: state that A3 is replayed offline on 1 s beacon SINR (no L3 filter, whole-second time-to-trigger), not run
  inside Simu5G.
- Provisional with the layout: the working layout is 800 m (0016; 38 sites / 114 cells, 1000 m as the fallback).
  When its first 180 trips exist, re-check with `compare_a3_simu5g.py`, for the **time-to-trigger as well as the
  margin**, and apply the fallback rule: 5 % or more ping-pong handovers at 3 dB / 0 s → **3 dB / 1 s**. Record the
  result in EXP-006 (or a new experiment) and confirm the values here. **Done 2026-12-29:** 30 of 839 handovers
  (3.6 %) are ping-pong, so 3 dB / 0 s stays ([EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check)). Two of the six runs are above 5 %
  on their own (7.5 % and 5.1 %); the rule is for all 180 trips together.
- Labels at 800 m: `make_site_labels.py --source a3 --edge-map data/processed/edge_groups_isd800.csv` marks the
  migrations by the definition above.

---

## 0016 — Working layout: 800 m grid, 11 edge servers, more distinct trips

- **Status:** Accepted (chosen by RidmalChamod 2026-12-28 on the supervisor's guidance; agreed by the team, and by the
  supervisor on 2026-12-30, recorded by RidmalChamod)
- **Date:** 2026-12-28
- **Decided by:** RidmalChamod; comparison and tests by Claude Code on request. Replaces the layout of
  [0013](#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set) (its radio values stay) and extends the
  seeds of [0009](#0009--ambulance-trip-values). (0015 is the A3 record.)

### Context
The supervisor answered 0013 (via RidmalChamod): the layout does not have to follow a published spacing. Choose a
practical number of cells and edge servers that Simu5G can run and that gives a good, testable data set, and explain
why. One edge server serves a **group of sites**, not one site.

The 1732 m network is weak for this: 7 sites, about one real site change per trip, 33 of 180 trips without one
([EXP-004](experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)). The trips are weak too:
peak and off-peak use the same seeds (1–3), so the 180 trips have only **90 different pickups**, each driven twice.

What we looked for: 2–4 site changes per trip, few trips without any, enough time on each site to prepare, little
ping-pong with A3, several possible next sites and edge servers, and a run time of a few nights.

### Options considered
Estimates from a fast Python radio model on the 180 task 4 trips, **not Simu5G** (A3 2 dB / 1 s; fitted to the 1732 m
traces only: 403 handovers vs 381 in Simu5G, 1.07 vs 1.03 site changes per trip). Cell and edge counts are those of
the first sweep; the final 800 m layout has 38 sites / 114 cells.

| Spacing | Cells | Site changes per trip | Trips without one | Time on a site (median) | Edge servers | Migrations per trip |
|---|---|---|---|---|---|---|
| 600 m | 180 | 3.8 | 2 | 34 s | 16 | 2.8 |
| 700 m | 153 | 3.5 | 6 | 35 s | 13 | 2.8 |
| **800 m** | 123 | 2.9 | 6 | 44 s | 11 | 2.4 |
| 900 m | 111 | 2.6 | 6 | 44 s | 9 | 2.2 |
| 1000 m | 102 | 2.4 | 8 | 47 s | 7 | 1.8 |
| 1732 m | 21 | 1.2 | 39 | 43 s | 4 | 1.1 |

- **700 m or less:** more events, but less time to prepare and longer runs (run time grows with the number of cells).
- **1000 m:** faster and more time to prepare, but fewer events and only 7 edge servers. A close second: the
  **fallback**.
- **A larger area than 4 × 4 km:** no gain. The same number of events needs about the same number of cells, and the
  map, trips and road graph would have to be rebuilt.

### Decision
| Value | Choice | Reason |
|---|---|---|
| Area | 4 × 4 km around the hospital (as 0003) | see above |
| Sites | hexagonal grid, **800 m**, one site exactly at Gate 1; sites up to 400 m outside the box kept: **38 sites / 114 cells** | table above; the margin gives the roads at the edge of the box a site on both sides |
| Radio values | as 0013 (config `Isd800` extends `Paper1732`) | only the layout changes |
| Edge servers | **11**: the hospital site alone (`E-H`) and 10 groups of 3–4 neighbouring sites | supervisor: one per group; 9 and 13 were also tried, 11 gave the most migrations in the model |
| Trips, batch 1 | off-peak seeds 1–3, peak seeds **4–6**: 180 trips, 180 different pickups | same run time as before, twice the pickups |
| Trips, batch 2 | off-peak seeds 7–9, peak seeds 10–12: 360 trips in total | in the model, next-site accuracy grows little after ~360 trips |
| Training / test split | by whole seed, never by traffic level | no pickup in both sets |

**Realism:** OpenCelliD has about 86 LTE sites of all operators in the box (roughly 460 m apart); one operator has
fewer, so 800 m is plausible for one operator, and closer to a city than 1732 m. Positions stay synthetic.

### Test
[EXP-008](experiments.md#exp-008--800-m-layout-one-trip-test): one trip, 3 random seeds. Signal, loss and delay as at
1732 m; 8 site changes and 3 migrations instead of 1 site change; **no ping-pong with A3** at 2–3 dB, 0–1 s.

### Consequences
- **Batch 1 checked 2026-12-29 ([EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check)): 800 m stays**, the 1000 m fallback is not needed.
  A3 3 dB / 0 s: 3.1 real site moves and 2.5 migrations per trip, 1 trip without one, 3.6 % ping-pong (model
  estimate with 2 dB / 1 s: 2.9 and 2.4).
- Traces go to `data/processed/traces_isd800/`; the 1732 m traces stay for development and comparison.
- Phase 2 is run again on the new traces: road → cell map, A3 replay, labels with `--edge-map
  data/processed/edge_groups_isd800.csv`, EXP-006 (#68).
- 0013's open questions 1 and 2 are answered here, question 3 (moving the agent because of edge load) in
  [0019](#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4). Its 500 m final check is dropped.
- Thesis: the layout is chosen for testing, with the reasons above; it is not a copy of a real network.

---

## 0017 — Metrics and baselines for the decision layer

- **Status:** Accepted; scoring of the server choice updated by [0019](#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4)
- **Date:** 2026-12-28
- **Decided by:** team, Phase 2 design session ([#63](https://github.com/RidmalChamod/MediEdge-AI/issues/63)): RidmalChamod,
  Dilumi26, samadhiniperera; proposals by Claude Code on request

### Context
Every later method (HMM, LinUCB, the agents) must be scored the same way and against the same simple methods. The
session answered five questions. The first three belong to record 0015 (A3 values, PR #72):

| Question | Answer |
|---|---|
| 1. Handover truth | A3, replayed on the recorded signals; Simu5G's own handovers only for comparison |
| 2. A3 values | 3 dB / 0 s, **provisional**: if 5 % or more of the handovers are ping-pong on the 180 trips at 800 m, use 3 dB / 1 s |
| 3. Time-to-trigger under 1 s | treated as 0 s (one trace row per second); a stated limitation |
| 4. Metrics | below |
| 5. Baselines | below |

The 5 % limit is our own choice, fixed before the 800 m results are known.

### Options considered
- **Metrics:** v3 lists nine ([v3.md](architecture/v3.md), Evaluation). We keep the ones that apply to every method; the
  others (agent resolution time, reasoning steps, bandit learning curve, edge execution ratio) belong to the phases
  that build those parts.
- **Baselines:** the v3 list (A–F) or the presentation list (A–E). The v3 list is chosen: it is documented and covers
  route, signal and load. The A3 trend and a perfect-prediction reference are added.

### Decision: metrics
A **migration** is an A3 site change where the edge server also changes (edge groups:
[0016](#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)). All metrics are measured on migrations;
site changes are a second result.

| # | Metric | Formula | Better |
|---|---|---|---|
| 1 | **Interruption time** (main) | per migration: max(0, preparation time − lead time) + switch time; summed per trip | lower |
| 2 | **Wasted preparations** (main) | preparations not used in time (rule below) ÷ all preparations | lower |
| 3 | Prediction accuracy | migrations with the right edge server predicted ÷ all migrations | higher |
| 4 | Missed migrations | migrations with no preparation at the new edge server ÷ all migrations | lower |
| 5 | Lead time | time of the edge change − time the preparation started (0 if none) | at least the preparation time |

- **1 and 2 are always reported together:** preparing every edge server all the time gives almost no interruption but a
  lot of waste.
- **When a prediction counts as a preparation** (agreed by the team 2026-12-28, PR #81; for predictors without a
  decision layer of their own):
  - It starts the first second a different edge server is predicted within 60 s. If the method gives a probability,
    only at 0.60 or higher (v3's PREPARE level).
  - Repeated predictions of the same edge server are one preparation.
  - It is used if the ambulance moves to that edge server, and wasted if that has not happened 60 s after the last
    second it was predicted. (Counted from the last second, so a right prediction made 60 s ahead is not wasted when
    the ambulance arrives a little late.)
- Migrations to the hospital's edge server (`E-H`) are also reported separately: almost every trip ends there, so they
  are easy to predict.
- **60 s:** the prediction horizon of [EXP-005](experiments.md#exp-005--task-5-road-graph-route-eta-and-next-tower).
- **Preparation and switch time** are not measured yet ([0007](#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed)).
  Until then, results are given for preparation times of 5, 10, 20 and 30 s: test values, not measurements.
- Trips without a migration stay in: they show unnecessary preparations.
- **3 and 4 measure different steps:** 3 is the prediction, 4 is what was really prepared. For a predictor that prepares
  everything it predicts, 4 = 1 − 3; they differ once the decision layer can choose not to prepare.

### Decision: baselines
| # | Baseline | v3 | Next edge server is the one of … | Needs |
|---|---|---|---|---|
| B0 | A3 only | C | none: prepares only when the handover happens (lead time 0) | traces |
| B1 | Nearest tower | A | the closest other tower | traces |
| B2 | Strongest signal | B | the strongest other tower | traces |
| B3 | A3 trend | new | the tower closest to passing the A3 margin | traces |
| B4 | Road graph | E | the next tower on the planned route (EXP-005) | traces, road graph |
| B5 | Signal + load | D | a tower with good signal and low edge load | simulated edge load |
| B6 | Joint score | F | the best fixed mix of route, signal and load | simulated edge load |

**Reference, not a baseline:** perfect prediction (knows the labels), the best possible score.

Rules: the same trips, truth and metrics for every method; no preparation when the predicted tower is on the current
edge server; values are tuned on the training seeds only.

### Consequences
- **B4 is the one to beat:** at 1732 m it names the right next site 96 % of the time (EXP-005). If the HMM is not better,
  that is a result and is reported.
- B0–B4 are Phase 2 task 5 (#67) and Phase 3 task 5a (#78); B5–B6 wait for simulated edge load (Phases 4–5).
- The scoring tool (#75) scores predictions per second (seen, right, time error, false alarms) and lead per change. It
  still needs metrics 1 and 2 and accuracy per migration.
- Architecture open question 4 is answered. Video-call continuity (question 8) stays open.

---

## 0018 — HMM design choices for the next-site predictor

- **Status:** Accepted
- **Date:** 2026-12-29
- **Decided by:** team, Phase 3 task 1 ([#74](https://github.com/RidmalChamod/MediEdge-AI/issues/74)): RidmalChamod,
  Dilumi26, samadhiniperera, in the review of the HMM PR (#90); proposals by Claude Code on request

### Context
Phase 3 task 3 builds the HMM, the Network Agent's tool for "which tower comes next, and when" (architecture v3.2,
[0006](#0006--agents-decide-the-proactive-preparation-on-every-trip)). The Phase 3 plan left six choices open: states,
observations, road graph weight, tier thresholds, prediction horizon and the minimum dwell time. EXP-011 (PR #87) added
one: should "B4 + no quick return" become a baseline? The HMM was built and tested first, so the choices below come
with numbers.

All numbers: 180 trips at 800 m (EXP-010, 441 migrations) and 180 trips at 1732 m (178 migrations); whole seeds held
out (6 and 3 folds); the metrics and preparation rule of [0017](#0017--metrics-and-baselines-for-the-decision-layer);
interruption in seconds per trip for a preparation time of 20 s (a test value, 0007). Code:
`src/mediedge/hmm.py`, `scripts/sim/predict_hmm.py`, values in `configs/hmm.json`.

### Options considered
| # | Question | Options | Proposed |
|---|---|---|---|
| 1 | What the HMM predicts | next cell / next site / next edge server | **Next site.** The edge server only changes with the site (28 of the 30 ping-pong handovers at 800 m stay on one site, EXP-010). Choosing the edge server is LinUCB's job (Phase 4); for scoring and the fallback plan it is looked up from the fixed map (0016), as for the baselines. A first version that also filtered edge servers directly was dropped for this reason. |
| 2 | Observations | SINR of all cells / the 5 strongest sites (RidmalChamod, #74: at 800 m the next site is among them in 99.6 % of cases) / difference to the serving cell | **Difference, for all sites:** per site, its strongest cell minus the serving cell (dB), never-heard cells at −30 dB (`top_sites: 0`). Weight beta tuned on the training seeds (candidates 0–0.1). The 5 strongest sites were tested (table below): worse with the road graph, a little better without it. |
| 3 | Road graph weight | fixed weight / a ratio | **A ratio:** the road graph's next site is road_ratio times more likely than any other site. The same meaning for 7 or 38 sites (a fixed weight did not). Tuned on the training seeds (candidates 1.1–10). |
| 4 | Tuning goal | f1 of preparations (waste and missed together) / lowest interruption | **f1**, the rule B3 already uses (0017: waste and interruption always together). Tuning for interruption alone favours large ratios, which bring most of the waste back (ratio 10 in a first version: 27 % wasted). |
| 5 | Tier thresholds (fallback plan) | v3: PREPARE ≥ 0.60, STANDBY 0.20–0.60 | **Keep 0.60 / 0.20**; 0.60 is also the preparation rule of 0017. |
| 6 | Prediction horizon | 60 s (EXP-005) | **60 s**; the road graph looks 120 s ahead along the route. |
| 7 | Minimum dwell time (coverage analyser, task 4) | v3: max(prep time + margin + 5, 15) s | **v3 rule**, with 15 s until the preparation time is measured (0007). |
| 8 | "B4 + no quick return" as a baseline (EXP-011) | yes / no | **Yes, as B4b**, with its window tuned on the training seeds only. EXP-011 chose 10 s on the test trips, so its numbers are not yet a baseline. |
| 9 | Number of seeds and trips | fixed / any | **Any:** the code reads what exists (more trips are planned for Phase 5). |

Fixed values (not tuned): eps 0.05 (the next site may change, memory about 20 s), alpha 0.1 (unseen moves keep a small
chance), signal trend window 30 s (as B3 at 800 m).

### First results
Tuning picked beta 0–0.02 and road ratio 1.25–1.5 at 800 m (1.1–1.25 at 1732 m): signals add little; the road graph
does most of the work.

| 800 m | Preparations | Wasted | Accuracy | Lead (median) | Interruption (20 s) |
|---|---|---|---|---|---|
| B4 road graph | 649 | 33.0 % | 98.6 % | 50 s | 2.23 |
| B4b: B4 + no quick return, window tuned on the training seeds (RidmalChamod, PR #90: 10 s on five folds, 7 s on one) | – | 5.0 % | 98.9 % | – | 2.89 |
| **HMM** | 450 | **4.4 %** | 97.5 % | 51 s | 2.66 |
| Perfect | 441 | 0 % | 100 % | 58 s | 1.26 |

**HMM and B4b are about equal on normal trips.** HMM minus B4b: −0.23 s interruption per trip (95 % interval −0.63
to +0.17 s) and −0.02 wasted preparations per trip (−0.06 to +0.02), bootstrap over trips (RidmalChamod, PR #90). Both
intervals include 0, so neither is clearly better. Almost all of the HMM's waste reduction over B4 is the same effect
as B4b's rule: not predicting the edge server just left.

At 1732 m: HMM 13.8 % wasted and 0.93 s, B4 36.0 % and 0.30 s.

**Signals of all sites or only the 5 strongest** (choice 2, 800 m; at 1732 m, with 7 sites, the results are the same):

| Version | Wasted | Accuracy | Interruption (20 s) |
|---|---|---|---|
| **HMM, all sites** | 4.4 % | 97.5 % | 2.66 |
| HMM, 5 strongest | 4.1 % | 96.1 % | 3.29 |
| HMM without road graph, all sites | 8.0 % | 93.7 % | 18.2 |
| HMM without road graph, 5 strongest | 5.9 % | 93.7 % | 17.5 |
| HMM with a wrong road graph (check 2), all sites / 5 strongest | 20.9 / 21.1 % | 84.4 / 84.1 % | 9.9 / 9.8 |

With the road graph, the normal case, the 5 strongest give 0.6 s more interruption per trip and 1.4 % more missed
migrations: tuning then turned the signals off more often (beta 0 on 4 of 6 seeds). Without the road graph, cutting the
weak sites removes noise. Kept: all sites; `top_sites` stays in the config for the case without a route.

**What the HMM adds beyond the road graph** (three checks, the same trips):

| Check | Result (800 m) |
|---|---|
| 1. No road graph: HMM on habits and signals only | 8.0 % wasted, 93.7 % accuracy, 18.2 s. Less waste than B1–B3 (30–60 %), but late like them (B3: 18.6 s): the early warning comes from the road graph. |
| 2. Road graph wrong on 30 % of the stays in a site (a test value) | HMM 20.9 % wasted, 84.4 % accuracy, 9.9 s; road graph alone 48.3 %, 77.6 %, 12.3 s. The HMM is better on every metric when the route guess is wrong. |
| 3. Can the probabilities be trusted? | Roughly: right in 63 % of the seconds where it says about 70 %, and in 90 % where it says about 96 %. A little too confident at the top. |

### Decision
Choices 1–9 as in the table (column "Proposed"), the values in `configs/hmm.json`. Agreed by all three (PR #90).

### Consequences
- **The HMM is kept** as the Network Agent's tool. On normal trips it is about equal to B4b (the road graph with the
  "no quick return" rule): both cut B4's waste from 33 % to about 5 % for a little more interruption. Its clear
  advantages are two: **better results when the route is wrong** (check 2: 20.9 % against 48.3 % wasted for the road
  graph alone), and **a probability** the agents and the PREPARE / STANDBY tiers can use; B4b gives none. B4b has not
  been tested with a wrong route yet: to add in EXP-007 (#79).
- **Its gain is small on our data, and the data is the main reason:** every simulated ambulance drives the shortest
  route the road graph assumes, so the road graph is nearly always right. Planned for the new simulations: some trips
  that do not follow that route (detours, another destination), the real test of check 2.
- **Too confident at the top** (check 3): partly the model (the same road hint counts again every second), partly the
  data (180 trips, many site pairs seen once or twice). Possible later: a calibration step learned on the training
  seeds.
- B4b is added to the baselines; EXP-007 (#79) compares the HMM with B0–B4b, per layout and traffic level.
- **For Phase 5 (#89):** in about 6 % of the PREPARE seconds the HMM gives no time (1,886 of 30,071 at 800 m: the
  site is not on the route ahead and the signals do not close in). The scoring ignores them; the agents and the
  fallback plan must decide what PREPARE without a time means.
- **Road speeds are not held out yet:** `predict_hmm.py` uses `road_speeds.csv` (1732 m, all trips). With speeds learned
  on the 800 m training seeds: 2.61 s instead of 2.66 s, the same 4.4 % wasted (RidmalChamod, PR #90). To fix in #79.
- Limits: synthetic layout and routes, preparation times are test values (0007), the wrong-road share is a test value.

---

## 0019 — Staying on the current edge server: scoring and test values for Phase 4

- **Status:** Accepted (by the team; by the supervisor on 2026-12-30, recorded by RidmalChamod)
- **Date:** 2026-12-29
- **Decided by:** RidmalChamod (Phase 4 owner), with changes by Dilumi26 and agreed by samadhiniperera, in
  [#88](https://github.com/RidmalChamod/MediEdge-AI/issues/88); proposals by Claude Code on request. Updates
  [0017](#0017--metrics-and-baselines-for-the-decision-layer).

### Context
Until now the AI always moves when the ambulance enters another edge server's area. That is not always good: the next
server can be nearly full, the visit can be very short, or the ambulance can come straight back. In the 180 trips at
800 m the ambulance left a server area and returned to it within 90 s 54 times, in 45 trips. The ambulance can still
reach the old server over the network, with some extra delay.

0017 counts every change of server area as a migration that needs a preparation, so a method that rightly stays would be
scored as wrong. Phase 4 also needs values for server load and delay, which we have not measured.

### Options considered
| # | Question | Options | Chosen |
|---|---|---|---|
| 1 | What can LinUCB choose? | stay or next server / + a free neighbour / any of the 11 servers | **+ a free neighbour:** covers a full next server with only 3 choices to learn. Tested without it too |
| 2 | New server not ready in time | the AI stops / it keeps running on the old server / test both | **Both.** Main case: it keeps running (make before break, like a handover). Second case: it stops, as in 0017 |
| 3 | Average load of the servers | the same for all / own random average per server / city centre busier | **Own average per server.** We have no Colombo data for the third |
| 4 | Server memory | load only / memory tied to load / separate memory | **Load only** until the Docker test (0007) |
| 5 | Weights of LinUCB's reward | tuned on the training seeds / fixed before the results | **Fixed:** easier to defend |
| 6 | LinUCB on the test seeds | frozen / still learning | **Frozen** (main); still learning as an extra result |
| 7 | Server failures | none / servers already down / sudden failures | **Already down:** cannot be chosen. Sudden failures belong to Phase 5 |

### Decision: choices
- **Stay** on the current server, **move to the next server**, or **move to the best free neighbour**: the server with
  the lowest load among the neighbours of the next area, without the current and the next server themselves (otherwise
  it could repeat "stay" or "move").
- **When the AI switches** (RidmalChamod, #95): when the ambulance leaves its area and the chosen server is ready; if it
  is not ready yet, as soon as it is. A wrong prediction then costs only a preparation. Switching as soon as the server
  is ready is a setting, for an extra test.
- A server that is down or full cannot be chosen. The AI does not move early to the hospital's server; possible later.
- **Neighbours:** two servers are neighbours if any of their sites are next to each other on the 800 m grid.

| Server | Neighbours |
|---|---|
| E-01 | E-02, E-04 |
| E-02 | E-01, E-03, E-04, E-05, E-06, E-H |
| E-03 | E-02, E-05 |
| E-04 | E-01, E-02, E-07, E-08, E-H |
| E-05 | E-02, E-03, E-06, E-09 |
| E-06 | E-02, E-05, E-08, E-09, E-10, E-H |
| E-07 | E-04, E-08 |
| E-08 | E-04, E-06, E-07, E-10, E-H |
| E-09 | E-05, E-06, E-10 |
| E-10 | E-06, E-08, E-09 |
| E-H | E-02, E-04, E-06, E-08 |

- **Supervisor (2026-12-30):** there is no fixed rule where the AI models run. The same server or different servers are both
  fine; it depends on the situation, such as the network condition and the server load. What matters most is the speed
  and not interrupting the medical agent.

### Decision: what LinUCB looks at
| Input | Source |
|---|---|
| Expected **response time** now on the current server, the next server and the best free neighbour: load and extra delay together (test values below), capped at 500 ms | simulated servers, delay table |
| Predicted time to the next area, and expected stay there | Phase 3 (`needed_in_s`, `stay_s`) |
| **Probability** of the prediction | HMM: `pred_edge_prob`; road graph: 1 |
| **Signal quality:** SINR of the ambulance's A3 serving cell, average of the last 5 s (at the start of a trip: the seconds there are) | traces, `sinr_<cell>` of the A3 serving cell (0015) |

- Signal quality is included (RidmalChamod, 2026-12-30) because the network condition should count. It is about the same for
  every choice, since the ambulance uses the same tower, so it may help little. Results are reported with and without it.
- Only what is known at that second is used.
- **Response time instead of load:** with a 30 ms AI, going from 50 to 60 % load adds 15 ms, but from 85 to 95 % adds 400 ms.
  The cap keeps the few seconds near a full server (up to 3,000 ms) from pulling the linear model around.
- **Missing values:** no predicted time, or a stay with no known end (`stay_open`), is 120 s, with an extra 0/1 input that
  says so. 120 s is also the highest value of both inputs.
- **Scaling:** every input is scaled to mean 0 and spread 1 on the training seeds. An input that never changes is left out:
  the probability of the road graph is always 1.
- **Delay:** the response time counts from the ambulance's next area, as in B6, so both get the same input.
- **Missed move:** the predicted time is 0, and the stay is the time left until the next area.

### Decision: how LinUCB learns
Agreed by all three in [#107](https://github.com/RidmalChamod/MediEdge-AI/issues/107) (proposal by RidmalChamod, additions by
Dilumi26), before any result.
- **One model per choice** (stay / next / neighbour), each with a constant input of 1, so it can learn that a choice is cheaper
  on average. A choice that is not possible (no free neighbour) is not offered, and its model does not learn from that decision.
- **Reward of a decision:** minus the cost of the scoring below (10 / 3 / 1 / 0.5), over the seconds the ambulance is in the area
  the decision is about: from entering it (or from the decision, if the move was missed) until it enters the next area. If the
  ambulance goes somewhere else, only a wasted preparation counts. **Changed after the first result** (see below).
  A wasted preparation counts for the decision that started it. The models learn after each
  trip, when these costs are known.
- **Scaled cost:** mean 0 and spread 1 on the training seeds. The scaling values, also those of the inputs, come from playing
  the training trips once with random choices. Without it, exploring values of 0.1 to 2 would have almost no effect.
- **Why the reward was changed** (proposed by RidmalChamod in #107, agreed by all three on 2026-12-31): at first a decision was judged
  until the next decision. That next decision often comes 1–2 s after the switch: 69 % of the counted seconds were before it.
  LinUCB saw the price of a move but not its benefit, and chose "stay" in 83 % of its decisions (cost 165.7; B6 with the
  response time 122.7). Only this rule was changed, before the second run. Both results are in
  [EXP-013](experiments.md#exp-013--linucb-with-the-road-graphs-predictions-against-the-simple-methods).
- **One pass** over the training trips (750 runs), in **5 random orders** with fixed seeds; the average and the spread are reported,
  and the cost while it learns is plotted.
- **Exploring:** 0.1, 0.5, 1 and 2 are tried; the one with the lowest cost on the training seeds is kept. 0 (no exploring) is
  an extra check.
- **Training and test:** one seed is left out in turn, as for the HMM (0018). Every trip gets a test score, and the exploring value is
  chosen without the test seed. No learning and no exploring on the test seed.
- **Main case, shown first:** the AI keeps running on the old server, `road_next` predictions, 30 ms AI, 10 ms delay per
  area, 20 s preparation, 1 s switch. These are middle values; all other values are reported too.
- **B6 is also tested with the response time** instead of the load (capped at 500 ms, divided by 500 so that its weights keep their
  meaning). Otherwise LinUCB could win because of a better input, not because it learns.

### Decision: how the methods decide
Chosen by RidmalChamod on 2026-12-30 (#106), before any scores.
- **LinUCB and B6 decide once per predicted move,** and again only if the prediction names another area or the chosen server
  gets full or down before its preparation starts. Deciding every second would follow every change of the load. A
  move that was not predicted is decided when the ambulance enters the area, and the AI then switches as soon as the
  chosen server is ready, also to a free neighbour. A decision to stay is kept until the next move, also when the AI's
  server gets full (review of [#118](https://github.com/RidmalChamod/MediEdge-AI/pull/118)).
- **Skip short stays:** the margin is 10 s, as in [0020](#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation)
  (v3: 5 s). A stay is too short under 20 / 25 / 35 / 45 s for a preparation of 5 / 10 / 20 / 30 s.
- **B5 (signal + load)** does not know the route. It may choose any server with a tower of at least −6 dB SINR (the level
  at which a phone must be able to detect a cell in 3GPP TS 38.133) and decides every second. Cost = dB below the strongest server +
  weight × load. **Limit of the comparison:** B5 follows the load every second, but the AI only switches when the ambulance
  changes area. So B5 cannot leave a busy server at once, and many of its preparations are wasted at a high load weight.
- **B6 (fixed mix)** has the same three choices as LinUCB. Cost = load + a cost for moving + weight × server areas away
  from the ambulance's next area + weight × dB below the strongest server.
- The weights of B5 and B6 are tuned on the training seeds only (0017); the candidates are in `configs/choosers.json`.

### Decision: test values
| Value | Choice | Source |
|---|---|---|
| Average load | per server, drawn at random from 10, 50, 80 and 95 %; 5 repeats per trip, each with its own seed | Test cases. On a public edge platform in China 74 % of the VMs used under 10 % CPU on average, with uneven load between sites ([Xu et al. 2021](https://arxiv.org/pdf/2109.03395)); 95 % is an extreme case |
| Load over time | every second a random step that pulls back to the average: standard deviation 10 points, memory 60 s, kept between 0 and 99 %; full at 99 %. Extra check with 5 points | Own choice |
| Extra delay | 5, 10 and 20 ms round trip per server area between the AI and the ambulance (shortest path in the neighbour table) | Same paper: per site, on average 1 / 3 / 11 other sites within 5 / 10 / 20 ms. "Per server area" is our own way to use it |
| AI response time on a free server | 8, 30 and 50 ms; measured with Docker: 9 ms ([EXP-017](experiments.md#exp-017--docker-test-preparation-switch-and-answer-times)), extra case | 8 ms: v3. 30 and 50 ms: own test values |
| Response time on a busy server | free-server time ÷ (1 − load), plus the extra delay. The radio delay (median 6.3 ms, EXP-010) is not included | Queueing model checked on edge GPUs ([Liang et al.](https://www.arxiv.org/pdf/2201.07312)) |
| Limit | 100 ms, on the average response time | v3; 3GPP TS 22.261 table 7.5.2-1, medical monitoring < 100 ms |
| Preparation time | 5, 10, 20 and 30 s, as 0017; extra case 13 s | Test values; 13 s measured with Docker ([EXP-017](experiments.md#exp-017--docker-test-preparation-switch-and-answer-times)) |
| Switch time per move | 0, 1 and 2 s in which the AI does not run, also when it was ready in time | Idea of Dilumi26, agreed by all three in [#97](https://github.com/RidmalChamod/MediEdge-AI/pull/97) (review of [#93](https://github.com/RidmalChamod/MediEdge-AI/pull/93)): without it a move is almost free in the main case. Measured with Docker: 0.04 s without a real network (EXP-017), 0 s in the extra case |

### Decision: scoring (updates 0017)
In this order, always reported separately:

| # | Measure | Meaning | Weight in LinUCB's reward |
|---|---|---|---|
| 1 | Interruption | seconds the AI is not running | 10 per second |
| 2 | Time over the limit | seconds the AI runs with a response time over 100 ms | 3 per second |
| 3 | Wasted preparations | prepared, but the AI did not move there; the 60 s rule of 0017 stays | 1 each |
| 4 | Moves | how often the AI changes server | 0.5 each |

- **Staying is not a missed move.** From Phase 4 on, a move is a change of the AI's server, not of the ambulance's area.
- The weights are exchange rates, not a strict order: 10 wasted preparations count as much as 1 s of interruption.
- The weights are our own choice, fixed before any result. Extra check of the final comparison with
  100 / 10 / 1 / 0.5.
- **Extra result:** the 95th percentile response time. In the queueing model above with random (exponential) answer
  times it is about 3 times the average, before the extra delay.
- The Phase 3 scores (0017, EXP-011, EXP-007) keep their meaning: they measure the prediction, not the choice.
- **Compared with:** always move, never move, skip short stays (v3's rule: stay shorter than
  max(preparation time + margin + 5, 15) s), B5 and B6 of 0017.
- Every test value is reported, also those where "never move" or a simple rule is as good.

### Consequences
- The AI's server and the ambulance's server area can be different; the shared data format has both
  ([phase-4.md](phases/phase-4.md#shared-data-format)).
- If the AI keeps running on the old server, interruption almost disappears and time over 100 ms becomes the main result.
- Limits for the thesis: load, delay and response times are simulated, not measured in Colombo; the load source is about
  CPUs in China, not GPUs; memory is not modelled; the AI adds no load to the
  server it moves to; the area is small, so the AI is never far from its server; the test runner ignores site visits
  under 10 s, which a live system cannot know in advance, so the results are slightly optimistic.
- Answers 0013's open question 3 (moving because of edge load): yes.

---

## 0020 — Phase 5: timing, safety check and backup plan for a preparation

- **Status:** Accepted (by the team; choice 4, late plans, follows from the main case of 0019, agreed by the supervisor on
  2026-12-30)
- **Date:** 2026-12-30
- **Decided by:** proposed by samadhiniperera (Phase 5 owner) in
  [#89](https://github.com/RidmalChamod/MediEdge-AI/issues/89); agreed by RidmalChamod and Dilumi26 with changes in
  [#98](https://github.com/RidmalChamod/MediEdge-AI/pull/98); check and draft by Claude Code on request

### Context
Phase 4 chooses the edge server. Phase 5 must get the AI ready there in time, move it safely, and react when something
fails. v3 gives a trigger (95 % sure, 5 s margin), a validator and three smaller AI models, but it was written before we
had predictions to test and before [0006](#0006--agents-decide-the-proactive-preparation-on-every-trip) made the medical AI a
third-party service.

v3 starts when P(ready in time) ≥ 95 %. Taken literally, that is already true when the ambulance is far away, so it would
always start at once. We read it as: **wait, but start before the chance of being ready falls below 95 %**.

### Options considered
| # | Question | Options | Chosen |
|---|---|---|---|
| 1 | When to start | at once / wait with v3's 5 s margin / wait with a measured margin | **Wait, with a 10 s margin** (check below) |
| 2 | Preparation times | one total time / a time for each step | **Total time** of 5, 10, 20 and 30 s (0017), always the same or with a spread of 20 %. Times per step after the Docker test |
| 3 | Patient history | copy once / copy, then send the changes / run both servers all the time | **Copy, then send the changes** |
| 4 | Plan is late | reject it / accept it and mark it late | **Accept:** in the main case of 0019 the AI keeps running on the old server |
| 5 | Choice changes during a preparation | cancel at once / after some seconds / never | **After 5 s:** short prediction changes are common (EXP-011) |
| 6 | Smaller AI model | use v3's three smaller models / do not | **Do not:** we cannot change a third-party AI |

### Check: when to start
180 trips at 800 m, 441 migrations, HMM on held-out seeds, preparation rule of 0017, case "the AI stops". When the right
server is predicted within 60 s, the ambulance arrives **at most 8 s earlier than predicted in 95 % of the seconds** (7.9–8.0 s,
learned without each seed). A 5 s margin does not cover that; 10 s does.

Late = prepared, but not ready in time. Interruption and idle time (new server ready, not needed yet) in seconds per trip:

| Preparation time | Rule | Late | Interruption | Idle |
|---|---|---|---|---|
| 10 s | start at once | 1.6 % | 0.80 | 86.8 |
| | wait, 5 s margin | 13.6 % | 1.77 | 12.9 |
| | **wait, 10 s margin** | 1.8 % | 0.82 | 23.2 |
| 20 s | start at once | 7.7 % | 2.66 | 64.2 |
| | wait, 5 s margin | 30.2 % | 3.93 | 11.8 |
| | **wait, 10 s margin** | 7.9 % | 2.66 | 20.3 |
| 30 s | start at once | 16.1 % | 6.15 | 43.2 |
| | wait, 5 s margin | 36.7 % | 7.52 | 10.1 |
| | **wait, 10 s margin** | 16.3 % | 6.18 | 16.5 |

- Waiting does **not** reduce wasted preparations (3.8–4.5 % in every case). Its gain is less reserved server time.
- At 20 and 30 s the late moves come from short warnings, not from the margin: a larger margin does not help.
- Command: `python scripts/sim/check_trigger_timing.py --tag _isd800 --edge-map data/processed/edge_groups_isd800.csv`,
  after `predict_hmm.py` ([data.md §12](data.md#12-rebuild-everything-for-another-tower-layout)).

### Decision
**Timing.** Start when the predicted time to the move ≤ preparation time + 10 s; at once if less time is left. If the
preparation time varies, use the time it stays under in 95 % of cases. The prediction needs a probability of 0.60 or more
(0017). The time is `needed_in_s` of Phase 4, not the time to the next tower site:

| Chosen server | `needed_in_s` |
|---|---|
| The next server | predicted time until the ambulance enters its area |
| A free neighbour (0019), which the ambulance may never enter | predicted time until the ambulance leaves its current area, i.e. the time to the next server |
| Any server chosen for a move that has already happened (a missed move): the server of the ambulance's area, or a free neighbour | 0: start at once, without checking the probability |

PREPARE without a predicted time: **wait**. A move follows within 60 s in only 11.3 % of those seconds at 800 m and
1.2 % at 1732 m ([EXP-007](experiments.md)).

**Steps.** Pull → load → start the GPU → warm up → copy the patient history → ready (v3 and 0007). A failed preparation is
started again once if there is still time, else the backup plan is used.

**Patient history.** The old server stays in charge until the switch.
1. Copy the whole history when the new AI is warm.
2. Send every change after that, each with a number.
3. Switch only if the last number and a checksum are the same on both servers.
4. If they differ, copy again; the AI stays on the old server.

The first copy is part of the preparation time, the last check part of the switch time.

**Safety check.** Reject a plan, from the agents or from L4, when:
- the target server is unknown, down or full (load 99 %, 0019);
- the target does not have enough GPU memory (once measured, 0007);
- the expected response time is over 100 ms on the target but not on the current server;
- another preparation is still running (cancel it first).

The 100 ms rule can overrule the choice of Phase 4. It is therefore a setting, used the same way for every method, and
rejected plans are counted. Phase 4 is reported with and without it.

**Cancel.**
- At once when the target goes down.
- After 5 s in a row in which the target is full. About half of the full moments in the simulated loads last only 1–3 s
  (RidmalChamod, review of #98).
- At once when the ambulance is already in the area of the server that is now chosen and another one is being prepared:
  waiting cannot help there (Dilumi26, review of #102). The same when a free neighbour is chosen for a missed move
  (Dilumi26, review of [#118](https://github.com/RidmalChamod/MediEdge-AI/pull/118)).
- After 5 s in a row in which the choice is "stay" or another server. **No prediction is not a changed choice:** the
  road graph often stops predicting a few seconds before the ambulance arrives, and counting that threw away ready
  preparations (3.54 instead of 2.94 s interruption per trip, B4, 20 s preparation,
  [#102](https://github.com/RidmalChamod/MediEdge-AI/pull/102)).
- 60 s after the last second it was predicted (0017). Without a prediction only this rule applies.

A cancelled preparation counts as wasted. The 5 s are the main value; at once (1 s), 3 and 10 s are extra
checks, all reported. The best value depends on the predictor (Dilumi26, review of #102; interruption per trip, 20 s
preparation): for B4 at once is better (2.43 against 2.82 s), for the HMM 5 s is better (2.83 against 3.47 s).

**Backup plan,** the first that is possible:
1. The L4 plan, when the agents' plan is rejected or too late.
2. Stay on the current server.
3. If the current server is down: the server being prepared, as soon as it is ready.
4. The neighbour with the lowest load that is not down or full; prepare it from the start.

Until 3 or 4 is ready the AI is not running, and this counts as interruption. v3's small model in the ambulance is not
used (choice 6). Failures are test cases: one server fails at a random second of the trip, chosen with a fixed seed, once
for the target and once for the current server.

**Details fixed while building it** (samadhiniperera, #112–#115):
- A rejected plan means: stay, and check again every second. In the numbers it counts once, not every second.
- "Still time" for a second try: the predicted time to the move is at least the planned preparation time. Otherwise the AI
  stays, and that server is not tried again before the ambulance enters another area.
- When the current server is down and nothing is being prepared: first the server chosen by L4, if it passes the safety
  check, started without waiting; then the free server with the lowest load among the ambulance's own area and its
  neighbours. The preparation of a backup is only cancelled when its server goes down or is full for 5 s.
- Failure test cases are the same for every method. "Current": the server of the ambulance's area, at a random second.
  "Target": the server of a random real move, in the 60 s before it. The server stays down until the end of the trip.

**Patient history when the current server fails** (agreed by all three,
[#121](https://github.com/RidmalChamod/MediEdge-AI/issues/121)). The rules above copy it from the old server at the end of the
preparation. If the old server fails before that, there is nothing left to copy. So **the ambulance keeps its own copy**, with
every change, and sends it to the new server. It is also used when the copy on the new server is not complete. These cases are
counted (`backup_own_copy`). The seconds needed to send it are not measured yet and not counted.

**Waiting stays the main rule after the comparison** ([EXP-015](experiments.md#exp-015--start-a-preparation-at-once-or-wait);
agreed by RidmalChamod in [#129](https://github.com/RidmalChamod/MediEdge-AI/pull/129), Dilumi26 asked for the reason to be written
here). By the cost of 0019 alone, waiting is not better: with B6 it costs 0.65 more per trip without a failure and 11.5 more when
the current server fails (20 s preparation). The reason to wait is not in that cost: **a server reserved for one ambulance cannot
serve another one**, and our simulation has one ambulance at a time. With B6, waiting reserves the new server 62 % less. Both
rules are always reported. Starting at once for CRITICAL patients is a proposal for Phase 6
([#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126)).

**Smaller AI model.** Not used. This answers architecture open question 7.

**Shared data.** The four commands of [phase-4.md](phases/phase-4.md#shared-data-format) are enough. The Action
table has an extra `reason` column.

### Consequences
- The engine is scored with the four measures of 0019; the idle time is an extra result.
- The timing check uses the case "the AI stops", the second case of 0019.
- The medical AI must be able to save and load its patient history. This is an assumption about the third party.
- Without a small model in the ambulance, a sudden failure of the current server always causes an interruption.
- `architecture.md`: open question 7 is answered.
- Limits: the margin was compared on the same 180 trips; every simulated ambulance follows the expected route; the preparation
  times, the 20 % spread and the failures are test values.

---

## 0021 — Phase 6: how the agents work and how we test them

- **Status:** Proposed
- **Date:** 2027-01-02
- **Decided by:** questions 1–10 agreed by all three in [#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126); the message
  formats and the points marked "Proposed" are not agreed yet

### Context
[0006](#0006--agents-decide-the-proactive-preparation-on-every-trip) says that four agents decide the preparation on every trip,
with the L4 methods as tools. It does not say which model, when the agents are asked, what they send each other, what happens when
they are wrong or slow, and how we compare them. Phases 4 and 5 also showed that simple methods are strong on normal trips (B6 with
the response time 122.7, LinUCB 126.6, EXP-013), so the test must also contain situations in which a simple method lacks information.

### Options considered
| # | Question | Options | Choice |
|---|---|---|---|
| 1 | Model | large online model / small open model on our own GPU | **Small open model** (Llama 3.2 3B, compared with one other). No patient data leaves our system, and the runs can be repeated |
| 2 | Training | fine-tune at once / ready-made first | **Ready-made first, then LoRA,** so we see what the training adds |
| 3 | When asked | every second / once per decision / only on exceptions (v3) | **Once per decision** (about 4 per trip), **and again on an event** of a fixed list |
| 4 | Numbers | the model calculates / code calculates, the model copies | **Code calculates.** Small models are weak with numbers |
| 5 | Too slow or wrong | wait / fixed fallback | **Time limit, then B6's choice.** The limit is set after the first measurement |
| 6 | Coordinator and B6 | does not see B6's choice / sees it and may change it | **Sees it** (Proposed). B6 is the best method so far, and every change can be checked afterwards |

### Decision
**Agents.** Network (`Dilumi26`), Resource (`RidmalChamod`), Triage (`samadhiniperera`), and the Coordinator, led by `RidmalChamod`
with rules agreed by all. The Coordinator's tool is B6 with the response time; LinUCB is a second version.

**One decision, step by step.**
1. Code builds the messages from the L4 tools.
2. Network, Resource and Triage answer. Each answer is checked; a rejected one is replaced by the answer of the agent's rules,
   written as code (Network: `network_agent.reference`).
3. Code calculates B6's choice for the area the Network Agent named. If it names none (no prediction, or a weak HMM), B6 decides
   for the area the ambulance is in now; if the AI already runs there, it stays. A decision already made for that
   area is kept, as in Phase 4.
4. The Coordinator makes the plan. It is checked with the rules below and the safety check of
   [0020](#0020--phase-5-timing-safety-check-and-backup-plan-for-a-preparation), then the Phase 5 engine carries it out.

If the plan is rejected or too late, B6's choice is used. If that is not possible either, the backup plan of 0020 follows. The
medical AI keeps running while the agents think.

**Messages (Proposed).** Same pattern for all: numbers of the tools in, copied numbers out, an `alert`, and a `reason` of at most 20
words for the log. Full text and examples in #126.

| Agent | Answer | Main checks |
|---|---|---|
| Network | `next_edge`, `in_s`, `prob`, `stay_s`, `stay_open`, `source`, `alert` (none, off_route, low_confidence) | The server was named by a tool; numbers copied from the tool in `source`; no prediction dropped ([#132](https://github.com/RidmalChamod/MediEdge-AI/pull/132)) |
| Resource | per server (stay, next, best neighbour): `status`, `response_ms`, `down_in_s`; `alert` (none, maintenance, server_down, no_good_server) | Numbers and status copied; `going_down` only for a server that a notice names |
| Triage | _Open: `samadhiniperera`_ | |
| Coordinator | `target`, `decision` (keep or change B6's choice), `start` (at_once, wait), `stop_preparation` | Target is one of the three servers and not down, full or going down; "at once" and "stop" only when the rules allow it |

**Events** that start a new decision: the ambulance leaves the planned route, a maintenance notice, a server goes down, the urgency
changes. A running preparation may be stopped only after an event (Proposed).

**Urgency.** CRITICAL: start the preparation at once. ELEVATED and STABLE: wait, as in 0020. If a server is nearly full, a CRITICAL
patient goes first; this needs a small extra test with two ambulances. The scoring is the same for every patient, and the results
are reported per level. The levels are test values with a fixed seed.

**Test.**
- Difficult situations: hospital change, detour, server failure, maintenance notice, the patient gets worse.
- Compared methods: prepare only at the handover, always move, B6, LinUCB, one agent, four agents, four agents without their tools.
- Score: the cost of [0019](#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4). Also: thinking time,
  rejected plans, use of the backup, seconds until an event is noticed, and how often a change of B6's choice made the trip better or worse.
- The thinking time is part of the simulation: a preparation cannot start before the agents have answered.
- Temperature 0 and several seeds.

**To keep the test fair.**
- Events, texts, scoring and values are fixed before any result.
- Normal and difficult trips are reported separately, also if the agents do not win.
- Every method gets the same information wherever it can use it. Otherwise we would measure the extra information, not the agents.
  - The rule "CRITICAL starts at once" is also used for B6 and LinUCB, and all methods get the urgency from the same source
    (agreed by `RidmalChamod` and `Dilumi26` in #126). B6 without this rule stays in the results, to show what the rule itself gives.
  - **Proposed:** B6 is also tested with the notices already translated into server states by code.

### Still open
- The Triage format, the time limit and the second model.
- Does the Triage Agent get the urgency level, or does it work it out from patient data? Proposal: it works it out, and B6 and LinUCB
  get the level from a simple rule in code on the same data, not the true level.
- May the Coordinator change B6's choice in a normal decision too? Proposal: yes, reported separately from the decisions after an event.

### Consequences
- New code for the messages, the checks and the agents; Phase 4's runner and Phase 5's engine stay the same, except that a plan can ask
  to start at once or to stop a preparation.
- Limits for the thesis: urgency levels, events and notices are made up by us; one ambulance at a time, except in the extra test; times
  are measured on our own GPU.
- Plan and tasks: [phase-6.md](phases/phase-6.md).

---

## Template

Copy this block to the bottom of the file, give it the next number, and add a row to the table at the top.

```markdown
## NNNN — Title

- **Status:** Proposed | Accepted | Superseded by NNNN
- **Date:** YYYY-MM-DD
- **Decided by:** (names; supervisor if relevant)

### Context
What problem or question forced a decision?

### Options considered
1. Option A — pros / cons
2. Option B — pros / cons

### Decision
What we chose.

### Consequences
What changes because of this (code, parameters, thesis text, risks).
```
