# 03 — Signal strength (RSRP) data

**Used by:** calibrating the signal model `RSRP(d) = P_tx − PL(d0) − 10·n·log10(d/d0)`,
mainly the path-loss exponent **n** (currently 3.5 from the literature) for Kandy's hilly urban terrain.

## Reality check
The plan says "OpenSignalMap RSRP data". Be aware:
- Opensignal (opensignal.com) publishes coverage **maps and reports**, not downloadable raw RSRP readings.
- 5G (NR) coverage in Kandy is limited, so pure 5G RSRP samples may be scarce.

So the practical options, best first:

| Option | What you get | Effort |
|---|---|---|
| **A. Own drive test** (recommended) | RSRP + GPS + serving cell ID every second along a real Kandy route | One phone, one trip (~1 h) |
| B. OpenCelliD `averageSignal` column | Average signal per cell, often empty or 0 | Already downloaded |
| C. Published measurement papers for Sri Lanka / similar terrain | A literature value for n | Reading |

LTE RSRP is fine for calibrating **n**: path loss depends mainly on distance and terrain, not on 4G vs 5G.
Mention the frequency difference (and a correction) in the thesis.

## Option A — drive-test procedure
1. Android phone, location on, install a logging app that exports CSV with RSRP, cell ID and GPS
   (e.g. *G-NetTrack Lite* or *Network Cell Info Lite*). Turn on logging at 1 s interval.
2. Drive (or ride a bus) along a realistic ambulance route, e.g. Peradeniya → Kandy city → National Hospital Kandy,
   and a second route through the hill roads. Note the date, time and operator SIM.
3. Export the log, save as `data/raw/rsrp/YYYY-MM-DD_<route>_<operator>.csv`.
4. Write one row in the table below.

Privacy: logs contain your GPS track. Keep raw logs out of git (already ignored) and share only processed data.

## Phase 1: fitting n
Match each RSRP sample to its serving cell's position (OpenCelliD), compute distance d,
then fit RSRP vs log10(d) with linear regression. The slope is −10·n.

## Collection record
| Date | Who | Route | Operator | Radio (LTE/NR) | Samples | File |
|---|---|---|---|---|---|---|
| | | | | | | |
