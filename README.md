# MediEdge AI

**Route-Aware Edge-AI Service Continuity for Intelligent Ambulance Services**
Final Year Project, Group 14, Faculty of Engineering, University of Peradeniya

## The problem in one paragraph

An ambulance streams patient data (ECG, SpO2, BP, video) over 5G to an AI model running on an
edge server next to the cell tower. When the ambulance hands over to the next tower, the model
has to be copied, loaded and warmed up on the next edge server. That takes **25–67 seconds**,
and the AI is unavailable for that whole time. MediEdge AI uses the ambulance's route to predict
the next tower, pick the best edge server, and start preparing the model early enough that it
is **ready before the ambulance arrives**.

**Research question:** Can we achieve zero AI downtime in a moving ambulance by using its route to prepare ahead?

**Target:** zero AI downtime in at least 95% of trips, without dropping below the patient's minimum model accuracy.

## Architecture (six layers)

| Layer | Name | What it does | Ours? |
|---|---|---|---|
| L5 | Agent | 4 fine-tuned Llama 3.2 3B agents (Medical, Network, Resource, Coordinator) handle exceptions and feed L4 | **Contribution** |
| L4 | Decision | HMM next-tower prediction, LinUCB edge scoring, risk-aware 95% readiness trigger | **Contribution** |
| L3 | Orchestration | Starts, moves and stops AI containers; context transfer at handover | Building block |
| L2 | Virtualisation | Containers and GPU memory on the edge servers | Building block |
| L1 | Network | 5G RAN, A3 handover, emergency network slice (15 PRBs) | Building block |
| L0 | Physical | Ambulance, Kandy road network, gNBs, edge servers, hospital, cloud | Building block |

Full details: [docs/architecture/overview.md](docs/architecture/overview.md).

## Simulation toolchain

```
OpenStreetMap ──► SUMO (ambulance movement) ◄──TraCI──► OMNeT++ / Simu5G (5G towers, handovers)
OpenCelliD    ──► real tower sites                              │
RSRP readings ──► calibrate signal model                        ▼
                                              Python: L4 decision engine + L5 agents
```

## Repository layout

```
MediEdge-AI/
├── config/            Simulation parameters (single source of truth): params.yaml
├── data/              raw/ (downloaded, not in git) and processed/ (small derived files)
├── docs/              All documentation: start at docs/README.md
│   ├── architecture/  System design
│   ├── setup/         Tool installation guides (OMNeT++, Simu5G, SUMO, Python)
│   ├── data/          How each dataset is collected and processed
│   ├── decisions/     Decision records: why we chose what we chose
│   ├── meetings/      Meeting notes
│   └── roadmap.md     Phases and task checklist
├── scripts/           Runnable scripts (data download, SUMO network build, env check)
├── sim/               Simulator projects: sumo/ and omnetpp/
└── src/mediedge/      Python package (L4 decision engine, L5 agents; grows from Phase 1)
```

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/check_env.py               # what is installed and what is missing
python scripts/data/download_osm.py       # Kandy road map -> data/raw + data/processed
```

Then follow the Phase 0 checklist in [docs/roadmap.md](docs/roadmap.md).

## Team

| Member | Role |
|---|---|
| Member 1 | _TBD_ |
| Member 2 | _TBD_ |

Supervisor(s): _TBD_

## Working together

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first commit: branch naming, commit messages and where documentation goes.
