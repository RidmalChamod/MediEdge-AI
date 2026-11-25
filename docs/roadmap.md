# Roadmap

Plan to the end of Semester 8 (16 weeks), from the proposal presentation. Tick tasks as they finish
and write the owner's initials next to each task when it is picked up.

| Phase | Weeks | Goal |
|---|---|---|
| **0 — Foundation** | ~1 | Tools installed, raw data collected, repository and docs in place |
| 1 — Road graph & simulator | 0–2 | Kandy SUMO network, gNB placement, SUMO ↔ Simu5G coupling |
| 2 — Handover model (A3) | 1–3 | Serving-gNB tracker, RSRP model calibrated to Kandy data |
| 3 — HMM route planner | 2–5 | Next-gNB probability distribution, tiered PREPARE / STANDBY |
| 4 — LinUCB edge scorer | 4–7 | Bandit with Method F cold start |
| 5 — L4 decision engine | 5–9 | Coverage analyser, ETA, variant selector, probabilistic trigger |
| 6 — LLM agents (LoRA) | 7–11 | 4 specialist agents, fine-tuning data, timeout policy |
| 7 — Full evaluation | 10–13 | Baselines A–E vs ours, ablations, scenarios |
| 8 — Paper + thesis | 12–16 | Conference paper draft, thesis write-up |

---

## Phase 0 — Foundation (current)

Both members work in parallel; nobody waits for anybody. Meet at the end of the week and go
through the **verification** column together.

Suggested split (roles are not final, change freely):
**Member A = simulators**, **Member B = data**. Repository and docs are shared.

### Repository and documentation
- [x] Create repository structure, README, CONTRIBUTING, docs skeleton
- [ ] Push to GitHub (private), add both members as collaborators, protect `main`
- [ ] Copy `Solution_Architecture_v3.pdf` and the proposal PDF into `docs/architecture/`
- [ ] Fill in team names and supervisor in `README.md`
- [ ] Both members: clone, create `.venv`, `pip install -r requirements.txt`, run `python scripts/check_env.py`

### Tools (priority P2)
| Task | Owner | Verification | Done |
|---|---|---|---|
| Install OMNeT++ + INET + Simu5G | | An NR example from Simu5G runs to the end in Qtenv and in Cmdenv | [ ] |
| Install SUMO | | `sumo-gui` opens; `python scripts/sumo/build_sumo_net.py` builds the Kandy net and runs the test trips | [ ] |

### Data (priority P1 first, then P3)
| Task | Priority | Owner | Verification | Done |
|---|---|---|---|---|
| Download Kandy road map (OSM) | P1 | | `data/raw/osm/kandy_drive.osm` exists; graph node/edge counts recorded in `docs/data/01-osm-road-map.md` | [ ] |
| Collect OpenCelliD tower data for Kandy | P1 | | `data/processed/opencellid_kandy.csv` exists; count per operator and per radio type recorded | [ ] |
| Collect RSRP signal data for Kandy | P3 | | At least one drive-test log (RSRP + GPS) along a Kandy route, stored and described | [ ] |

### End-of-week check (both members)
- [ ] Each tool demo runs on **both** laptops (or one shared machine is agreed in a decision record)
- [ ] Exact tool versions written in `docs/setup/` and in decision record 0002
- [ ] All open questions in `docs/decisions/` reviewed (see below)
- [ ] Meeting notes written in `docs/meetings/`

### Open questions to settle in Phase 0
These come from differences between the architecture v3 document and the proposal presentation.
Each needs a decision record before Phase 1 starts.

1. **Study area** — v3 doc says Aveiro (Portugal); Phase 0 plan says Kandy. → [0001](decisions/0001-study-area-kandy.md) (proposed: Kandy)
2. **Simulator stack** — v3 doc computes RSRP with a Python formula; the presentation uses OMNeT++/Simu5G + SUMO via TraCI. Which one produces the numbers in the thesis? → [0002](decisions/0002-simulation-toolchain.md)
3. **Baselines** — v3 doc lists Baselines A–D + Methods E/F + agent variants; the presentation lists A Reactive, B Fixed timer, C No route prediction, D Always full model, E Speed-only learning. Pick one list.
4. **Orchestration realism** — presentation says Kubernetes + Docker (L2/L3); v3 doc models container lifecycle as simulated states. Real containers or simulated timing?
5. **Team size** — Phase 0 plan assumes 3 people; we are 2. Re-check the 16-week plan for load.
