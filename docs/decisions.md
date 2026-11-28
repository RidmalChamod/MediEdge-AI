# Decision records

One section per important decision, numbered in order. Add a new one at the bottom by copying the [template](#template).
Never delete a record; if a decision changes, write a new one and mark the old one *Superseded by NNNN*.

**Every architecture change needs a decision record** (see [architecture.md](architecture/architecture.md#how-to-change-the-architecture)).

These records answer the examiner's favourite question: *"Why did you do it this way?"*

| No. | Title | Status | Date |
|---|---|---|---|
| [0001](#0001--how-the-python-system-connects-to-the-simulators) | How the Python system connects to the simulators | Open | 2026-11-25 |
| [0002](#0002--architecture-v31-as-the-working-draft) | Architecture v3.1 as the working draft | Accepted | 2026-11-26 |
| [0003](#0003--study-area-4--4-km-box-around-the-national-hospital-colombo) | Study area: 4 × 4 km box around the National Hospital, Colombo | Accepted | 2026-11-28 |

---

## 0001 — How the Python system connects to the simulators

- **Status:** Open
- **Date:** 2026-11-25 (updated 2026-11-26)
- **Decided by:** _team_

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
   − Does not use Simu5G.

### Decision
_To be decided by the team._

### Tool versions (fill in once installed)
| Tool | Version | Notes |
|---|---|---|
| OMNeT++ | | |
| INET | | |
| Simu5G | | |
| SUMO | | |
| Python | | |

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
