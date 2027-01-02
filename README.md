<div align="center">

# 🚑 MediEdge AI

### Route-Aware Edge-AI Service Continuity for Intelligent Ambulance Services

<!-- Final Year Project · Group 14 · Faculty of Engineering, University of Peradeniya -->

**Current phase:** Phase 4 — LinUCB edge scorer · Phase 5 — L4 decision engine (in parallel) &nbsp;·&nbsp; **Architecture:** v3.2 (proposed, working draft) &nbsp;·&nbsp; [📊 Project status](docs/README.md)

</div>

---

## ▶ Run the prototype (SparkX '26 Submission 4)

A web app with three views: the **ambulance crew**, the **network control room** and the **hospital**. No login, no API keys, no paid services.

**Hosted app:** HOSTED_URL

**On your computer, with Docker** (Docker Desktop or Docker Engine with Compose v2):
```bash
git clone --branch submission-4 --depth 1 https://github.com/RidmalChamod/MediEdge-AI.git
cd MediEdge-AI
docker compose up --build
```

**Or with Python 3.12**, after the same clone and `cd`:
```powershell
# Windows PowerShell
py -3.12 -m venv .venv-web
.venv-web\Scripts\python -m pip install -r webapp/requirements.txt
.venv-web\Scripts\python -m uvicorn webapp.backend.app:app --port 8000
```
```bash
# Linux / macOS
python3.12 -m venv .venv-web
.venv-web/bin/python -m pip install -r webapp/requirements.txt
.venv-web/bin/python -m uvicorn webapp.backend.app:app --port 8000
```

Open **http://localhost:8000**. Sample staff, ambulances, hospitals and trips load by themselves. Stop with Ctrl+C. Port 8000 in use? With Docker, copy `.env.example` to `.env` and set `WEB_PORT=8080`; with Python, use `--port 8080`.

**Core journey (about 3 minutes):**
1. **I'm in the ambulance** → choose any name and ambulance → **Start work** → **View call** → **Go to patient** → **Start care**.
2. Watch the readings. When the AI moves to another computer, the screen says so. After about 30 seconds the oxygen falls: **I've seen this**.
3. **We've arrived** → **Send to hospital** → **Finish trip**: the summary compares the trip with today's method.
4. In two more browser tabs, open **I'm watching the network** (**Watch** the driving ambulance) and **I'm at the hospital** (**Confirm report**).

```mermaid
flowchart LR
    B["Browser<br/>HTML, CSS, JavaScript<br/>crew · network · hospital"] -- "REST, every second" --> A["FastAPI backend<br/>trips, warnings, reports"]
    A --> D[("SQLite, or Postgres when hosted<br/>shifts, trips, readings, notes")]
    R["Recorded trips (JSON)<br/>SUMO + Simu5G + our decision engine"] --> A
```

More: [webapp/README.md](webapp/README.md) · **Known limitations and sample data:** [docs/submission-4/LIMITATIONS.md](docs/submission-4/LIMITATIONS.md) · **AI-use disclosure:** [docs/submission-4/README.md](docs/submission-4/README.md)

---

## The problem

> *Heart attack. Racing to the hospital. A paramedic is alone with the patient.
> The AI reads the heartbeat and guides the paramedic.
> The ambulance passes a cell tower. **The AI goes silent.***

The AI runs on an **edge server beside each cell tower**, not inside the ambulance. When the ambulance
switches towers, the AI has to be copied, loaded and warmed up on the next server, which takes **25–67 seconds**.
During that gap the paramedic has no AI support. Every second can cost a life.

## Research question

> **Can we achieve zero AI downtime in a moving ambulance by using its route to prepare ahead?**

| # | Objective |
|---|---|
| 01 | **Predict the next tower** using the road map |
| 02 | **Pre-load the AI** before the ambulance arrives |
| 03 | **Pick the best edge server** from the available resources |
| 04 | **Leave no AI gap** in 95%+ of trips |

## How it works

Four decisions, made in order. Each one removes a source of failure:

| 1 · Predict | 2 · Choose | 3 · Time & size | 4 · Prepare |
|---|---|---|---|
| Which tower comes next? | Which edge server? | When to start, which model size? | Get the AI ready |
| HMM probability model | LinUCB learner | Risk-aware readiness (95% sure) | Container lifecycle → READY |
| *Handles: route* | *Handles: server load* | *Handles: timing & bandwidth* | *Result: ready on arrival* |

On every trip, four specialist **AI agents** (Triage, Network, Resource, Coordinator) make these decisions, using
the algorithms above as tools. A safety check verifies every plan, with the algorithms' choice as fallback, and after
each trip the Triage Agent grades the outcome so the system learns.

## Architecture

> ⚠️ **Not final.** This is the current working draft (**v3.2, proposed**). It is reviewed in every phase and may change.
> Details and history: [docs/architecture/architecture.md](docs/architecture/architecture.md)

| Layer | Name | Role | Tools |
|---|---|---|---|
| **L5** | **AI agents** | Decide the preparation on every trip, using L4 as tools | Fine-tuned LLMs (LoRA) |
| **L4** | **Decision tools** | Predict the next tower, score the servers, time the preparation; safe fallback | Python |
| L3 | Orchestration · cloud | Start, move and stop AI containers | Kubernetes |
| L2 | Virtualisation · edge | Run AI models on edge servers | Docker |
| L1 | Network | 5G with a reserved emergency lane | OMNeT++ / Simu5G |
| L0 | Physical | Ambulance, cell towers, edge servers | SUMO + real map data |

**Bold = our contribution** (what we design and test). L0–L3 are standard building blocks we set up.

```mermaid
flowchart LR
    subgraph SIM["Simulated world"]
        SUMO["🚑 SUMO<br/>road simulator"]
        S5G["📡 OMNeT++ / Simu5G<br/>5G simulator"]
    end
    subgraph SYS["Our system"]
        L5["🤖 AI Agents (L5)<br/>decide every trip"]
        L4["🧠 Decision tools (L4)<br/>predict · choose · time"]
        VAL["🛡️ Safety check"]
        L3["☁️ Orchestrator (L3)<br/>Kubernetes"]
        L2["🖥️ Edge server (L2)<br/>Docker: AI READY"]
    end
    SUMO -- "position" --> S5G
    S5G -- "handovers + signal" --> L4
    L5 -- "ask" --> L4
    L4 -- "numbers" --> L5
    L5 -- "plan" --> VAL
    L4 -. "fallback" .-> VAL
    VAL -- "PREPARE" --> L3
    L3 -- "pull, load, warm up" --> L2
```

## Success targets

| AI downtime during a switch | Ready before arrival | Wasted preparations | Patient's minimum accuracy |
|:---:|:---:|:---:|:---:|
| **0 s** | **≥ 95%** of trips | **Fewer** than baselines | **Always** kept |

## Project plan

| Phase | Name | Status |
|---|---|---|
| 0 | Foundation: install tools and collect data | 🟢 Done |
| 1 | Road graph & simulator | 🟡 Work done; end review left |
| 2 | Handover model (A3) | 🟡 Work done; end review left |
| 3 | HMM build + validate | 🟢 Done (EXP-007; review 2027-01-01) |
| 4 | LinUCB edge scorer | 🟡 In progress (servers and test runner done; 0019 agreed by the supervisor) |
| 5 | L4 decision engine | 🟡 In progress (engine and comparison done, EXP-015; end review left) |
| 6 | LLM agents (LoRA) | ⚪ Not started |
| 7 | Full evaluation | ⚪ Not started |
| 8 | Conference paper draft | ⚪ Not started |
| 9 | Thesis write-up | ⚪ Not started |

Details per phase: [docs/phases/](docs/phases/)

**Deliverables:** route-aware simulator · trained AI models & agents · evaluation results · conference paper · final year thesis

## Repository structure

```
MediEdge-AI/
├── docs/                  📚 All documentation
│   ├── README.md          Start here: project status + map of all docs
│   ├── project.md         Charter, team, glossary
│   ├── architecture/      Current architecture (not final), v3, original PDFs
│   ├── phases/            One file per phase: plan · log · review
│   ├── setup.md           Tool installation guides
│   ├── data.md            Dataset guides
│   ├── experiments.md     Experiment log
│   └── decisions.md       Why we chose what we chose
├── data/                  raw/ (not in git) · processed/
├── scripts/               Data download, SUMO network build, environment check
├── sim/                   SUMO and OMNeT++ projects
├── src/mediedge/          Python code (L4 decision engine, L5 agents)
├── webapp/                Web app: backend, frontend, sample data (Submission 4)
├── CONTRIBUTING.md        How we work together
└── CHANGELOG.md           Project milestones
```

## Getting started

1. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/README.md](docs/README.md).
2. Set up your machine: [docs/setup.md](docs/setup.md).
3. Python environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1          # Linux/WSL: source .venv/bin/activate
   pip install -r requirements.txt
   python scripts/check_env.py
   ```

## Team

Members, roles and supervisor(s): [docs/project.md#team](docs/project.md#team).

---

<div align="center">
MediEdge AI · Group 14 · University of Peradeniya · 2026
</div>
