# 02 — Tower sites (OpenCelliD)

**Used by:** cell tower positions for the simulation. How they are used is to be decided by the team.

## Source
- OpenCelliD (https://opencellid.org), run by Unwired Labs.
- Licence: **CC BY-SA 4.0**. Credit: "OpenCelliD Project, licensed under CC BY-SA 4.0".

## Steps
1. Create a free account at opencellid.org and copy your **API token**.
   Put it in `.env` as `OPENCELLID_TOKEN=...` (never commit it).
2. Go to *Downloads* and download the country file for the study area's **MCC** (mobile country code), `<MCC>.csv.gz`.
   (The `getInArea` API only allows tiny areas, so the country file is the practical way.)
3. Save it in `data/raw/opencellid/`.
4. Filter to the study area:
   ```bash
   python scripts/data/filter_opencellid.py data/raw/opencellid/<MCC>.csv.gz --name <area-name> --bbox NORTH SOUTH EAST WEST
   ```
   Output: `data/processed/opencellid_<area-name>.csv` and a printed summary by radio type and operator.

## Columns
`radio, mcc, net, area, cell, unit, lon, lat, range, samples, changeable, created, updated, averageSignal`
- `radio`: GSM / UMTS / LTE / NR (5G).
- `net` (MNC): operator code.
- `lat, lon` are **estimated** from crowd-sourced measurements, not surveyed tower positions.
  Several cells of one tower often share nearly the same point.

## Download record
| Date | Who | File | Rows (export) | Rows (study area) | LTE | NR | Notes |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
