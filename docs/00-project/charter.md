# Project charter

What the project is, why we do it, and how we know we have succeeded.
Source: FYP proposal presentation 2026 (Group 14). Update this page if the supervisor changes the scope.

## Problem
A paramedic is alone with a critical patient (e.g. a heart attack) in a moving ambulance. An AI model reads
the patient's vital signs and guides the paramedic. The AI runs on an **edge server beside each cell tower**,
not inside the ambulance. When the ambulance switches towers, the AI must be copied, loaded and warmed up
on the next edge server, which takes **25–67 seconds**. During that gap the AI is silent.

## Research question
> Can we achieve zero AI downtime in a moving ambulance by using its route to prepare ahead?

## Objectives
1. **Predict the next tower** using the road map.
2. **Pre-load the AI** before the ambulance arrives.
3. **Pick the best edge server** from the available resources.
4. **Leave no AI gap** in 95%+ of trips.

## Research gap (from the literature review)
| Area | What exists | What is missing |
|---|---|---|
| Connected ambulances | 5G works and beats 4G | AI stays fixed; it never follows the ambulance |
| Service migration | Knows when and where to move AI | Assumes a fixed move time; the real gap is 25–67 s |
| Running AI models | Selects the right model and size | Load time always assumed fixed (2 s) |
| Mobility prediction | Predicts the next tower | Only 5 s ahead; one guess only |
| Intelligent learning | Learns the best server over time | Speed only; the patient is never considered |
| AI agents | Agents negotiate the network | Takes 7–40 s; too slow for emergencies |

## Scope
| In scope (our contribution) | Building blocks (set up, not invented) |
|---|---|
| L4 Decision layer, L5 Agent layer | L0 Physical, L1 Network, L2 Virtualisation, L3 Orchestration |

Architecture details: [../01-architecture/current.md](../01-architecture/current.md) (not final).

## Success targets
| Measure | Target |
|---|---|
| AI service downtime during a switch | 0 s |
| AI ready before the ambulance arrives | ≥ 95% of trips |
| Wasted preparations (prepared on a server never used) | Fewer than baselines |
| Model meets the patient's minimum accuracy | Always |

**Hypothesis:** our system achieves zero AI downtime in at least 95% of ambulance trips, while the reactive baseline cannot.
If we miss 95%, the baselines show which part failed.

## Deliverables
1. Route-aware simulator
2. Trained AI models and agents
3. Evaluation results
4. Conference paper
5. Final year thesis

## Backup plans
| Risk | Backup |
|---|---|
| Route prediction not good enough | Use the planned route |
| AI agent too slow | Small AI on the ambulance keeps working |

## Timeline
16 weeks to the end of Semester 8. Phases: [../02-phases/README.md](../02-phases/README.md).
