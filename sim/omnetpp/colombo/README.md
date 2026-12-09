# Colombo scenario (Simu5G + Veins + SUMO)

Task 2 ([#41](https://github.com/RidmalChamod/MediEdge-AI/issues/41)). One ambulance drives from the NW corner of the
study area to Gate 1 on the Colombo SUMO network, connected to 5G in Simu5G. Radio values: [decision 0005](../../../docs/decisions.md#0005--radio-model-and-parameters).

> **TEST gNBs only:** 3 sites placed by hand along the ambulance route, ~1.5 km apart (positions in `Colombo.ned`).
> They are replaced by the tower layout from task 1 ([#40](https://github.com/RidmalChamod/MediEdge-AI/issues/40)).

| File | What |
|---|---|
| `Colombo.ned` | Network: 3 test gNBs, UPF, router, server, X2 links, Veins manager |
| `omnetpp.ini` | Settings (decision 0005 values) and config `Test-CBR-DL`: light downlink stream to the ambulance (100 B / 20 ms) |
| `colombo.launchd.xml` | SUMO files that Veins copies for each run |
| `colombo.sumocfg`, `ambulance.rou.xml` | SUMO: the Colombo map + one ambulance, no other traffic |

## Run (WSL)
Needs the tools in [docs/setup.md](../../../docs/setup.md) §2–3, Veins, and the Simu5G #316 patch.

**Once:** build the Colombo network (on Windows: `python scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1`),
then copy it here, because Veins only sends files from this folder (git-ignored):
```bash
cd /mnt/d/<path-to-repo>/sim/omnetpp/colombo
cp ../../sumo/colombo/colombo.net.xml .
```

**Each run:**
```bash
VEINS=~/simulators/veins-5.4
$VEINS/bin/veins_launchd -c sumo > /tmp/launchd.log 2>&1 &     # starts SUMO when OMNeT++ connects
opp_run -u Cmdenv -c Test-CBR-DL --result-dir=results \
  -l $SIMU5G_ROOT/src/simu5g -l $VEINS/src/veins -l $VEINS/subprojects/veins_inet/src/veins_inet \
  -n .:$SIMU5G_ROOT/simulations:$SIMU5G_ROOT/emulation:$SIMU5G_ROOT/src:$INET_ROOT/src:$VEINS/src/veins:$VEINS/subprojects/veins_inet/src/veins_inet
pkill -f veins_launchd
```
About 35 s on a laptop (545 s simulated). **To watch it:** use `-u Qtenv` and `veins_launchd -c sumo-gui`
(car icons: `export OMNETPP_IMAGE_PATH="$OMNETPP_IMAGE_PATH:$VEINS/images"`).

**Results:** `results/Test-CBR-DL/run-0.{sca,vec}` (git-ignored). Kept: serving cell, DL SINR, packet delay and loss.

## First result (2026-12-09)
Serving cell 1 → 2 → 1 → 2 → 3 (one ping-pong); delay 2.5 ms, 35–39 ms at each handover; loss 0.2 %;
DL SINR median 36.6 dB, max 90 dB. The SINR is too high to trust: only 3 cells and almost no load (see EXP-001).

## Open for EXP-002
Simu5G defaults that decision 0005 does not cover: gNB antenna gain 18 dBi, cable loss 2 dB,
thermal noise −104.5 dBm, gNB noise figure 5 dB, UE height 1.5 m. Check them with the real towers from task 1.
