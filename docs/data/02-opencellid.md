# 02 — Tower sites (OpenCelliD)

**Used by:** gNB placement. The real tower positions in Kandy give a realistic layout to compare with
(or replace) K-Means placement. 25 gNBs are chosen from these sites.

## Source
- OpenCelliD (https://opencellid.org), run by Unwired Labs.
- Licence: **CC BY-SA 4.0**. Credit: "OpenCelliD Project, licensed under CC BY-SA 4.0".

## Steps
1. Create a free account at opencellid.org and copy your **API token**.
   Put it in `.env` as `OPENCELLID_TOKEN=...` (never commit it).
2. Go to *Downloads* and download the file for **MCC 413 (Sri Lanka)**: `413.csv.gz`.
   (The `getInArea` API only allows tiny areas, so the country file is the practical way.)
3. Save it as `data/raw/opencellid/413.csv.gz`.
4. Filter to the Kandy box:
   ```bash
   python scripts/data/filter_opencellid.py data/raw/opencellid/413.csv.gz
   ```
   Output: `data/processed/opencellid_kandy.csv` and a printed summary by radio type and operator.

## Columns
`radio, mcc, net, area, cell, unit, lon, lat, range, samples, changeable, created, updated, averageSignal`
- `radio`: GSM / UMTS / LTE / NR. Expect very few or no **NR (5G)** cells in Kandy.
- `net` (MNC): operator code within Sri Lanka.
- `lat, lon` are **estimated** from crowd-sourced measurements, not surveyed tower positions.
  Many cells of one tower share nearly the same point; group them into sites (Phase 1).

## How we use it (Phase 1)
- Group cells within ~50 m into one **site** → candidate gNB positions.
- Pick 25 sites (e.g. the LTE sites with most samples, spread across the area) as our 5G gNBs.
  This assumes future 5G is co-located on today's LTE sites, which is standard practice. State this in the thesis.
- Compare with K-Means placement (the v3 "random layout" scenario).

## Download record
| Date | Who | File | Rows (Sri Lanka) | Rows (Kandy box) | LTE | NR | Notes |
|---|---|---|---|---|---|---|---|
| | | 413.csv.gz | | | | | |
