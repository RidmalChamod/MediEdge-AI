# Project

Charter, team and glossary in one page.

- [Charter](#charter)
- [Team](#team)
- [Glossary](#glossary)

---

## Charter

What the project is, why we do it, and how we know we have succeeded.
Source: FYP proposal presentation 2026 (Group 14). Update this section if the supervisor changes the scope.

### Problem

A paramedic is alone with a critical patient (e.g. a heart attack) in a moving ambulance. An AI model reads
the patient's vital signs and guides the paramedic. The AI runs on an **edge server beside each cell tower**,
not inside the ambulance. When the ambulance switches towers, the AI must be copied, loaded and warmed up
on the next edge server, which takes **25–67 seconds**. During that gap the AI is silent.

### Research question

> Can we achieve zero AI downtime in a moving ambulance by using its route to prepare ahead?

### Objectives

1. **Predict the next tower** using the road map.
2. **Pre-load the AI** before the ambulance arrives.
3. **Pick the best edge server** from the available resources.
4. **Leave no AI gap** in 95%+ of trips.

### Research gap (from the literature review)

| Area                 | What exists                      | What is missing                                    |
| -------------------- | -------------------------------- | -------------------------------------------------- |
| Connected ambulances | 5G works and beats 4G            | AI stays fixed; it never follows the ambulance     |
| Service migration    | Knows when and where to move AI  | Assumes a fixed move time; the real gap is 25–67 s |
| Running AI models    | Selects the right model and size | Load time always assumed fixed (2 s)               |
| Mobility prediction  | Predicts the next tower          | Only 5 s ahead; one guess only                     |
| Intelligent learning | Learns the best server over time | Speed only; the patient is never considered        |
| AI agents            | Agents negotiate the network     | Takes 7–40 s; too slow for emergencies             |

### Scope

| In scope (our contribution)       | Building blocks (set up, not invented)                       |
| --------------------------------- | ------------------------------------------------------------ |
| L4 Decision layer, L5 Agent layer | L0 Physical, L1 Network, L2 Virtualisation, L3 Orchestration |

Architecture details: [architecture/architecture.md](architecture/architecture.md) (not final).

### Success targets

| Measure                                               | Target               |
| ----------------------------------------------------- | -------------------- |
| AI service downtime during a switch                   | 0 s                  |
| AI ready before the ambulance arrives                 | ≥ 95% of trips       |
| Wasted preparations (prepared on a server never used) | Fewer than baselines |
| Model meets the patient's minimum accuracy            | Always               |

**Hypothesis:** our system achieves zero AI downtime in at least 95% of ambulance trips, while the reactive baseline cannot.
If we miss 95%, the baselines show which part failed.

### Deliverables

1. Route-aware simulator
2. Trained AI models and agents
3. Evaluation results
4. Conference paper
5. Final year thesis

### Backup plans

| Risk                             | Backup                                  |
| -------------------------------- | --------------------------------------- |
| Route prediction not good enough | Use the planned route                   |
| AI agent too slow                | Small AI on the ambulance keeps working |

### Timeline

16 weeks to the end of Semester 8. Phases: see the phase table in the root [README](../README.md#project-plan) and [phases/](phases/).

---

## Team

### Members

| Name          | GitHub username | Role(s)                   | Main areas |
| ------------- | --------------- | ------------------------- | ---------- |
| Dilumi Vindya | Dilumi26        | To be decided by the team |            |
|               |                 | To be decided by the team |            |
|               |                 | To be decided by the team |            |

### Supervisor(s)

| Name | Role | How / when we meet |
| ---- | ---- | ------------------ |
|      |      |                    |

### Responsibilities

Roles are not split yet. When they are, write them here: who owns which layer, tool or dataset,
and who reviews whose pull requests.

### How we communicate

| Channel               | Used for                                                                                                               |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| GitHub Issues         | Every task (one issue per task)                                                                                        |
| GitHub Pull Requests  | Every change to the repository, reviewed by at least one other member                                                  |
| GitHub Project board  | Seeing who is doing what                                                                                               |
| Chat (WhatsApp, etc.) | Quick questions only. **Anything decided in chat or a meeting must be written in the repo** (issue or decision record) |

### Working agreements

- Update the status in [docs/README.md](README.md) at least once a week.
- Review other members' pull requests within _(to be agreed)_.
- Team meeting: _(day/time to be agreed)_.

---

## Glossary

Shared words, so all members (and the thesis) use the same meaning. Add terms as you meet them.

### 5G / network

| Term              | Meaning                                                                                                                    |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------- |
| **gNB**           | 5G base station (cell tower)                                                                                               |
| **RAN**           | Radio Access Network: the radio part of the mobile network (gNBs)                                                          |
| **PRB**           | Physical Resource Block: the unit of radio capacity a gNB gives to users                                                   |
| **RSRP**          | Reference Signal Received Power (dBm): how strong a tower's signal is at the phone/modem                                   |
| **Handover**      | Switching the connection from one gNB to another                                                                           |
| **A3 event**      | 3GPP handover rule: a neighbour is stronger than the serving cell by a margin (hysteresis) for some time (time-to-trigger) |
| **Hysteresis**    | Extra margin (dB) a neighbour must exceed, to avoid ping-pong handovers                                                    |
| **TTT**           | Time-to-trigger: how long the A3 condition must hold before the handover                                                   |
| **Backhaul**      | Wired link from a gNB to the core network / edge server                                                                    |
| **5G Core**       | Control functions of the network: AMF, SMF, UPF, PCF, NWDAF                                                                |
| **AMF**           | Access and Mobility Management Function: tracks which gNB a device is on                                                   |
| **SMF**           | Session Management Function: manages data sessions                                                                         |
| **UPF**           | User Plane Function: routes the data traffic to the right place                                                            |
| **PCF**           | Policy Control Function: enforces QoS / priority rules                                                                     |
| **NWDAF**         | Network Data Analytics Function: network analytics and predictions                                                         |
| **Network slice** | A reserved, isolated share of the network (e.g. an emergency lane)                                                         |
| **URLLC**         | Ultra-Reliable Low-Latency Communication: 5G service class for critical traffic                                            |
| **5QI**           | 5G QoS Identifier: a number that defines a traffic class                                                                   |
| **MCC / MNC**     | Mobile Country Code / Mobile Network Code (operator)                                                                       |

### Edge / cloud

| Term                  | Meaning                                                                                               |
| --------------------- | ----------------------------------------------------------------------------------------------------- |
| **Edge server / MEC** | Computer next to the cell tower that runs the AI close to the ambulance (Multi-access Edge Computing) |
| **Container**         | Packaged application with everything it needs (Docker)                                                |
| **Kubernetes**        | System that starts, moves and stops containers across servers                                         |
| **Cold start**        | Time to get a model ready from nothing: copy, load, GPU init, warm-up                                 |
| **Service migration** | Moving the AI service from one edge server to another                                                 |
| **Model variant**     | Different sizes of the same AI model (FULL, QUANTISED, LIGHTWEIGHT, NANO)                             |
| **VRAM**              | GPU memory                                                                                            |

### Decision layer (L4)

| Term                   | Meaning                                                                                                        |
| ---------------------- | -------------------------------------------------------------------------------------------------------------- |
| **HMM**                | Hidden Markov Model: probability model; here, states are gNBs and observations are RSRP readings               |
| **Contextual bandit**  | Online learning method that picks an option (an edge server) based on the situation and learns from the reward |
| **LinUCB**             | A contextual bandit algorithm using a linear model and an upper confidence bound                               |
| **ETA**                | Estimated time of arrival (at the next gNB boundary or the hospital)                                           |
| **Dwell time**         | How long the ambulance stays inside one gNB's coverage                                                         |
| **Safety margin**      | Extra seconds added so preparation finishes before arrival                                                     |
| **Wasted preparation** | Model prepared on an edge server the ambulance never used                                                      |

### Agent layer (L5)

| Term            | Meaning                                                       |
| --------------- | ------------------------------------------------------------- |
| **LLM**         | Large Language Model                                          |
| **Agent**       | An LLM that reasons and calls tools to reach a goal           |
| **LoRA**        | Low-Rank Adaptation: cheap way to fine-tune an LLM            |
| **Fine-tuning** | Further training a model on our own examples                  |
| **ReAct**       | Reason + Act: agent pattern of thinking, acting and observing |

### Tools

| Term                    | Meaning                                                                        |
| ----------------------- | ------------------------------------------------------------------------------ |
| **SUMO**                | Simulation of Urban MObility: road traffic simulator (moves the ambulance)     |
| **OMNeT++**             | Discrete-event network simulation framework                                    |
| **INET**                | OMNeT++ library of internet protocols, required by Simu5G                      |
| **Simu5G**              | 5G network simulator built on OMNeT++ and INET                                 |
| **TraCI**               | Traffic Control Interface: lets other programs control/read SUMO while it runs |
| **OpenStreetMap (OSM)** | Free, editable world map; source of road data                                  |
| **OSMnx**               | Python library to download and analyse OSM road networks                       |
| **OpenCelliD**          | Open database of cell tower positions                                          |
