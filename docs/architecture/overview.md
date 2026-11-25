# Architecture overview

Living summary of **Solution Architecture v3** (`Solution_Architecture_v3.pdf` in this folder).
When the design changes, update this file and add a decision record.

## Layers

```
L5  Agent layer          Medical · Network · Resource · Coordinator (Llama 3.2 3B + LoRA each)
L4  Decision layer       HMM route planner · LinUCB edge scorer · probabilistic trigger   ← core contribution
L3  Orchestration        Edge service lifecycle, context transfer, PRB reservation, metrics
L2  Virtualisation       Containers on 6 edge servers, GPU memory, priority preemption
L1  Network              5G RAN (25 gNBs), A3 handover, backhaul, 5G core functions, emergency slice
L0  Physical             Ambulance (OBU), road network, gNBs, edge servers, hospital, cloud
```

## L0 — Physical
- **Ambulance OBU**: 5G modem, GPS (1 s), ECG (~1 Mbps), SpO2/BP (~100 kbps), camera (5–20 Mbps), on-board NANO model as fallback.
- **Road network**: OpenStreetMap via OSMnx. Nodes = intersections, edges = road segments (length, speed, travel time).
- **gNBs**: 25, placed at road nodes by K-Means (or real OpenCelliD sites), 500 m radius, 100 PRBs, 100 Mbps.
- **Edge servers**: 6 (E0–E5), heterogeneous: four 16 GB GPU nodes, two 8 GB GPU nodes in multiplexing mode. 10 Gbps backhaul and edge-to-edge.
- **Hospital**: full model always loaded. **Cloud**: 80 ms one-way, last resort.

## L1 — Network
- RSRP(d) = P_tx − PL(d0) − 10·n·log10(d/d0), with P_tx = 30 dBm, PL(d0) = 20 dB, n = 3.5, coverage threshold −100 dBm. *n is to be calibrated from Kandy RSRP data.*
- A3 handover: neighbour > serving + 3 dB for 10 consecutive steps. 50 ms UPF re-anchoring.
- Emergency slice: 15 PRBs reserved per gNB on the route, 500 Mbps backhaul guarantee. Scenario A (no slicing) vs B (slicing).
- Telemetry: RSRP every 500 ms, PRB load every 1 s, NWDAF handover prediction every 500 ms, backhaul utilisation and 10 s rolling σ.

## L2 — Virtualisation
- AI inference container 3.2 GB image, 3.8 GB GPU. Four agent containers per edge (9 GB VRAM total on full nodes).
- Lifecycle: NOT_EXISTS → IMAGE_PULLING → LOADING → GPU_INIT → WARMING_UP (5 s) → **READY** → CONTEXT_SAVING → SUSPENDED.
- Priority preemption P0 (ambulance) to P4 (consumer). Time-of-day background load model.

## L3 — Orchestration
- Accepts batch commands (PREPARE + STANDBY) from the Coordinator with a `cancel_if` condition.
- Registration at trip start, continuous preparation management, context transfer at each handover, cleanup, hospital handoff (ETA < 3 min).
- Metrics collector: service_available, serving edge/gNB, model variant, latency, RSRP, PRBs, GPU load, agent invocations, bandit reward, HMM distribution, trigger σ.

## L4 — Decision (core contribution)
1. **Probabilistic HMM route planner** — states are gNBs, observations are RSRP. Network Agent updates P(next gNB) every 500 ms. Tiers: P ≥ 0.60 PREPARE, 0.20–0.60 STANDBY, < 0.20 monitor.
2. **gNB coverage analyser** — entry/exit/dwell time of the route through each coverage circle.
3. **ETA calculator** — every 1 s.
4. **LinUCB edge scorer** — context = [ETA, patient criticality, time of day, PRB load, GPU load, model cached]. Reward graded by Medical Agent after each trip. Method F weighted score for the first 5 trips.
5. **Model variant selector** — largest variant with prep_time + margin ≤ ETA that meets the patient's minimum accuracy; else cloud.
6. **Risk-aware trigger** — fire when P(T_prep ≤ ETA − margin) ≥ 0.95, with σ_combined² = σ_bw_time² + σ_prep_time².
7. **Serving gNB tracker** — A3 logic.

Hard-constraint validator checks every agent plan (accuracy, latency ≤ 100 ms, prep time vs ETA, GPU memory).

## L5 — Agents
- Invoked only on exceptions E1–E10 (2–5 times per trip). Safe default: switch to on-board NANO immediately.
- Specialists run in parallel with a 200 ms timeout; Coordinator 300 ms.
- Continuous roles: Network Agent → HMM distribution + σ_bandwidth; Resource Agent → σ_prep_time; Medical Agent → bandit reward.
- Fine-tuning: 2,500 oracle-labelled examples per agent from simulation, LoRA r=16 α=32.

## Evaluation
Primary metrics: service interruption time and ratio, wasted preparations, prediction accuracy,
edge execution ratio, agent resolution time, bandit learning curve, HMM accuracy, trigger earliness.
Scenarios: normal, edge overload, gNB overload, cell outage, slow backhaul, multiple ambulances,
peak load, random layout, 15/25/40 gNB density, and three ablations (bandit, HMM, trigger).

All numeric parameters: [config/params.yaml](../../config/params.yaml).
