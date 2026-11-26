# 03 — Signal strength (RSRP) data

**Used by:** calibrating the signal model (how signal strength drops with distance).

## Reality check
The plan says "OpenSignalMap RSRP data". Be aware:
- Opensignal (opensignal.com) publishes coverage **maps and reports**, not downloadable raw RSRP readings.
- 5G (NR) coverage may be limited in the study area, so pure 5G RSRP samples may be scarce.

Possible options:

| Option | What you get | Effort |
|---|---|---|
| A. Own drive test | RSRP + GPS + serving cell ID every second along a real route | One phone, one trip |
| B. OpenCelliD `averageSignal` column | Average signal per cell, often empty or 0 | Already downloaded |
| C. Published measurement papers | A literature value | Reading |

Which option to use: to be decided by the team.

## Option A — drive-test procedure
1. Android phone, location on, install a logging app that exports CSV with RSRP, cell ID and GPS
   (e.g. *G-NetTrack Lite* or *Network Cell Info Lite*). Turn on logging at 1 s interval.
2. Drive along a route in the study area (route to be decided by the team). Note the date, time and operator SIM.
3. Export the log, save as `data/raw/rsrp/YYYY-MM-DD_<route>_<operator>.csv`.
4. Write one row in the table below.

Privacy: logs contain your GPS track. Keep raw logs out of git (already ignored) and share only processed data.

## Collection record
| Date | Who | Route | Operator | Radio (LTE/NR) | Samples | File |
|---|---|---|---|---|---|---|
| | | | | | | |
