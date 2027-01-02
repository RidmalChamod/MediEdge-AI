# Phase 6 — LLM agents

> **Draft** by `RidmalChamod` on 2027-01-02, from the discussion in [#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126).
> The 10 questions of #126 are agreed by all three. Everything marked **Proposed** still needs the team. The choices are in
> [0021](../decisions.md#0021--phase-6-how-the-agents-work-and-how-we-test-them).

| | |
|---|---|
| **Planned weeks** | 7–11 in the work plan |
| **Start date** | 2027-01-01 (planning) |
| **Architecture version at start** | v3.2 proposed + decisions 0001, 0003–0020 |

Sections: [Plan](#plan) · [Log](#log) · [Review](#review)

---

## Plan

### Goal
**Four AI agents decide together where the medical AI runs next and when to prepare it**, on every trip, with the methods of
Phases 3–5 as their tools. At the end we know how they compare with the simple methods, on normal trips and in difficult
situations.

### Architecture review
- The agents decide on every trip and use the L4 methods as tools; the L4 plan is the safe fallback
  ([0006](../decisions.md#0006--agents-decide-the-proactive-preparation-on-every-trip), v3.2).
- **Different from v3:** agents are asked at every decision, not only on exceptions; ready-made models first, then LoRA; the time
  limit is set after a measurement (v3: 200 ms per agent, 300 ms for the Coordinator).
- **What we expect:** on normal trips the simple methods are already strong (B6 with the response time: 122.7, LinUCB: 126.6,
  [EXP-013](../experiments.md#exp-013--linucb-with-the-road-graphs-predictions-against-the-simple-methods)), so there is little
  left to win. The agents should help in difficult situations, such as a written maintenance notice. We report both, also if the agents do not win.

### The agents
| Agent | Question it answers | Its tools | Owner |
|---|---|---|---|
| Network | Which server area comes next, when, how sure? | Road graph, HMM | `Dilumi26` |
| Resource | Which servers can take the AI, and how fast? | Server state, response time, notices | `RidmalChamod` |
| Triage | How urgent is the patient? | _Open: format by `samadhiniperera`_ | `samadhiniperera` |
| Coordinator | Where should the AI run, and may the preparation start at once? | The three answers, B6's choice | `RidmalChamod` leads, rules agreed by all |

```mermaid
flowchart LR
    T["L4 tools<br/>road graph, HMM,<br/>server state"] --> N["Network"]
    T --> R["Resource"]
    P["Patient data<br/>(simulated)"] --> G["Triage"]
    N --> K{"Answer<br/>check"}
    R --> K
    G --> K
    K --> C["Coordinator"]
    B["B6's choice"] --> C
    C --> S{"Safety check<br/>of 0020"}
    S -- "passes" --> E["Phase 5 engine"]
    S -- "rejected or too late:<br/>B6's choice" --> E
```

### Tasks
From the list of `Dilumi26` in #126.

| # | Task | Priority | Owner | Done when (verification) | Start | Issue |
|---|---|---|---|---|---|---|
| 1 | **Message formats** of the four agents | P1 | Each their own agent | Formats agreed in #126 and written in 0021 | Now | [#136](https://github.com/RidmalChamod/MediEdge-AI/issues/136) |
| 2 | **First model test:** Llama 3.2 3B and one other small model on real Network Agent messages | P1 | `Dilumi26`, run by `RidmalChamod` (GPU) | Time per answer and share of valid answers measured; where model and rules differ, how often each is right; model and time limit proposed | Now | [#137](https://github.com/RidmalChamod/MediEdge-AI/issues/137) |
| 3 | **Tool wrappers:** code that builds each agent's message from the L4 outputs | P1 | Each their own agent | Unit tests; a message for every decision of the 180 trips | Now | [#138](https://github.com/RidmalChamod/MediEdge-AI/issues/138) |
| 4 | **Urgency levels:** CRITICAL, ELEVATED, STABLE as test values with a fixed seed | P1 | `samadhiniperera` | Unit tests; CRITICAL starts at once for every method, also B6 and LinUCB; B6 without the rule also reported; results per level | Needs 1 | [#139](https://github.com/RidmalChamod/MediEdge-AI/issues/139) |
| 5 | **Agents in the test runner:** the four agents as a method like LinUCB, with the safety check, the B6 backup, saved answers, and the thinking time added to the simulation | P1 | `RidmalChamod` | Same trips and scoring as Phase 4; a second run from the saved answers gives the same result | Needs 2, 3 | [#140](https://github.com/RidmalChamod/MediEdge-AI/issues/140) |
| 6 | **Difficult situations:** a fixed list of events, and a second ambulance for "a CRITICAL patient goes first" | P1 | `samadhiniperera`; detours `Dilumi26` | Every event can be played on chosen trips; the list is fixed before any result | Needs [#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111) | [#141](https://github.com/RidmalChamod/MediEdge-AI/issues/141) |
| 7 | **Test of the ready-made agents** on the 180 trips and the difficult situations | P1 | `RidmalChamod`, checked by all | Experiment entry; normal and difficult trips reported separately | Needs 4, 5, 6 | [#142](https://github.com/RidmalChamod/MediEdge-AI/issues/142) |
| 8 | **Training data:** question and right answer for every decision of the training seeds (v3: 2,500 per agent) | P2 | Each their own agent | Data files; no test seeds used | Needs 3 | [#143](https://github.com/RidmalChamod/MediEdge-AI/issues/143) |
| 9 | **LoRA fine-tuning** of each agent, then task 7 again | P2 | Each their own agent | Fine-tuned against ready-made in the experiment entry | Needs 7, 8 and a GPU | [#144](https://github.com/RidmalChamod/MediEdge-AI/issues/144) |

### Shared data format
- Agent messages: [0021](../decisions.md#0021--phase-6-how-the-agents-work-and-how-we-test-them). One JSON object per answer.
- The agents give a choice as in the Choice table of [phase-4.md](phase-4.md#shared-data-format), so the Phase 5 engine does
  not change, except for "start at once".
- Every answer is saved with its message, model, time and check result: for the decision log and for repeating a run.

### Open values (to decide before the results of task 7)
- Format of the Triage Agent.
- Model and time limit: after task 2.
- The events: which trips, which second, which server, and the texts of the notices.
- The share of CRITICAL, ELEVATED and STABLE patients.
- When a server counts as "nearly full" for the case with two ambulances.

### Depends on
- Phase 4: test runner, scoring, B6 and LinUCB. Phase 5: engine, safety check and backup plan.
- Phase 4 task 10 ([#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111)): trips with detours and hospital changes.
- A GPU: a laptop with 4 GB for the first tests; the department server for task 9 and larger runs (access not confirmed yet).

### Risks
| Risk | What we do if it happens |
|---|---|
| The agents are not better than B6 on normal trips | Expected. Report it, and look at the difficult situations separately |
| The model is too slow | Smaller model or shorter messages; the preparation starts later in the simulation, and B6's plan is used after the time limit |
| The model breaks the format or changes numbers | The check rejects the answer and the answer of the agent's rules is used; rejections are counted |
| Too many model calls: 180 trips × 5 repeats × about 4 decisions × 4 agents ≈ 14,400 | Save the answers; Network and Triage answers do not depend on the server loads, so they are used for all 5 repeats |
| No access to a large GPU | Ready-made models on a laptop; LoRA only for the agent where it can help most |
| The events are chosen so that the agents win | The list is fixed before any result, and every method gets the same information |

---

## Log

Newest first. Short entries: what happened, who, links to the PR/issue.

### 2027-01-02 — One trip with and without the Resource Agent (`RidmalChamod`, part of #140)
- The AI's server stops 60 s after a notice. Seconds without the AI after the notice: 31 without the agent, 1 with it. Simple rules take the place of the other agents.
- Notice at every possible second of the trip: better in 459 of 585 cases, worse in 33, because the simple rule does not look ahead.
- Details and limits: [data.md](../data.md) section 16.

### 2027-01-02 — Task 3: the Resource Agent only reads the notices (`RidmalChamod`, #138)
- First model test (`qwen2.5:3b`): 14 of 32 answers right when the model also copies the server list. Now it only reads the notices, and code does the rest.
- Ten new notices: 9 understood, 0.8 s per answer. Missed: "reboots in 75 seconds"; the safety check cannot see this mistake.
- Details: [data.md](../data.md) section 16. Next: one trip with and without the agent.

### 2027-01-02 — Task 3: the Resource Agent's messages (`RidmalChamod`, #138)
- Messages, instructions, rules as code and answer check ([data.md §16](../data.md#resource-agent-messages)). A message for all 3,399
  decisions of the 180 trips (5 load repeats). No model tested yet.
- Agreed by the owner: full and down servers are shown, the rules as code do not read notices, every test notice is stored with its meaning.
- Still open in #126: the format itself, and the Coordinator's and the Triage Agent's messages.

### 2027-01-02 — Issues created (`Dilumi26`)
- Tasks 1–9 are [#136](https://github.com/RidmalChamod/MediEdge-AI/issues/136) to [#144](https://github.com/RidmalChamod/MediEdge-AI/issues/144), with the owners of the task table.

### 2027-01-02 — Plan drafted, first agent code (`RidmalChamod`, `Dilumi26`)
- All three agreed on the 10 questions of [#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126). Formats proposed for the
  Network, Resource and Coordinator agents.
- Network Agent: messages, rules as code, answer check and the script of the first model test
  ([#132](https://github.com/RidmalChamod/MediEdge-AI/pull/132), [data.md §16](../data.md#16-network-agent-first-model-test-phase-6)).
  The rules are right in 93.6 % of all seconds, and in 59 % where the two tools disagree. No model tested yet.

---

## Review

_Fill in at the end-of-phase meeting._

| | |
|---|---|
| **End date** | |
| **Architecture version at end** | vX.Y |

### Done
| Task | Result / evidence (link) |
|---|---|
| | |

### Not done
| Task | Why | Moved to |
|---|---|---|
| | | |

### What we learned
- 

### Architecture changes from this phase
| Change | Decision record | New version |
|---|---|---|
| None / ... | | |

### Input for the thesis
Results, figures or problems from this phase worth writing about.
