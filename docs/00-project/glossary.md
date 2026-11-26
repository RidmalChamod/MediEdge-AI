# Glossary

Shared words, so both members (and the thesis) use the same meaning. Add terms as you meet them.

## 5G / network
| Term | Meaning |
|---|---|
| **gNB** | 5G base station (cell tower) |
| **RAN** | Radio Access Network: the radio part of the mobile network (gNBs) |
| **PRB** | Physical Resource Block: the unit of radio capacity a gNB gives to users |
| **RSRP** | Reference Signal Received Power (dBm): how strong a tower's signal is at the phone/modem |
| **Handover** | Switching the connection from one gNB to another |
| **A3 event** | 3GPP handover rule: a neighbour is stronger than the serving cell by a margin (hysteresis) for some time (time-to-trigger) |
| **Hysteresis** | Extra margin (dB) a neighbour must exceed, to avoid ping-pong handovers |
| **TTT** | Time-to-trigger: how long the A3 condition must hold before the handover |
| **Backhaul** | Wired link from a gNB to the core network / edge server |
| **5G Core** | Control functions of the network: AMF, SMF, UPF, PCF, NWDAF |
| **AMF** | Access and Mobility Management Function: tracks which gNB a device is on |
| **SMF** | Session Management Function: manages data sessions |
| **UPF** | User Plane Function: routes the data traffic to the right place |
| **PCF** | Policy Control Function: enforces QoS / priority rules |
| **NWDAF** | Network Data Analytics Function: network analytics and predictions |
| **Network slice** | A reserved, isolated share of the network (e.g. an emergency lane) |
| **URLLC** | Ultra-Reliable Low-Latency Communication: 5G service class for critical traffic |
| **5QI** | 5G QoS Identifier: a number that defines a traffic class |
| **MCC / MNC** | Mobile Country Code / Mobile Network Code (operator) |

## Edge / cloud
| Term | Meaning |
|---|---|
| **Edge server / MEC** | Computer next to the cell tower that runs the AI close to the ambulance (Multi-access Edge Computing) |
| **Container** | Packaged application with everything it needs (Docker) |
| **Kubernetes** | System that starts, moves and stops containers across servers |
| **Cold start** | Time to get a model ready from nothing: copy, load, GPU init, warm-up |
| **Service migration** | Moving the AI service from one edge server to another |
| **Model variant** | Different sizes of the same AI model (FULL, QUANTISED, LIGHTWEIGHT, NANO) |
| **VRAM** | GPU memory |

## Decision layer (L4)
| Term | Meaning |
|---|---|
| **HMM** | Hidden Markov Model: probability model; here, states are gNBs and observations are RSRP readings |
| **Contextual bandit** | Online learning method that picks an option (an edge server) based on the situation and learns from the reward |
| **LinUCB** | A contextual bandit algorithm using a linear model and an upper confidence bound |
| **ETA** | Estimated time of arrival (at the next gNB boundary or the hospital) |
| **Dwell time** | How long the ambulance stays inside one gNB's coverage |
| **Safety margin** | Extra seconds added so preparation finishes before arrival |
| **Wasted preparation** | Model prepared on an edge server the ambulance never used |

## Agent layer (L5)
| Term | Meaning |
|---|---|
| **LLM** | Large Language Model |
| **Agent** | An LLM that reasons and calls tools to reach a goal |
| **LoRA** | Low-Rank Adaptation: cheap way to fine-tune an LLM |
| **Fine-tuning** | Further training a model on our own examples |
| **ReAct** | Reason + Act: agent pattern of thinking, acting and observing |

## Tools
| Term | Meaning |
|---|---|
| **SUMO** | Simulation of Urban MObility: road traffic simulator (moves the ambulance) |
| **OMNeT++** | Discrete-event network simulation framework |
| **INET** | OMNeT++ library of internet protocols, required by Simu5G |
| **Simu5G** | 5G network simulator built on OMNeT++ and INET |
| **TraCI** | Traffic Control Interface: lets other programs control/read SUMO while it runs |
| **OpenStreetMap (OSM)** | Free, editable world map; source of road data |
| **OSMnx** | Python library to download and analyse OSM road networks |
| **OpenCelliD** | Open database of cell tower positions |
