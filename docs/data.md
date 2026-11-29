# Data

Every dataset: source, licence, how to reproduce, and a record of each download.
File locations are listed in [data/README.md](../data/README.md).

1. [Road map (OpenStreetMap)](#1-road-map-openstreetmap)
2. [Tower sites (OpenCelliD)](#2-tower-sites-opencellid)
3. [Signal strength (RSRP) data](#3-signal-strength-rsrp-data)
4. [Demand data (WorldPop population)](#4-demand-data-worldpop-population)

---

## 1. Road map (OpenStreetMap)

**Used by:** SUMO (ambulance movement) and the OSMnx road graph.

### Source
- OpenStreetMap, downloaded through the Overpass API.
- Licence: **ODbL 1.0**. Credit in thesis/paper: "© OpenStreetMap contributors".

### Study area
Chosen on 2026-11-28 → [decision 0003](decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo).

| Item | Value |
|---|---|
| Area name | `colombo` (use as `--name` in the scripts) |
| Bounding box (N, S, E, W) | **6.9364, 6.9002, 79.8891, 79.8529** |
| Size | about 4 × 4 km (16 km²) |
| Centre point | National Hospital of Sri Lanka, 6.9183 N, 79.8684 E (OSM); hospital is at 43 % from the west edge |
| Reason for choosing it | Dense, well-connected city roads around the hospital; no sea inside; not too small (enough handovers), not too big (simulation time). See decision 0003 |

[View the box on OpenStreetMap](https://www.openstreetmap.org/?minlon=79.8529&minlat=6.9002&maxlon=79.8891&maxlat=6.9364&box=yes)

### How to reproduce
```bash
python scripts/data/download_osm.py --name <area-name> --bbox NORTH SOUTH EAST WEST
```
The script:
1. Downloads **one raw OSM file** with only drivable roads → `data/raw/osm/<area-name>.osm`.
   The same file feeds both SUMO and OSMnx, so both simulators see the same roads.
2. Builds the OSMnx graph from that file, adds speeds and travel times, projects to metres.
3. Saves `data/processed/<area-name>.graphml` and a preview image `data/processed/<area-name>.png`.
4. Prints node / edge counts and total road length.

Use `--force` to download again.

### Download record
| Date | Who | Area / bbox | Nodes | Edges | Total length (km) | Notes |
|---|---|---|---|---|---|---|
| 2026-11-28 | RidmalChamod | `colombo`: 6.9364, 6.9002, 79.8891, 79.8529 | 3,356 | 7,124 | 514.5 | OSMnx graph. SUMO network (`build_sumo_net.py --lefthand --seed 1`): 4,011 edges, 1,901 junctions, 35 traffic lights, left-hand. Test traffic: 100 cars, 80 arrived, 20 still driving at 900 s, 0 stuck |

Rebuild both in ~2 minutes (generated files are git-ignored):
```bash
python scripts/data/download_osm.py --name colombo --bbox 6.9364 6.9002 79.8891 79.8529
python scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1
```

### Known issues
- Roads that cross the box edge are kept **whole**, so some stick out a little past the box (OSM gives complete roads).
- **2 test trips had no route:** 2 small road pieces are not connected to the main network. `--validate` removes such trips automatically.
- **netconvert warnings** (sharp turns, junction joining, speed reduced at tight turns) are normal for OSM city data; the build ends with "Success".
- **OSM `service` roads are not in the SUMO network** (SUMO's default types allow them only for delivery vehicles; 796 in the box), including the hospital driveways. See [Hospital entrance](#hospital-entrance).

### Hospital entrance
Where every ambulance trip ends. Chosen by RidmalChamod on 2026-11-28 (task B4, issue #15).

| Item | Value |
|---|---|
| Gate | **Gate 1** on E. W. Perera Mawatha (Regent Street), next to the OSM "Accident Ward" |
| Position | 6.918915 N, 79.867364 E |
| SUMO destination | Regent Street at the gate, whichever direction is shorter: edge `390003247#0` at 284 m, or `-390003247#4` at 35 m |
| Reachability | 97 / 100 random start roads (seed 1) reach the gate; routes 0.6–3.1 km, average 1.8 km. The other 3 start on the unconnected road pieces |

How it was found: OSM has no tagged gate. Drivable roads cross the hospital outline (OSM way 355252669) at 6 places;
Gate 1 is the one next to the "Accident Ward" node, confirmed as the emergency entrance by local knowledge.
The 30 m driveway behind the gate is an OSM `service` road, which our SUMO network does not include, so trips end
on Regent Street in front of the gate. This does not change the route or the 5G conditions along it.

**Test ambulance** (`python scripts/sumo/test_ambulance.py`): SUMO vehicle class `emergency`, among the 100 test cars,
from the farthest corner of the box (NW) to the gate: **3.6 km, 9.6 min** (average 22 km/h, top 61 km/h), arrived 14 m from Gate 1.
Output in `results/ambulance_test/` (git-ignored).

![Test ambulance route to Gate 1](img/ambulance-test-route.png)

Not modelled yet (Phase 1): the ambulance still stops at red lights and waits in traffic like a normal car.
Giving way to ambulances needs SUMO's "bluelight" device.

---

## 2. Tower sites (OpenCelliD)

**Used by:** a density check for the tower layout only, not for positions ([decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population)).

### Source
- OpenCelliD (https://opencellid.org), run by Unwired Labs.
- Licence: **CC BY-SA 4.0**. Credit: "OpenCelliD Project, licensed under CC BY-SA 4.0".

### Steps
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

### Columns
`radio, mcc, net, area, cell, unit, lon, lat, range, samples, changeable, created, updated, averageSignal`
- `radio`: GSM / UMTS / LTE / NR (5G).
- `net` (MNC): operator code.
- `lat, lon` are **estimated** from crowd-sourced measurements, not surveyed tower positions.
  Several cells of one tower often share nearly the same point.

For our study area ([decision 0003](decisions.md#0003--study-area-4--4-km-box-around-the-national-hospital-colombo)):
```bash
python scripts/data/filter_opencellid.py data/raw/opencellid/413.csv.gz --name colombo --bbox 6.9364 6.9002 79.8891 79.8529
```
The filtered file `data/processed/opencellid_colombo.csv` (121 rows, 11 KB) **is committed**, so teammates do not need an
account or a download. Credit: "OpenCelliD Project, licensed under CC BY-SA 4.0". The raw `413.csv.gz` is git-ignored.

### Download record
| Date | Who | File | Rows (export) | Rows (study area) | LTE | NR | Notes |
|---|---|---|---|---|---|---|---|
| 2026-11-28 | RidmalChamod | `413.csv.gz` (Sri Lanka, MCC 413) | 2,467 | 121 | 119 | 0 | + 2 GSM. About 82 sites. East half of the box almost empty (see below) |

### What the data shows (study area)
| Operator (MNC) | Cells | Approx. sites* |
|---|---|---|
| 01 – Mobitel | 39 | 30 |
| 02 – Dialog | 53 | 31 |
| 08 – Hutch | 29 | 21 |
| **Total** | **121** | **82** |

\* Cells of the same operator within 50 m merged into one site (one tower usually carries several cells).
Operator names are from public MCC/MNC lists (e.g. [datasoap](https://www.datasoap.co.uk/hlr/asia/sri%20lanka%20(democratic%20socialist%20republic%20of)),
[imei.info](https://www.imei.info/carriers/sri-lanka/dialog/)); one list gives Hutch as MNC 9, so treat the names as indicative.

- **No 5G (NR) cells** in the box; Sri Lanka's commercial 5G started in December 2025 and crowd data is thin.
- **Positions are rough:** all 121 are estimated (`changeable=1`); median 4 samples per cell, 61 cells have fewer than 5.
- **Uneven coverage:** cells per quarter of the box: NW 76, SW 43, NE 2, **SE 0**. The empty east is a gap in the data, not a lack of towers.
- Last updated between 2025-08-11 and 2026-06-03.

→ OpenCelliD alone is not enough for the tower layout: see [decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population).

---

## 3. Signal strength (RSRP) data

**Used by:** calibrating the signal model (how signal strength drops with distance).

### Reality check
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

### Option A — drive-test procedure
1. Android phone, location on, install a logging app that exports CSV with RSRP, cell ID and GPS
   (e.g. *G-NetTrack Lite* or *Network Cell Info Lite*). Turn on logging at 1 s interval.
2. Drive along a route in the study area (route to be decided by the team). Note the date, time and operator SIM.
3. Export the log, save as `data/raw/rsrp/YYYY-MM-DD_<route>_<operator>.csv`.
4. Write one row in the table below.

Privacy: logs contain your GPS track. Keep raw logs out of git (already ignored) and share only processed data.

### Collection record
| Date | Who | Route | Operator | Radio (LTE/NR) | Samples | File |
|---|---|---|---|---|---|---|
| | | | | | | |

---

## 4. Demand data (WorldPop population)

**Used by:** the tower layout: where to add small cells ([decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population)).

### Source
- WorldPop, *Sri Lanka 2020, constrained, UN-adjusted*, 100 m grid of people per cell:
  `https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/LKA/lka_ppp_2020_UNadj_constrained.tif` (2.5 MB).
- Licence: **CC BY 4.0**. Credit: "WorldPop (www.worldpop.org), Sri Lanka 2020 constrained population".
- "Constrained" = people are placed only where satellite imagery shows buildings. Values are modelled from census data, not counted.

### Comparison (2026-11-29, study area, 250 m grid)
| Proxy | Total in box | Dense where | West / east |
|---|---|---|---|
| **WorldPop 2020 population** (chosen) | ~176,000 people; median 7,600/km², max 54,000/km² | north and north-east | 46 % / 54 % |
| OSM buildings | 10,429 | scattered hotspots, mostly east | 38 % / 62 % |
| OSM shops / offices / amenities | 1,178 | west and centre | 72 % / 28 % |

The three correlate weakly (−0.16 to 0.13). WorldPop was chosen because it uses the same method everywhere and does not
depend on how completely volunteers mapped an area. Limitation: it shows where people **live** (2020), not daytime crowds.

![Demand proxies in the study area](img/demand-maps.png)

### Download record
| Date | Who | File | Notes |
|---|---|---|---|
| 2026-11-29 | RidmalChamod | `lka_ppp_2020_UNadj_constrained.tif` | Used for the comparison above; save in `data/raw/worldpop/` when the layout script is written (Phase 1) |
