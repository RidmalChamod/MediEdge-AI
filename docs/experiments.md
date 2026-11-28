# Experiments

Every simulation run whose results we might use (thesis, paper, a decision) gets an entry here.
Starts being used from the phases that produce results.

## Rules
- One section per experiment, `EXP-NNN — Name`, copied from the [template](#template) and added at the bottom.
- Record the **git commit** and **architecture version** used, so the result can be reproduced.
- Raw result files stay out of git; write where they are stored.
- Save figures in `docs/img/`.
- A failed experiment is still recorded: it explains why something changed.

## Index
| ID | Name | Phase | Date | Result in one line |
|---|---|---|---|---|
| [EXP-001](#exp-001--simu5g-nr-multicell-example-handovers-sinr-delay) | Simu5G NR multicell example: handovers, SINR, delay | 0 | 2026-11-29 | Each handover pauses data ~80 ms; SINR depends on load; overload → seconds of delay, 58 % loss |

---

## EXP-001 — Simu5G NR multicell example: handovers, SINR, delay

| | |
|---|---|
| **Date** | 2026-11-29 |
| **Who** | RidmalChamod |
| **Phase** | 0 (task A3, issue #10) |
| **Git commit** | n/a: Simu5G's own example, no repository code |
| **Architecture version** | v3.1 |
| **Tools** | OMNeT++ 6.4.0, INET 4.7.0, Simu5G v1.8.1 ([setup.md §2](setup.md#2-omnet--inet--simu5g)) |

### Question
What does Simu5G output, how do we read it, and what do handovers and traffic load do to SINR, delay and loss?

### Setup
Example `simulations/nr/standalone_multicell`, config `CBR-DL`, run 1:
2 gNBs 500 m apart (46 dBm, 2 GHz, 50 RBs, interference **on** in the example's `omnetpp.ini`),
10 UEs moving in straight lines at 3–14 m/s, server sends a constant downlink stream to each UE, 20 s simulated.

| Run | Traffic per UE | Command (in `~/simulators/simu5g/simulations/nr/standalone_multicell`) |
|---|---|---|
| **light** | 100 B every 20 ms (40 kbit/s) | `./run -u Cmdenv -c CBR-DL -r 1 --result-dir=results/step10-default` |
| **heavy** | 1500 B every 1 ms (12 Mbit/s) | same + `--*.server.app[*].packetSize=1500B --*.server.app[*].samplingTime=0.001s --result-dir=results/step10-heavy` |

Statistics used: `servingCell:vector` (UE `nrConnectionControl`), `rcvdSinrDl:vector` (UE `nrChannelModel`),
`cbrFrameDelay`, `cbrFrameLoss`, `cbrReceivedThroughput`. Exported with
`opp_scavetool export -F CSV-R -f 'name=~servingCell:vector OR ...'` (no quotes around the patterns).
Ping-pong = back to the previous cell within 2 s. Raw results stay in WSL under `results/` (not in git).

### Results
| | Light | Heavy |
|---|---|---|
| Handovers (UEs with ≥ 1) | 4 (3 of 10) | 1 (1 of 10) |
| Ping-pong | 1 (UE6: cell 1 → 2 at 14.05 s, back at 15.05 s) | 0 |
| DL SINR mean / median / worst 5 % | 47.5 / 47.3 / 30.8 dB | 36.3 / 38.9 / **4.9** dB |
| Packet delay | 4.8 ms mean, max 78.7 ms | **~3.8 s** mean, max 14.6 s |
| Packet loss | ~0 % | **58 %** |
| Received throughput per UE | 40 kbit/s (all) | ~5 Mbit/s of 12 offered |

**Handover = short interruption** (light run): ~37 ms after each handover, the packets held during it arrive together.

| UE | Handover at | Delays of the held packets |
|---|---|---|
| UE1 | 4.050 s | 77.5, 57.5, 37.5, 17.5 ms |
| UE6 | 14.050 s | 75.5, 55.5, 35.5 … ms |
| UE9 | 13.050 s | 78.7, 58.7, 38.7, 18.7 ms |

![SINR and delay, light vs heavy traffic](img/exp-001-sinr-delay.png)

### Conclusion
1. **Each handover pauses the data for ~80 ms**, and ping-pong handovers happen. For an ambulance this means short gaps in patient data: fewer or better-timed handovers matter for the decision engine.
2. **Interference depends on load:** Simu5G counts a neighbour's interference only when it transmits on the same RBs at the same time. Under heavy load the worst 5 % of SINR drops from 31 to 5 dB.
3. The median SINR stays high (~39 dB) here because there are only **2 cells**, UEs are close to them, and Simu5G's default antenna gain is 18 dBi. The Colombo layout (~80 sites, [decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population)) will have far more interference: check SINR levels in Phase 1.
4. **Overload** (demand > capacity) turns delay from milliseconds into seconds and loses more than half the packets: ambulance traffic needs priority.
5. The handover count changed between runs (4 → 1) because heavy traffic changes the random event order: **real experiments need several repetitions (seeds) and averages**.

**Lessons for running experiments**
- Every run writes to `results/<config>` and **overwrites** the previous one (the Qtenv run of Step 3 overwrote the Cmdenv results). Always use `--result-dir=results/<experiment-name>`.
- An earlier explanation, "high SINR because interference was off", was wrong: corrected in [decision 0005](decisions.md#0005--radio-model-and-parameters).

---

## Template

```markdown
## EXP-NNN — Name

| | |
|---|---|
| **Date** | |
| **Who** | |
| **Phase** | |
| **Git commit** | |
| **Architecture version** | |

### Question
What are we trying to find out?

### Setup
Scenario, method/baseline, parameters, number of trips, random seed, command used.

### Results
Numbers, tables, figures (save figures in `docs/img/`). Where raw results are stored.

### Conclusion
What it means. What we change because of it (link decision records if any).
```
