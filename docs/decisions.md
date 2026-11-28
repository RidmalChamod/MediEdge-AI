# Decision records

One section per important decision, numbered in order. Add a new one at the bottom by copying the [template](#template).
Never delete a record; if a decision changes, write a new one and mark the old one *Superseded by NNNN*.

**Every architecture change needs a decision record** (see [architecture.md](architecture/architecture.md#how-to-change-the-architecture)).

These records answer the examiner's favourite question: *"Why did you do it this way?"*

| No. | Title | Status | Date |
|---|---|---|---|
| [0001](#0001--how-the-python-system-connects-to-the-simulators) | How the Python system connects to the simulators | Open | 2026-11-25 |
| [0002](#0002--architecture-v31-as-the-working-draft) | Architecture v3.1 as the working draft | Accepted | 2026-11-26 |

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
