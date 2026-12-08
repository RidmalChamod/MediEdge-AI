# Architecture — current working draft

| | |
|---|---|
| **Version** | v3.1 |
| **Status** | ⚠️ **Working draft, NOT FINAL.** Discussed and updated in every phase |
| **Based on** | [v3](v3.md) + changes from the proposal presentation |
| **Last updated** | 2026-11-26 (Phase 0) |

This page is a **map of how the system works right now**. Anything here can change after a phase
discussion. When it changes, follow [How to change the architecture](#how-to-change-the-architecture).

## What changed from v3

| # | Area | v3 | v3.1 |
|---|---|---|---|
| 1 | Simulated world (L0 + L1) | Python simulation: OSMnx road graph and an RSRP formula | **SUMO** moves the ambulance on the real road map; **OMNeT++ / Simu5G** simulates the 5G towers, signal and handovers; the two are connected through **TraCI** |
| 2 | L3 Orchestration | Edge service lifecycle manager (simulated) | **Kubernetes in the cloud** starts, moves and stops the AI containers |
| 3 | L2 Virtualisation | Containers on edge servers (simulated lifecycle) | **Docker containers** run the AI models on the edge servers |

Everything else is unchanged from v3: see [v3.md](v3.md) for the full details.

## Layers (v3.1)

| Layer | Name | Role | Tools |
|---|---|---|---|
| L5 | AI agents | 4 specialist agents (Medical, Network, Resource, Coordinator) add clinical judgement and safety checks | Fine-tuned LLMs (LoRA) |
| L4 | Decision | Predicts the next tower, picks the edge server, times the preparation | Python |
| L3 | Orchestration · cloud | Starts, moves and stops the AI containers | **Kubernetes** |
| L2 | Virtualisation · edge | Runs the AI models on the edge servers | **Docker** |
| L1 | Network | 5G with a reserved emergency lane | **OMNeT++ / Simu5G** |
| L0 | Physical | Ambulance, cell towers and edge servers along its route | **SUMO** + real map data |

**Our contribution:** L4 and L5 (what we design and test).
**Building blocks:** L0–L3 (existing tools we set up so L4 and L5 can work).

## Data flow (v3.1)

```mermaid
flowchart LR
    subgraph SIM["Simulated world"]
        SUMO["Road simulator<br/>SUMO · real road map"]
        S5G["5G simulator<br/>OMNeT++ / Simu5G"]
    end
    subgraph SYS["Our system"]
        L4["Decision (L4)<br/>predict → choose → time"]
        L3["Orchestrator (L3)<br/>Kubernetes · cloud"]
        L2["Edge server (L2)<br/>Docker: AI model READY"]
    end
    L5["Multi AI Agents (L5)<br/>Medical · Network · Resource · Coordinator"]

    SUMO -- "ambulance position" --> S5G
    S5G -- "tower switches + signal strength" --> L4
    L4 -- "PREPARE order" --> L3
    L3 -- "pull, load, warm up" --> L2
    L4 -. "only if something unexpected happens" .-> L5
    L5 -- "advice + a grade after each trip" --> L4
```

## The four decisions (L4)

| Step | Question | Method (v3) |
|---|---|---|
| 1. Predict | Which tower comes next? | HMM probability model; tiered PREPARE / STANDBY |
| 2. Choose | Which edge server? | LinUCB contextual bandit |
| 3. Time & size | When to start, which model size? | Risk-aware readiness trigger (95% confidence) + model variant selector |
| 4. Prepare | Get the AI ready | Container lifecycle (download, load, GPU init, warm up → READY) |

## Real data used to set up the simulation

| Data | Used for |
|---|---|
| OpenStreetMap | Road map for SUMO |
| OpenCelliD | Real tower sites for the 5G simulation |
| Signal readings (RSRP) | Tuning the 5G model |

## Open questions for this version
These are **not decided**. They are discussed in phase meetings, and each answer becomes a decision record.

1. ~~Study area (v3 says Aveiro; the Phase 0 plan mentions Kandy).~~ Decided: Colombo, 4 × 4 km around the National Hospital → [decision 0003](../decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo).
2. How the Python decision engine connects to SUMO + Simu5G → [decision 0001](../decisions.md#0001--how-the-python-system-connects-to-the-simulators).
3. ~~Real Kubernetes/Docker deployment, or simulated container timing based on them?~~ Decided: measure with real Docker, simulate for experiments, validate on a small Kubernetes testbed → [decision 0007](../decisions.md#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed).
4. Which baselines (v3 list vs the presentation list A–E).
5. Numeric parameters (towers, radius, edge servers, …): v3 values stay as reference until changed.

---

## How to change the architecture

1. **Discuss** the change in a team or supervisor meeting.
2. **Write a decision record** in [decisions.md](../decisions.md): what changes, options considered, why.
3. **Freeze the old version:** copy this page to `vX.Y.md` in this folder (do not edit frozen copies afterwards).
4. **Update this page:** new version number, date, and the "What changed" table.
5. **Add a row** to the version history below.
6. **Update** the root `README.md` if the summary or diagram changed, and the status in [docs/README.md](../README.md).
7. Do it all in **one pull request** so another member reviews it.

### Version numbers
- **Minor (v3.1 → v3.2):** a layer's tool or method changes, or parameters change.
- **Major (v3.x → v4):** layers are added or removed, or the core idea of L4/L5 changes.

## Version history

Newest first. Every entry links to the decision record(s) and the phase where it was agreed.

| Version | Date | Phase | Summary | Decision |
|---|---|---|---|---|
| v3.1 | 2026-11-26 | 0 | Working draft based on v3 plus changes shown in the proposal presentation: **simulated world** SUMO (ambulance movement) + OMNeT++ / Simu5G (5G towers, handovers), connected via TraCI, replacing the Python-only road/signal simulation of v3; **L3** Kubernetes in the cloud; **L2** Docker containers on the edge servers. Everything else unchanged from v3 | [0002](../decisions.md#0002--architecture-v31-as-the-working-draft) |
| v3 | before 2026-11-25 | — | Original *Solution Architecture v3* document. Summary: [v3.md](v3.md) | — |

## Original documents

Kept unchanged in [source/](source/) for reference. When a new architecture document is written (e.g. v4), add it there and list it here.

| File | What it is |
|---|---|
| [Solution_Architecture_v3.pdf](source/Solution_Architecture_v3.pdf) | Solution Architecture v3 |
| [Proposal_Presentation_2026.pdf](source/Proposal_Presentation_2026.pdf) | FYP proposal presentation 2026 (Group 14) |
