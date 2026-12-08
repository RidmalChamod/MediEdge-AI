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
| [0004](#0004--tower-layout-method-hetnet-grid-driven-by-population) | Tower layout method: HetNet grid driven by population | Accepted (values open) | 2026-11-29 |
| [0005](#0005--radio-model-and-parameters) | Radio model and parameters | Accepted | 2026-11-29 |
| [0006](#0006--agents-decide-the-proactive-preparation-on-every-trip) | Agents decide the proactive preparation on every trip | Proposed | 2026-12-05 |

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

- **Status:** Accepted (method). Numbers still open, see below.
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

- **Status:** Proposed (to confirm with the team and the supervisor)
- **Date:** 2026-12-05
- **Decided by:** RidmalChamod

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
- Open, to discuss separately:
  - Name clash: v3's own L5 "Medical Agent" vs the third-party medical AI service; one of them should be renamed.
  - The third-party service is a black box with state (patient context), so v3's model-variant selector may not apply.
  - Video-call continuity is not yet a metric.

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
