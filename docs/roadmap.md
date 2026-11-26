# Roadmap

Plan to the end of Semester 8 (16 weeks), from the proposal presentation. The plan can change in every phase.
Tick tasks as they finish and write the owner's initials next to each task when it is picked up.

| Phase | Weeks |
|---|---|
| **0 — Foundation** | ~1 |
| 1 — Road graph & simulator | 0–2 |
| 2 — Handover model (A3) | 1–3 |
| 3 — HMM build + validate | 2–5 |
| 4 — LinUCB edge scorer | 4–7 |
| 5 — L4 decision engine | 5–9 |
| 6 — LLM agents (LoRA) | 7–11 |
| 7 — Full evaluation | 10–13 |
| 8 — Conference paper draft + thesis write-up | 12–16 |

---

## Phase 0 — Foundation (current)

Work in parallel; nobody waits for anybody. Meet at the end of the week and go through the
**verification** column together. Roles: to be decided by the team.

### Repository and documentation
- [x] Create repository structure, README, CONTRIBUTING, docs skeleton
- [ ] Push to GitHub (private), add both members as collaborators, protect `main`
- [ ] Copy `Solution_Architecture_v3.pdf` and the proposal PDF into `docs/architecture/`
- [ ] Fill in team names and supervisor in `README.md`
- [ ] Both members: clone, create `.venv`, `pip install -r requirements.txt`, run `python scripts/check_env.py`

### Tools
| Task | Priority | Owner | Verification | Done |
|---|---|---|---|---|
| Install OMNeT++ + Simu5G | P2 | | A Simu5G NR example runs to the end | [ ] |
| Install SUMO | P2 | | `sumo-gui` opens and runs a test road file | [ ] |

### Data
| Task | Priority | Owner | Verification | Done |
|---|---|---|---|---|
| Download road map (OpenStreetMap) | P1 | | OSM file saved; details recorded in `docs/data/01-osm-road-map.md` | [ ] |
| Collect OpenCelliD tower data | P1 | | Filtered CSV saved; details recorded in `docs/data/02-opencellid.md` | [ ] |
| Collect RSRP signal data | P3 | | Data saved; details recorded in `docs/data/03-rsrp-signal-data.md` | [ ] |

### End-of-week check (both members)
- [ ] Each tool demo runs on **both** laptops
- [ ] Exact tool versions written in `docs/setup/`
- [ ] Open questions below discussed
- [ ] Meeting notes written in `docs/meetings/`

### Open questions (to be decided by the team)
1. **Study area** — Architecture v3 says Aveiro (Portugal); the Phase 0 plan mentions Kandy.
2. **Simulator stack** — v3 computes signal strength with a Python formula; the presentation uses OMNeT++/Simu5G + SUMO via TraCI. → [0002](decisions/0002-simulation-toolchain.md)
3. **Baselines** — v3 and the presentation list different baselines.
4. **Orchestration** — the presentation says Kubernetes + Docker; v3 models the container lifecycle as simulated states.
5. **Team size** — the Phase 0 plan assumes 3 people; we are 2.
