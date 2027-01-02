# Data

Every dataset: source, licence, how to reproduce, and a record of each download.
File locations are listed in [data/README.md](../data/README.md).

1. [Road map (OpenStreetMap)](#1-road-map-openstreetmap)
2. [Tower sites (OpenCelliD)](#2-tower-sites-opencellid)
3. [Signal strength (RSRP): model-based](#3-signal-strength-rsrp-model-based)
4. [Demand data (WorldPop population)](#4-demand-data-worldpop-population)
5. [Tower layout (synthetic HetNet sites)](#5-tower-layout-synthetic-hetnet-sites)
6. [Ambulance trips (SUMO)](#6-ambulance-trips-sumo)
7. [Ambulance traces (Simu5G)](#7-ambulance-traces-simu5g)
8. [Road graph: speeds and road → cell map](#8-road-graph-speeds-and-road--cell-map)
9. [Site-change labels (ground truth)](#9-site-change-labels-ground-truth)
10. [A3 handovers (replayed on the traces)](#10-a3-handovers-replayed-on-the-traces)
11. [Next-site predictions and scores](#11-next-site-predictions-and-scores)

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
| 2026-12-09 | Dilumi26 | same file (not downloaded again) | — | — | — | SUMO network rebuilt with `fixes.nod.xml` (see Known issues): 3,994 edges, 1,886 junctions, 36 traffic lights |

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
- **Deadlock at De Soysa (Lipton) Circus and Union Place (fixed 2026-12-09, `Dilumi26`, task 3 #42):** OSM maps both,
  ~300 m west of Gate 1, as tiny roundabouts (~30 m across) with traffic lights on their nodes. In SUMO, cars inside
  the ring wait at the lights and block each other: with the ambulance trips, 108 vehicles got stuck and were
  teleported even in light traffic (1 car / 4 s), and one ambulance needed 32 min for 1 km.
  **Fix:** [`sim/sumo/colombo/fixes.nod.xml`](../sim/sumo/colombo/fixes.nod.xml) joins each roundabout and the
  traffic-light node next to it into one junction with one traffic light; `build_sumo_net.py` applies it after the OSM
  import (`netconvert -s <net> -n fixes.nod.xml`). Result: 0 teleports at 1 car / 4 s and 1 car / 2 s (seed 1).
  - Network after the fix: **3,994 edges** (17 short roundabout edges removed, no new ones), **1,886 junctions**,
    **36 traffic lights**, 330.3 km of edges (330.4 before); coordinates (`netOffset`, `convBoundary`) and all other edge IDs,
    including the Gate 1 edges, unchanged. The Phase 0 test ambulance still arrives (NW corner, 3.55 km).
  - The joins must give `x`/`y` (centre of the joined nodes): without them netconvert 1.28 places the joined junction
    at y = -1073741824, which breaks the network boundary (used by Veins).
  - **Rebuild the network once** after pulling this change (command above), also in WSL for Veins/Simu5G.
  - Limitation: the two roundabouts are modelled as signalised junctions (no circulating traffic).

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

This early test run has no right of way: the ambulance stops at red lights and waits in traffic like a normal car.
The ambulance trips ([§6](#6-ambulance-trips-sumo)) use SUMO's "bluelight" device: other cars make way and the
ambulance may cross red lights slowly ([0009](decisions.md#0009--ambulance-trip-values)).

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

## 3. Signal strength (RSRP): model-based

**Model-based: no measured RSRP data.** Signal strength (RSRP), SINR and handovers are **computed by Simu5G**
with the 3GPP TR 38.901 channel model. All parameters and their sources: [decision 0005](decisions.md#0005--radio-model-and-parameters).

Why no measurements: no drive test is planned (chosen 2026-11-28, Phase 0 log); Opensignal publishes maps and reports,
not raw readings; OpenCelliD's `averageSignal` is mostly empty and has no 5G cells in the box ([§2](#2-tower-sites-opencellid)).

In short (details in 0005):
- Dialog 5G band, 3.45 GHz, 20 MHz simulated bandwidth.
- Macro sites: 3GPP UMa (500 m apart, 25 m high, 49 dBm). Small cells: 3GPP UMi (10 m high, 44 dBm).
- 3GPP shadowing, dynamic LOS/NLOS, Jakes fading (moving vehicle), interference from other cells **on**.
- Ambulance UE: 23 dBm, 1.5 m, noise figure 9 dB.

Limitation for the thesis: values are standard 3GPP assumptions, not calibrated with Colombo measurements.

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
| 2026-12-09 | Dilumi26 | `lka_ppp_2020_UNadj_constrained.tif` (2,596,492 bytes) | Saved in `data/raw/worldpop/` (git-ignored) for the tower layout script (Phase 1 task 1, #40) |

---

## 5. Tower layout (synthetic HetNet sites)

**Used by:** the Simu5G Colombo scenario (task 2, #41): one gNB per cell.

### Source
- Generated by `scripts/sim/tower_layout.py` (task 1, #40); no external download.
- Method: [decision 0004](decisions.md#0004--tower-layout-method-hetnet-grid-driven-by-population) (HetNet, demand = WorldPop).
  Values: [0005](decisions.md#0005--radio-model-and-parameters) (UMa / UMi radio) and
  [0008](decisions.md#0008--small-cell-layer-values) (small-cell layer).
- Inputs: the study-area box ([§1](#1-road-map-openstreetmap)) and WorldPop 2020 ([§4](#4-demand-data-worldpop-population)).
  The road graph (`colombo.graphml`) is only used to draw roads on the map.
- Positions are **synthetic**, not real tower sites (OpenCelliD cannot give positions, see 0004).

### Steps
1. Macro layer: hexagonal grid, 500 m apart, centred on the box; only points inside the box are kept.
2. Small cells: WorldPop summed into 250 m cells (UTM 44N); in cells with population density ≥ P90, one UMi site at
   the population-weighted centre, from the most populated cell down, kept only if ≥ 200 m from other small cells and
   ≥ 75 m from every macro site.
3. Every site gets 3 sectors (azimuth 30°, 150°, 270°); each sector is one cell.
4. 4G-only sites: none (`--share-4g 0`); the `tech` column is kept for later 5G-gap experiments.

### How to reproduce
```powershell
pip install -r requirements.txt          # needs rasterio
python scripts/sim/tower_layout.py --bbox 6.9364 6.9002 79.8891 79.8529
```
Takes ~20 s. Options (defaults = decision 0008): `--macro-isd 500`, `--pop-cell 250`, `--pop-percentile 90`,
`--small-min-dist 200`, `--small-macro-dist 75`, `--share-4g 0`, `--seed 1`.

### Output
| File | Contents |
|---|---|
| `data/processed/towers_hetnet.csv` | HetNet: macro + small cells, one row per cell |
| `data/processed/towers_uniform.csv` | Baseline: macro grid only (0004, item 4) |
| `docs/img/tower-layout.png` | Map of both layouts over population and roads |

### Columns
| Column | Meaning |
|---|---|
| `cell_id` | Unique cell ID: `<site_id>-<sector>`, e.g. `M01-1`, `S07-3` |
| `site_id` | `M01`–`M67` macro (numbered from the north-west, row by row), `S01`–`S25` small (most populated first) |
| `sector` | 1–3 |
| `type` / `scenario` | `macro` / `UMa` or `small` / `UMi` (TR 38.901) |
| `tech` | `5G` or `4G` (4G only) |
| `lat`, `lon` | WGS84 degrees |
| `utm_x`, `utm_y` | UTM zone 44N (EPSG:32644), metres |
| `azimuth_deg` | Sector direction, degrees clockwise from north |
| `height_m` | Antenna height: macro 25, small 10 (0005) |
| `tx_power_dbm` | Transmit power: macro 49, small 44 (0005) |

### Result (2026-12-09, defaults)
| Layout | Macro sites | Small sites | Sites | Cells |
|---|---|---|---|---|
| Baseline (uniform) | 67 | 0 | 67 | 201 |
| HetNet | 67 | 25 | 92 | 276 |

- Box in metres: 3,990 × 3,993 m (15.9 km²), 175,821 people.
- Macro density 4.2 sites/km², nearest neighbour 500 m. Sanity check against OpenCelliD (§2): Dialog 3.9 LTE sites/km²
  in the west half, so the grid density is realistic.
- Hotspots: 26 of 256 cells ≥ P90 (26,867 people/km²); 25 got a small cell, 1 was skipped by the spacing rules.
  The cells with a small cell hold 29 % of the people. Small cells are in the dense north and north-east.

![Tower layout: baseline and HetNet](img/tower-layout.png)

### Working layout: 800 m, 11 edge servers (decision 0016)
Macro only, one site exactly at Gate 1 (`--anchor`), sites up to 400 m outside the box kept (`--margin`): 38 sites /
114 cells, 30 m, 43 dBm.
```powershell
python scripts/sim/tower_layout.py --bbox 6.9364 6.9002 79.8891 79.8529 --macro-isd 800 --macro-height 30 --macro-power 43 --tag _isd800 --anchor 6.918915 79.867364 --margin 400 --macro-only
python scripts/sim/make_edge_groups.py --tag _isd800 --edges 11
python scripts/sim/make_simu5g_cells.py --layout uniform --tag _isd800 --macro-isd 800 --radius 10000 --bg-ues 3
```
| File | Contents |
|---|---|
| `data/processed/towers_uniform_isd800.csv` | One row per cell, columns as above; `M19` is the hospital site |
| `data/processed/edge_groups_isd800.csv` | `site_id, edge_id`: `E-H` (hospital alone), `E-01`–`E-10` (3–4 sites each); for `--edge-map` (§9) |
| `docs/img/tower-layout_isd800.png`, `docs/img/edge-groups_isd800.png` | Maps |

`--macro-only` leaves out the small cells and the hetnet file, which this layout does not use.

![Edge groups, 800 m layout](img/edge-groups_isd800.png)

### Known issues
- Synthetic positions: no real tower data; state as a limitation in the thesis.
- Small cells follow night-time (residential) population (WorldPop, 2020), not daytime crowds.
- Sites near the box edge serve only part of their area; the box has no cells outside it (edge effect in Simu5G).

---

## 6. Ambulance trips (SUMO)

**Used by:** trace export (task 4, #43): each trip is driven through Simu5G to get its per-second 5G trace.

### Source
- Generated by `scripts/sumo/make_ambulance_trips.py` (task 3, #42); no external download.
- Values: [decision 0009](decisions.md#0009--ambulance-trip-values).
- Inputs: the Colombo SUMO network ([§1](#1-road-map-openstreetmap), with the Lipton Circus fix), WorldPop 2020
  ([§4](#4-demand-data-worldpop-population)), Gate 1 ([Hospital entrance](#hospital-entrance)).

### Steps (per seed)
1. **Pickups:** 30 points sampled from WorldPop pixels, weighted by population, at a random spot inside the ~100 m pixel;
   snapped to the nearest road (≤ 300 m). Points whose route to the gate is shorter than 500 m are resampled.
2. **Route:** shortest path to Gate 1, both directions of Regent Street (`route_to_gate()` in `test_ambulance.py`).
3. **Ambulances:** vClass `emergency`, red, bluelight device; one departs every 60 s after a 600 s warm-up.
4. **Background traffic:** SUMO `randomTrips.py`, one new car every `--period` s (trips ≥ 300 m), until the last
   ambulance has had 30 min to arrive.
5. **Check (`--run`):** SUMO drives everything; every ambulance must arrive; teleports are counted.

### How to reproduce
```powershell
python scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1    # once, after pulling the network fix
python scripts/sumo/make_ambulance_trips.py --seeds 1 2 3 --period 4 --run   # off-peak
python scripts/sumo/make_ambulance_trips.py --seeds 1 2 3 --period 2 --run   # peak
sumo-gui -c sim/sumo/colombo/trips/seed1/trips.sumocfg                       # watch one seed
```
About 2 min per seed. Each run overwrites `sim/sumo/colombo/trips/`, so run one level at a time.
Options (defaults = decision 0009): `--n-trips 30`, `--seeds 1 2 3`, `--period`, `--warmup 600`, `--spacing 60`,
`--min-route 500`, `--no-bluelight`.

### Output (git-ignored, regenerate any time)
| File | Contents |
|---|---|
| `sim/sumo/colombo/trips/seed<N>/ambulances.rou.xml` | Ambulance type + 30 ambulances with their routes |
| `sim/sumo/colombo/trips/seed<N>/background.rou.xml` | Background traffic |
| `sim/sumo/colombo/trips/seed<N>/trips.sumocfg` | SUMO config (network + both route files, seed, sublane model) |
| `sim/sumo/colombo/trips/seed<N>/pickups.csv` | `id, depart, home_lat, home_lon, snap_m, start_edge, depart_pos, route_m` |
| `sim/sumo/colombo/trips/seed<N>/tripinfo.xml`, `stats.xml` | SUMO results (with `--run`) |
| `sim/sumo/colombo/trips/summary.csv` | One row per ambulance: `seed, id, route_m, arrived, travel_s, avg_kmh, waiting_s, home_lat, home_lon` |
| `docs/img/ambulance-trips.png` | Map of the first seed (this one is in git) |

### Result (2026-12-09, 30 trips × seeds 1–3)
| Level | Ambulances arrived | Route (median, range) | Travel time (median, P90, max) | Ambulance speed (median) | Background cars / avg speed | Teleports |
|---|---|---|---|---|---|---|
| Off-peak (`--period 4`) | **90/90** | 1.9 km (0.6–2.9) | 3.1, 4.8, 6.6 min | 32.5 km/h | ~960 / 35 km/h | 0 ambulance; 1 background |
| Peak (`--period 2`) | **90/90** | 1.9 km (0.6–2.9) | 3.2, 4.7, 6.6 min | 32.3 km/h | ~1,910 / 34.5 km/h | 0 ambulance; 4 background |

- Background teleports: 5 of 6 are sublane junction collisions between two cars (SUMO moves one to the next road),
  1 is a jam after all ambulances had arrived. Below 0.1 % of background cars ("no stuck vehicles", decision 0009).
- Longest ambulance wait at a junction: 42 s.

**Peak seeds 4–6 (2026-12-28, [decision 0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)).**
Seeds 1–3 give the same pickups at both levels, so the 180 trips above have only 90 different pickups. For the 800 m
traces, peak uses its own seeds:
```powershell
python scripts/sumo/make_ambulance_trips.py --seeds 4 5 6 --period 2 --out sim/sumo/colombo/trips/peak --run --map other.png
```
(`--map`: otherwise the map in git is replaced; `summary.csv` holds only the seeds of the last command.) 90/90 arrived;
route median 1.9 km (0.6–3.3); travel time median 3.5, P90 4.9, max 6.7 min; 0 ambulance teleports, 2 background
(junction collisions). With off-peak seeds 1–3: 180 different pickups and 169 different road routes (before: 90 and 87).

![Ambulance trips, seed 1](img/ambulance-trips.png)

### Known issues
- Background traffic is faster than real Colombo peak traffic; heavier levels jam the network instead (decision 0009).
- Peak and off-peak give almost the same ambulance travel times (bluelight: other cars make way).
- Pickups follow night-time (residential) population (WorldPop 2020).
- Trips end on Regent Street at the gate, not inside the hospital (no driveway in SUMO).

---

## 7. Ambulance traces (Simu5G)

**Used by:** the decision layer and the agent layer (Phase 2): they train and are tested on these files, without
running Simu5G. Task 4, #43.

### Source
- The 180 trips of [§6](#6-ambulance-trips-sumo) (2 traffic levels × 3 seeds × 30), driven through the Paper1732
  network ([decision 0013](decisions.md#0013--working-network-macro-only-1732-m-grid-5g-lena-urban-set): 7 sites,
  21 cells, ~50 % background load). Run details and results: [EXP-004](experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network).
- One Simu5G run per level and seed: all 30 ambulances of that seed drive together with the background cars; only
  the ambulances are 5G cars. Each gets a 100 B / 20 ms downlink stream from the server from 2 s after it appears
  until 1 s before its *planned* arrival (task 3's SUMO run; see `stream_on` below).
- Cell names come from `sim/omnetpp/colombo/generated/uniform_isd1732_cells.csv` (written by
  `make_simu5g_cells.py` with the network), so they stay right if the generator drops sites (`--radius`); the
  export stops with an error if a run uses a cell that is not in that list.
- Position, road and speed: SUMO `fcd-output` (1 s). Network values: Simu5G vectors; the beacon SINR of every cell
  needs [patch 2e](setup.md).

### How to reproduce
```powershell
python scripts/sumo/make_ambulance_trips.py --seeds 1 2 3 --period 4 --out sim/sumo/colombo/trips/offpeak --run
python scripts/sumo/make_ambulance_trips.py --seeds 1 2 3 --period 2 --out sim/sumo/colombo/trips/peak --run
python scripts/sim/make_trace_runs.py --levels offpeak peak --seeds 1 2 3   # run folders in generated/runs/
```
Then in WSL, one run per level and seed (each needs its own `veins_launchd` port; ~2 h each with 6 in parallel):
```bash
cd sim/omnetpp/colombo
opp_run -u Cmdenv -f omnetpp.ini -f generated/runs/offpeak-s1/run.ini -c Trace-offpeak-s1 --result-dir=results ...
```
Finally, on Windows (15 s for all six):
```powershell
python scripts/sim/export_traces.py
```

**800 m layout** (decision 0016; needs the cells of [§5](#5-tower-layout-synthetic-hetnet-sites) and the peak seeds of
§6): add `--isd 800`. Run folders, results and traces are separate from the 1732 m ones.
```powershell
python scripts/sim/make_trace_runs.py --isd 800 --levels offpeak --seeds 1 2 3   # generated/runs_isd800/
python scripts/sim/make_trace_runs.py --isd 800 --levels peak --seeds 4 5 6
#   WSL: -f generated/runs_isd800/offpeak-s1/run.ini -c Trace-isd800-offpeak-s1 (run time: EXP-008)
python scripts/sim/export_traces.py --isd 800                                    # data/processed/traces_isd800/
```

### Output (in git)
`data/processed/traces/trace_<level>-s<seed>.csv`: six files, ~1.7 MB each. One row per ambulance per second of its
trip (from the second it appears in SUMO until arrival).

`data/processed/traces_isd800/`: the 800 m layout, off-peak seeds 1–3 and peak seeds 4–6, six files, ~5.5 MB each. Same
columns, with the beacon SINR of all 114 cells (`sinr_M01-1` … `sinr_M38-3`): 180 trips, 37,647 rows. Results:
[EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check). Peak and off-peak trips have different pickups here, but `trip_id`s of the
off-peak trips are the same as at 1732 m: never mix the two folders.

### Columns
| Column | Meaning |
|---|---|
| `trip_id` | `<level>-s<seed>-ambNN`, unique over all 180 trips |
| `traffic`, `seed`, `amb` | `offpeak`/`peak`, 1–3, `amb01`–`amb30` |
| `time_s`, `t_trip_s` | simulation time; seconds since the ambulance departed |
| `utm_x`, `utm_y`, `lat`, `lon` | position (UTM zone 44N, same as the tower files; WGS84) |
| `road_id`, `speed_mps`, `heading_deg` | SUMO edge, speed, heading |
| `serving_cell`, `serving_site` | serving cell (e.g. `M04-3`) and its site (`M04`) at the end of the second; the first seconds use the cell chosen at the first beacon (start-up attach removed, see Known issues) |
| `serving_sinr_db` | beacon SINR of the serving cell |
| `handover` | 1 if the serving cell changed in this second |
| `site_change` | 1 if that handover changed the site (where an edge server would sit) |
| `ping_pong` | 1 on both handovers of a pair that returns to the previous cell within 10 s (the raw simulation is kept; decision layers can ignore or learn from them) |
| `stream_on` | 1 if the data stream ran for the whole second; use `pkts_rx` and delay only where it is 1 |
| `data_sinr_db` | mean SINR of the data received in this second (the real link quality) |
| `pkts_rx`, `delay_ms_mean`, `delay_ms_max` | packets received in this second (50 expected; more after a delayed burst) and their delay |
| `sinr_M01-1` … `sinr_M07-3` | beacon SINR of all 21 cells (once per second; for predicting the next cell) |

### Result (2026-12-20)
| | Off-peak | Peak | Total |
|---|---|---|---|
| Trips / rows | 90 / 18,236 | 90 / 18,490 | **180 / 36,726** |
| Handovers / site changes / ping-pong handovers | 331 / 201 / 169 | 336 / 201 / 172 | **667 / 402 / 341** |
| Packets received while `stream_on` | 99.83–99.86 % | 99.79–99.88 % | **99.84 %** |

- Site changes per trip: 31 trips none, 77 once, 10 twice, 62 three or more times. Ignoring site visits shorter than
  10 s leaves 192 site changes (1.07 per trip); 33 trips stay on one site.
- Serving cell = strongest beacon in 97.3 % of seconds (the rest: just before a handover).
- Every handover second loses some packets (median 48 of 50 arrive; no X2). No second with `stream_on` = 1 is empty.
- Delay: median 5.8 ms, 99 % of per-second maxima under 33 ms. 42 seconds in 31 trips exceed 500 ms (most about
  1.0 s, worst 1.36 s): deep fades without a handover (serving SINR around −6 dB), where packets are held and
  delivered late in a burst, not lost.
- Beacon SINR (median 21 dB) reads higher than data SINR (median 12 dB): use beacons to compare cells, `data_sinr_db`
  for link quality.

### Known issues
- The first second of each trip has no beacon values (first beacon arrives within 1 s).
- Start-up attach: Simu5G attaches every new car to cell 1 (`M01-1`) before it has heard a beacon, then picks the
  real cell at the first beacon. The export drops that pre-beacon record when a new choice follows within 1 s, so
  trips do not start with a fake handover (removed 166 handovers, 130 site changes).
- Sampling: the serving cell is read once per second, at the end of the second, so a switch to another cell and
  back within the same second is not seen.
- Timing: position, road and speed are SUMO's snapshot at second `t`; SINR, packets and delay are aggregated over
  `t` to `t+1`, so the two are half a second apart on average.
- Arrival: in the Veins run, ambulances arrive up to 57 s earlier or later than in task 3's SUMO run. Early ones
  just leave; for the 46 late ones the stream stops before the trip ends (`stream_on` = 0, 612 rows in total).
- No X2 links: packets in flight at a handover are lost.
- Simu5G's handover margin is small (SINR ÷ 10), so ping-pong is frequent (51 % of handovers); marked, not removed.
- One network only (1732 m, macro only). The 500 m validation set planned in 0013 is dropped (0016).

---

## 8. Road graph: speeds and road → cell map

**Used by:** the decision engine (L4, Phase 2): route to Gate 1, ETA, the roads ahead, and which tower comes next.
Task 5, #44, [decision 0014](decisions.md#0014--road-graph-for-the-decision-engine-sumos-network-via-sumolib).

### Source
- Road network: SUMO's `sim/sumo/colombo/colombo.net.xml` ([§1](#1-road-map-openstreetmap)), read with `sumolib`. Same
  road IDs as the simulation and the trace column `road_id`.
- Speeds and towers: the 180 traces of [§7](#7-ambulance-traces-simu5g). Nothing else is needed; no simulation runs.

### How to use
```python
from mediedge.road_graph import RoadGraph      # src/ on the path (scripts add it)
g = RoadGraph()                                 # loads the net (~2 s), road_speeds.csv and road_cells.csv
pos = g.position_from_utm(road_id, utm_x, utm_y)           # a trace row has no SUMO position column
g.route(road_id)                    # (roads to Gate 1, length m): the trip generator's route
g.eta(road_id, pos)                 # seconds to Gate 1
g.ahead(road_id, pos, horizon_s=60) # [(road, seconds until reached), ...]
g.cell_of(road_id)                  # usual cell/site of the road, with its share
g.next_site_change(road_id, pos, current_site)   # (seconds, road, new site) or None within 120 s
```
- Junctions: inside a junction SUMO reports an internal edge (`:` + ID, 16.6 % of trace rows). It is mapped to the
  road the ambulance drives into, at position 0.
- `route_to_gate()`, `GATE` and `GATE_EDGES` live in this module; `scripts/sumo/test_ambulance.py` and
  `make_ambulance_trips.py` import them, so simulated trips and the decision engine use one route function.

### How to reproduce
```powershell
python scripts/sim/make_road_speeds.py   # road_speeds.csv + route and ETA check (16 s)
python scripts/sim/make_road_cells.py    # road_cells.csv + next-site check (19 s)
```
Another layout: `--traces`, `--out` (both) and `--source a3 --a3 --speeds` (cells), see [§12](#12-rebuild-everything-for-another-tower-layout).
For 800 m: **`data/processed/road_speeds_isd800.csv`** (288 roads measured, the rest limit × 0.67) and
**`road_cells_isd800_a3.csv`** (796 roads from traces, serving cell = A3's), same columns as below. Load them with
`RoadGraph(speeds_file=..., cells_file=...)`. Both are learned on all trips: to score a method, learn on the training
seeds only.

### Output (in git)
**`data/processed/road_speeds.csv`**: all 3,994 roads.

| Column | Meaning |
|---|---|
| `road_id`, `length_m`, `limit_mps` | SUMO road, length, speed limit |
| `seconds`, `passes` | trace seconds on the road and number of trips that drove it fully (first/last road of a trip left out) |
| `time_s` | mean seconds per pass (junction seconds count for the road entered; red lights and traffic included) |
| `speed_mps` | `length_m / time_s` if at least 3 passes, else speed limit × 0.68 (median measured/limit ratio) |
| `source` | `trace` or `limit x 0.68` |

**`data/processed/road_cells.csv`**: all 3,994 roads.

| Column | Meaning |
|---|---|
| `road_id` | SUMO road |
| `cell_id`, `cell_share` | cell that served ambulances there most often, and its share of trace seconds |
| `site_id`, `site_share` | the same for the tower site (where an edge server would sit) |
| `seconds`, `trips` | trace seconds and trips on the road |
| `source` | `trace`, or `nearest <road>` for roads no ambulance drove (shares empty) |

### Result (2026-12-20, [EXP-005](experiments.md#exp-005--task-5-road-graph-route-eta-and-next-tower))
- Route: all 180 trips drove exactly the route `route()` gives from their first road, in order.
- ETA (leave one seed out): median error 5.6 s, 90 % within 17 s (speed limits: 28 s and 68 s).
- Next site change within 60 s: seen in 94.3 %, right site 95.9 %, time error median 2.1 s; false alarms 0.3 %.
- Speeds: 256 roads measured (median 7.8 m/s), the rest from the limit. Towers: 536 roads from traces (site share
  median 1.00; 26 roads under 0.8, where two sites compete), 3,458 from the nearest driven road.

### Known issues
- Only roads on the 180 trips have measured values. New pickups may route over roads with fallback speeds and cells
  (nearest driven road), which are less accurate.
- One site per road: a site change in the middle of a long road is timed at the road's start. Splitting roads into
  50 m or 25 m pieces did not improve the timing (EXP-005).
- Speeds and towers come from the Paper1732 network and the ambulances with bluelight (§6, 0013). If either
  changes, rerun task 4 and both scripts.
- In a real deployment, GPS positions need map-matching to SUMO road IDs (future work, 0014).

---

## 9. Site-change labels (ground truth)

**Used by:** the Predict step (Phase 3) and the baselines (Phase 2 task 5) are scored on these files: which tower
site comes next, and when. Phase 2 task 4, #66.

### Source
- The serving site per second in the 180 traces of [§7](#7-ambulance-traces-simu5g) (handover source `simu5g`).
- Edge servers: one per site by default, for any layout. To group sites (decision 0013 open question 2), pass a
  CSV `site_id,edge_id` with `--edge-map`; sites not listed keep their own server.
- Source `a3`: the A3 replay of Phase 2 task 2 ([§10](#10-a3-handovers-replayed-on-the-traces)),
  `data/processed/a3/a3_serving.csv` joined to the traces on `trip_id` + `time_s`. A3 values: `configs/a3.json` (#63).

### Definitions
- **Site change:** the serving site differs from the second before (a handover between two sectors of the same
  site is not one).
- **Ping-pong:** the trace's `ping_pong` flag of that handover (back to the previous cell within 10 s, both marked).
- **Real move:** site visits shorter than 10 trace seconds are ignored (the ambulance only bounced through), except
  the first and last site of the trip. A real move from A to B is marked on the first change into B after the
  ambulance's last long stay at A. Example `offpeak-s1-amb02`: M07 → M04 (55 s), M04 → M07 (56 s), M07 → M04 (57 s)
  is one real move, M07 → M04 at 55 s.
- **Migration:** a real move whose edge server changes (with one server per site: every real move).

### How to reproduce
```powershell
python scripts/sim/make_site_labels.py                # source simu5g, working network (1 s)
python scripts/sim/make_site_labels.py --source a3    # after make_a3_handovers.py: writes *_a3.csv
# another layout (e.g. 600 m), once its traces exist; output site_labels_isd600.csv
python scripts/sim/make_site_labels.py --traces data/processed/traces_isd600 --tag _isd600
```

### Output (in git)
**`data/processed/site_labels.csv`**: one row per site change (402 rows).

| Column | Meaning |
|---|---|
| `trip_id`, `traffic`, `seed`, `amb` | trip, as in the traces |
| `t_trip_s`, `time_s` | second of the trip and simulation time of the first second on the new site |
| `from_site`, `to_site` | site before and after the change |
| `ping_pong` | 1 = ping-pong handover (trace flag) |
| `real` | 1 = this change starts a real move |
| `real_from` | for a real move: the site of the last long stay (empty otherwise) |
| `from_edge`, `to_edge` | edge servers of the two sites (`E-<site>`, or the `--edge-map` group) |
| `migration` | 1 = real move to another edge server: the agent must be ready there |
| `source` | handover source: `simu5g` or `a3` |

**`data/processed/site_labels_a3.csv`**, **`site_labels_trips_a3.csv`**: the same columns with source `a3`, the
**answer key** (decision 0015: A3 3 dB / 0 s, `configs/a3.json`). The `simu5g` files stay for comparison.

**`data/processed/site_labels_trips.csv`**: one row per trip (all 180, also the trips without a change).

| Column | Meaning |
|---|---|
| `trip_id`, `traffic`, `seed`, `amb` | trip |
| `duration_s` | trace seconds of the trip |
| `first_site`, `last_site` | site at the start and at the end |
| `site_changes`, `real_moves`, `migrations` | counts per trip |
| `source` | handover source |

### Result (source `simu5g`, 2026-12-24)
- 402 site changes (263 ping-pong), **192 real moves (1.07 per trip)**, 192 migrations; 33 trips without a real
  move. Off-peak 201 / 95, peak 201 / 97 (site changes / real moves).
- Real moves per trip: 0 in 33 trips, 1 in 115, 2 in 22, 3 in 7, 4 in 3.
- Same totals as [EXP-004](experiments.md#exp-004--task-4-traces-180-ambulance-trips-on-the-paper1732-network)
  (402 site changes; 31 / 77 / 10 / 62 trips with 0 / 1 / 2 / 3+; 192 real, 33 trips on one site).

### Result (source `a3`, the answer key, 2026-12-28)
`python scripts/sim/make_a3_handovers.py` then `python scripts/sim/make_site_labels.py --source a3` (values of
`configs/a3.json`, decision 0015): 178 site changes (0 ping-pong), **178 real moves (0.99 per trip)**, 178 migrations
(one edge server per site); 35 trips without a real move. Off-peak 89 / 89, peak 89 / 89. Real moves per trip:
0 in 35 trips, 1 in 119, 2 in 21, 3 in 3, 4 in 2. Same as the 3 dB / 0 s row of
[EXP-006](experiments.md#exp-006--a3-handovers-vs-simu5gs-for-several-a3-values).

### Result (800 m, source `a3`, the answer key for the working layout, 2026-12-29)
```powershell
python scripts/sim/make_a3_handovers.py --cells data/processed/towers_uniform_isd800.csv --traces data/processed/traces_isd800 --out data/processed/a3_isd800
python scripts/sim/make_site_labels.py --source a3 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
```
`site_labels_isd800_a3.csv` and `site_labels_trips_isd800_a3.csv`: 587 site changes, **563 real moves (3.13 per trip)**,
**441 migrations (2.45 per trip)** between 11 edge servers, 179 of them to `E-H`; 1 trip without a move. Details:
[EXP-010](experiments.md#exp-010--800-m-traces-180-trips-and-the-a3-check).

### Known issues
- The files without `_isd800` are based on the 1732 m network. The working layout is now 800 m
  ([0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)); the script reads the
  sites from the traces. The 800 m labels exist (Result below the 1732 m ones).
- The truth is A3 (decision 0015); the A3 values are confirmed on the 800 m trips (EXP-010). Simu5G's labels stay for
  comparison.
- The 10 s limit for a real move is the trace's ping-pong window (`MIN_VISIT_S`, kept in 0015).
- 1 s traces: a change is timed to the second.

---

## 10. A3 handovers (replayed on the traces)

**Used by:** Phase 2 tasks 3–5 (#65 comparison with Simu5G, #66 ground-truth labels, #67 baselines). Task 2, #64.

### Source
- The 180 traces of [§7](#7-ambulance-traces-simu5g): the beacon SINR of every cell (`sinr_<cell>` columns). No
  simulation runs. Cells and sites from a cell file with `cell_id` and `site_id` (default
  `data/processed/towers_uniform_isd1732.csv`, in git, same IDs as §7), so a new layout needs no code change (#68).
- Rule: 3GPP A3 event (TS 38.331 §5.5.4.4), in `src/mediedge/a3.py`. A neighbour is in the A3 condition when its
  SINR is above the serving cell's by more than `hysteresis_db + offset_db`; the handover happens after `ttt_s`
  seconds in the condition (each neighbour its own counter; if several trigger together, the strongest). Each trip
  starts on Simu5G's serving cell in its first row (`serving_cell`, §7), so both rules start on the same cell; A3
  leaves it only through the rule above, and the start is not counted as a handover.
- Values: `configs/a3.json` (3 dB / 0 s, decision 0015); the script stops while a value is empty.

### How to reproduce
```powershell
python scripts/sim/make_a3_handovers.py   # configs/a3.json -> data/processed/a3/ (~4 s), prints A3 vs Simu5G
python -m unittest discover tests          # unit tests on small made-up traces

# another gNB layout (#68): its cell file, its traces, its own output folder, e.g. a 600 m layout
python scripts/sim/make_a3_handovers.py --cells data/processed/towers_<tag>.csv `
    --traces <folder with that layout's trace_*.csv> --out data/processed/a3_<tag>
```
`--cells` takes a tower file (`data/processed/towers_*.csv`) or the Simu5G cell file
(`sim/omnetpp/colombo/generated/*_cells.csv`, git-ignored, only after building that network); both have
`cell_id` and `site_id`. `--config` takes another A3 values file. The traces and the cell file must come from the same
layout: the script stops if a trace has a cell that is not in the cell file.

### Output (in git)
Made 2026-12-28 with the values of decision 0015 (3 dB / 0 s): 372 handovers, 178 site changes, 0 ping-pong; A3's
serving cell = Simu5G's in 95.7 % of rows. **`data/processed/a3/a3_serving.csv`** (1.4 MB): one row per trace row;
join to the traces on `trip_id` + `time_s`.

| Column | Meaning |
|---|---|
| `a3_serving_cell`, `a3_serving_site` | serving cell and site under A3 (never empty: the first row is Simu5G's start cell) |
| `a3_handover`, `a3_site_change`, `a3_ping_pong` | same meaning as `handover`, `site_change`, `ping_pong` in §7, ping-pong window `ping_pong_s` |

**`data/processed/a3/a3_events.csv`**: one row per A3 handover: `trip_id`, `time_s`, `from_cell`, `to_cell`,
`site_change`, `ping_pong`.

**`data/processed/a3_isd800/`**: the same two files for the 800 m traces (command in §9): 839 handovers, 587 site changes,
30 ping-pong (3.6 %); same cell as Simu5G in 93.8 % of rows.

### Known issues
- Time-to-trigger in whole seconds only (traces are 1 s; 3GPP uses 40–480 ms). `ttt_s` = N means the condition
  holds in N + 1 rows in a row; 0 = hand over at once.
- One value per cell per second, no L3 filter (smoothing) before A3. Simu5G decides on every beacon inside the
  second, so even A3 with 0 dB and no time-to-trigger is not the same as Simu5G's rule.
- Beacon SINR, not RSRP (RSRP is not in the traces). A missing beacon keeps the cell's last value (only the first
  second of each trip is missing now).
- Start cell: Simu5G's first serving cell is the one it chose at its first beacon inside the first second (§7,
  start-up attach). In 2 of 180 trips that is not the strongest cell in the first row with beacon values; A3 then
  stays on it until a neighbour meets the A3 condition. A trace without `serving_cell` falls back to the strongest
  cell at the first beacon.
- The first labels come from the 1732 m network (0013); the main ones are those of the 800 m layout (0016).

---

## 11. Next-site predictions and scores

**Used by:** every next-site predictor of Phase 3 (HMM #76, baselines #78) and the validation EXP-007 (#79). Task 2,
#75. Code: `src/mediedge/scoring.py`, `scripts/sim/score_predictions.py`. The HMM: [below](#hmm-next-site-predictor).

### Predictions format
One CSV row per trip second (files under `results/predictions/`, not in git):

| Column | Meaning |
|---|---|
| `trip_id`, `t_trip_s` | the trip and the second since its start (as in §7 and §9) |
| `pred_site` | the site the predictor expects next; empty = no change expected |
| `pred_in_s` | in how many seconds |
| `prob` | optional: the predictor's probability; `--min-prob` ignores rows below a threshold |
| `pred_edge`, `pred_edge_in_s` | optional: the next edge server and when. Without them, the edge of `pred_site`, only when it differs from the current edge |

Seconds of a predicted trip without a row count as "no change expected". Only trips in the file are scored.

**Rule for every predictor (#76, #78): use the same handover source as the labels.** A predictor's current site,
and anything it learns from the traces (e.g. the road → site map), must come from the same source as the labels it
is scored on: Simu5G's `serving_site` for `site_labels.csv`, A3's `a3_serving_site` (`a3_serving.csv`, §10, joined
on `trip_id` + `time_s`) for `site_labels_a3.csv`. Mixing them breaks the scores: Simu5G switches about 5 s before
A3, so a Simu5G-based prediction disappears just before the A3 change (road graph on the A3 labels, 3 dB / 0 s:
97.8 % of moves missed, lead 0; with A3's site: 0 % missed).

### Truth and definitions
- Truth: the labels of [§9](#9-site-change-labels-ground-truth) (`--labels`, any tag or source). `--moves real`
  (default) scores the real moves, the answer key; `--moves all` scores every site change, as EXP-005 did.
- Two levels: **site** (next tower site) and **edge** (next edge server; a site change inside one edge group is not a
  migration). Edge groups: `--edge-map` CSV `site_id,edge_id`, default one edge server per site.
- For horizon H (`--horizon`, default 60 s): **seen** = share of seconds with a change within H where the predictor
  expects one within H; **right** = of those, the right target; **time error** = |predicted − real seconds|;
  **false alarm** = share of seconds with no change within 2H where the predictor expects one within H; **lead** =
  per change, the seconds of unbroken right warning before it; **missed** = lead 0; `lead_ge_<L>s` = share of
  changes warned at least L seconds ahead (`--lead`, default 15 s until decision 0007 gives the preparation time).
- Train / test: `seed_folds()` holds out whole seeds, every traffic level of a seed together (peak and off-peak share
  seeds and routes now). Any number of seeds and trips.

### How to reproduce
```
python scripts/sim/predict_road_graph.py                                  # road graph, held-out seeds (~10 s)
python scripts/sim/score_predictions.py --pred results/predictions/road_graph.csv --moves all
python scripts/sim/predict_road_graph.py --source a3                      # after make_a3_handovers.py
python scripts/sim/score_predictions.py --pred results/predictions/road_graph_a3.csv --labels data/processed/site_labels_a3.csv
python -m unittest discover tests
```
Output: `results/scores/<predictions name>.csv`, one row per level and group (`--by`, default `traffic`).

### Baselines B0–B4 and the metrics of decision 0017
Tasks #67 and #78. Code: `src/mediedge/baselines.py` (B0–B3), `src/mediedge/preparations.py` (interruption time,
wasted preparations, accuracy, missed, lead). Results: [EXP-009](experiments.md#exp-009--simple-baselines-b0b4-on-the-a3-labels).
```
python scripts/sim/predict_baselines.py                  # B0-B3 on the A3 labels
python scripts/sim/predict_road_graph.py --source a3     # B4
python scripts/sim/score_baselines.py                    # one table -> results/scores/baselines_a3.csv, ..._tool.csv
```
- Another predictor in the same table (e.g. the HMM): `score_baselines.py --pred <file>`; it needs all trips.
- Another layout: `--tag`, `--labels`, `--edge-map` (both scripts), and `--traces`, `--a3`, `--towers` for the predictions;
  B4 must be written to `results/predictions/road_graph<tag>_a3.csv` (`--out`).
- B1 and B2 give no time: `pred_in_s` = 0, so their time error has no meaning.
- B3 uses the signal **trend** (`configs/baselines.json`). At a single second, the tower closest to the A3 margin is always
  the strongest other tower, i.e. B2.
- A preparation ends 60 s after the last second it was predicted; a later prediction of the same edge server is a new one.

### HMM next-site predictor
Task 3, #76. Code: `src/mediedge/hmm.py`, `scripts/sim/predict_hmm.py`; values in `configs/hmm.json`; design choices
in [0018](decisions.md#0018--hmm-design-choices-for-the-next-site-predictor). The HMM predicts the next **site** only; the
scoring looks up its edge server in `--edge-map`, as for the baselines (LinUCB chooses the edge server in Phase 4).
```
python scripts/sim/predict_hmm.py                        # 1732 m, a few minutes
python scripts/sim/predict_hmm.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv --tag _isd800 --holdout-speeds     # 800 m, about 10 min
python scripts/sim/score_baselines.py --tag _isd800 --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv --pred results/predictions/hmm_isd800_a3.csv results/predictions/hmm_no_road_isd800_a3.csv results/predictions/hmm_wrong_road_isd800_a3.csv results/predictions/road_next_isd800_a3.csv results/predictions/road_next_wrong_road_isd800_a3.csv
```
One run writes five prediction files (`results/predictions/<name><tag>_a3.csv`, not in git), all on held-out seeds:

| File | What |
|---|---|
| `hmm` | the HMM; columns as above plus `prob` (of the predicted site), `tier` (PREPARE / STANDBY / monitor), `test_seed`, `beta`, `road_ratio` (picked on the other seeds) |
| `hmm_no_road` | check 1: the HMM without the road graph (beta tuned alone, time from the signal trend) |
| `hmm_wrong_road` | check 2: the road graph given a wrong next site on `wrong_road_share` of the stays in a site; the HMM keeps the values tuned on correct roads |
| `road_next`, `road_next_wrong_road` | the road graph alone from the same route features, correct and made wrong the same way (`road_next` = B4: same scores) |

Check 3, calibration: `results/hmm<tag>_calibration.csv`, per probability bin the share of seconds where the predicted
site is the real next site (also printed).

- Tuning: beta × road_ratio from the config, by the f1 of the 0017 preparations on the training seeds of each fold.
  The best values are printed per held-out seed; a value at the edge of the candidates means the list should grow.
- `--holdout-speeds`: learn the road speeds on the training seeds of each fold too (as `predict_road_graph.py`). Without
  it the HMM reads `data/processed/road_speeds.csv` (1732 m trips). Use it for every layout; EXP-007 found no difference.

### B4b: road graph with "no quick return"
Task 5b, #79; decision [0018](decisions.md#0018--hmm-design-choices-for-the-next-site-predictor). Code:
`src/mediedge/baselines.py` (`last_left`, `no_quick_return`), `scripts/sim/predict_b4b.py`; window candidates in
`configs/baselines.json` (`no_return_windows_s`). B4b drops B4's prediction of the edge server the ambulance left at most
w s ago (from the live A3 serving site, short visits included); w is picked per held-out seed by the f1 of 0017 on the
other seeds. Results: [EXP-007](experiments.md#exp-007--hmm-vs-baselines-b0b4b-held-out-seeds-both-layouts).
```
python scripts/sim/predict_b4b.py                                                      # 1732 m, from road_graph_a3.csv
python scripts/sim/predict_b4b.py --pred results/predictions/road_next_wrong_road_a3.csv --out b4b_wrong_road_a3.csv   # wrong-route check
python scripts/sim/predict_b4b.py --tag _isd800 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv
```
Output: `results/predictions/b4b<tag>_a3.csv` (not in git), the scoring tool's columns plus `test_seed` and
`no_return_s` (the window used). Add it to the table with `score_baselines.py --pred`.
- `wrong_road_share` and `wrong_road_seed` are test values of check 2, not model values.
- `top_sites` (0 = all sites): signals of only the strongest other sites; 5 was tested (0018).

#### Phase 4 columns: next edge server and the stay there (#77, #88)
`hmm` and `road_next` also have, for every second, forecasts made only from what is known at that second (the HMM's
belief and the route ahead), for Phase 4 ([0019](decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4)):

| Column | Meaning |
|---|---|
| `pred_next_edge`, `pred_next_edge_in_s` | the next edge server and when it starts. HMM: the other server with the highest summed site probability; road graph: the next server area on the route. Time from the route, else the signal trend |
| `pred_edge_prob` | HMM only: the site probabilities summed for `pred_next_edge` (agreed in #88; `prob` stays for the site) |
| `pred_same_edge_prob` | HMM only: the share on the current server, i.e. the next site move stays on it |
| `stay_s`, `stay_open` | expected stay on `pred_next_edge`, from the route ahead (`stay_lookahead_s`, 300 s). `stay_open` = the stay goes on past what the route shows (the hospital at the route's end): `stay_s` is then a minimum |
| `after_edge` | the server area after `pred_next_edge` on the route; empty when the route ends there |

- Areas the route passes in under `route_min_stay_s` (10 s) are skipped, as the answer key skips visits under 10 s.
- `pred_edge` / `pred_edge_in_s` are **not** written, so the scoring above still takes the edge of `pred_site`: the
  Phase 3 scores do not change.
- Check against the real stays of [§13](#13-coverage-stays-per-site-and-edge-server):
  `python scripts/sim/check_stay_forecast.py --tag _isd800` (-> `results/scores/stay_forecast<tag>.csv`).

Check (2026-12-29, seconds with a real edge change within 60 s):

| | 800 m HMM | 800 m road graph | 1732 m HMM | 1732 m road graph |
|---|---|---|---|---|
| Next server right | 93.0 % | 96.2 % | 96.5 % | 98.4 % |
| Stay error, median / 90 % | 5.0 / 19.7 s | 5.3 / 19.8 s | 9.0 / 24.4 s | 9.0 / 29.2 s |
| Stay within 10 s | 71 % | 71 % | 59 % | 59 % |
| Stay forecast too long, median | +3.2 s | +3.4 s | +9.0 s | +8.8 s |
| Hospital stays marked open | 100 % | 100 % | 100 % | 100 % |
| `after_edge` right | 96.2 % | 97.9 % | 100 % | 99.6 % |

- **For the next server, the road graph is right more often than the HMM's summed probabilities.** `pred_edge_prob`
  is best used as the confidence; which server to take is Phase 4's choice.
- **Short stays are not forecast:** without the 10 s rule, 83 % of the "under 15 s" forecasts were false (road pieces
  the road → site map gives to a neighbouring area); with it, the route skips those areas, and the few real stays of
  10–15 s (8 edge stays at 800 m, §13) are not seen as short either. Phase 4's "skip short stays" should not rely on
  `stay_s` under 15 s.

### Check: road graph (EXP-005)
Scored with `--moves all` on the Simu5G labels, the road graph gives exactly EXP-005's numbers: 94.3 % seen, 95.9 %
right site, time error median 2.1 s (90 % within 8.9 s), 0.3 % false alarms. On the real moves (default): 97.7 % seen,
98.7 % right, 0 of 192 moves missed, median lead 56 s, 84.4 % warned at least 15 s ahead.

On the A3 labels (the answer key, 3 dB / 0 s, decision 0015) with `--source a3`, B4 of decision 0017: 95.6 % seen, 98.3 % right, time error median 3.2 s, 0 of 178 moves missed, median lead 53 s, 97.2 %
warned at least 15 s ahead, 3.2 % false alarms.

### Known issues
- The road graph predictions use road speeds learned on all trips by default (as in EXP-005); only the road → site map
  is held out. `--holdout-speeds` holds out the speeds too (used at 800 m, EXP-011).
- The edge level without `pred_edge` columns uses the edge of the predicted next *site*: a predictor that expects a
  move inside the current edge group gives no migration warning, even if a migration comes after it.
- `missed` = lead 0, so a right prediction that is silent only in the last second before the change counts as missed.
  Decision 0017 (#81) defines missed as "no preparation made at the new edge" and adds interruption time, wasted
  preparations and accuracy per migration: follow-up PR.
- The scores above are on the 1732 m traces; the working layout (800 m) is in [EXP-011](experiments.md#exp-011--road-map-and-baselines-b0b4-on-the-800-m-traces).

---

## 12. Rebuild everything for another tower layout

**Used by:** anyone who changes the tower layout. One list, in order; shown for 800 m
([0016](decisions.md#0016--working-layout-800-m-grid-11-edge-servers-more-distinct-trips)). For another layout change the
spacing, the tag `_isd800` and the folder names. Task 6, #68 and #80.

```powershell
# 1. Towers, edge servers, Simu5G cells (section 5)
python scripts/sim/tower_layout.py --bbox 6.9364 6.9002 79.8891 79.8529 --macro-isd 800 --macro-height 30 --macro-power 43 --tag _isd800 --anchor 6.918915 79.867364 --margin 400 --macro-only
python scripts/sim/make_edge_groups.py --tag _isd800 --edges 11
python scripts/sim/make_simu5g_cells.py --layout uniform --tag _isd800 --macro-isd 800 --radius 10000 --bg-ues 3

# 2. Run folders (trips: section 6), then the Simu5G runs in WSL (section 7), then the traces
python scripts/sim/make_trace_runs.py --isd 800 --levels offpeak --seeds 1 2 3
python scripts/sim/make_trace_runs.py --isd 800 --levels peak --seeds 4 5 6
python scripts/sim/export_traces.py --isd 800

# 3. A3 handovers and the answer key (sections 9, 10)
python scripts/sim/make_a3_handovers.py --cells data/processed/towers_uniform_isd800.csv --traces data/processed/traces_isd800 --out data/processed/a3_isd800
python scripts/sim/make_site_labels.py --source a3 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --edge-map data/processed/edge_groups_isd800.csv --tag _isd800

# 4. Road speeds and road -> cell map (section 8)
python scripts/sim/make_road_speeds.py --traces data/processed/traces_isd800 --out data/processed/road_speeds_isd800.csv
python scripts/sim/make_road_cells.py --traces data/processed/traces_isd800 --source a3 --a3 data/processed/a3_isd800 --speeds data/processed/road_speeds_isd800.csv --out data/processed/road_cells_isd800_a3.csv

# 5. Coverage (section 13), baselines and scores (section 11)
python scripts/sim/make_coverage.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
python scripts/sim/predict_baselines.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
python scripts/sim/predict_road_graph.py --source a3 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --holdout-speeds --out results/predictions/road_graph_isd800_a3.csv
python scripts/sim/score_baselines.py --tag _isd800 --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv
python scripts/sim/predict_hmm.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv --tag _isd800 --holdout-speeds     # HMM (section 11)
python scripts/sim/predict_b4b.py --tag _isd800 --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --labels data/processed/site_labels_isd800_a3.csv --edge-map data/processed/edge_groups_isd800.csv     # B4b (section 11), then score_baselines.py with --pred
```

- **Before step 2:** a new layout also needs its own config in `sim/omnetpp/colombo/omnetpp.ini` (like `Isd800`), named
  `Isd<spacing>`; `--isd` finds it by that name. Steps 3–5 need no code change.
- **After step 3:** check ping-pong (5 % rule, [0015](decisions.md#0015--a3-handover-values-and-the-handover-truth-for-phase-2)).
- **Run time:** the Simu5G runs of step 2 decide it, 180 trips with six runs in parallel: 6 h 52 min at 800 m (114 cells),
  ~2 h at 1732 m (21 cells). Everything else takes a few minutes in total. More cells take longer.
- **No tower names in the code:** sites, cells and edge servers are read from the files of step 1 (checked 2026-12-29).

---

## 13. Coverage: stays per site and edge server

**Used by:** EXP-007 (#79) and the scoring of Phases 4 and 5 (how long the ambulance really stayed on each edge
server). Phase 3 task 4, #77. Code: `src/mediedge/coverage.py`, `scripts/sim/make_coverage.py`; values in
`configs/coverage.json`.

**These are the real stays, known only after the trip. Use them for checking and scoring, never as an input to the HMM
or LinUCB.** The predicted stay on the next edge server (`stay_s`) and the server after it (`after_edge`), for each
prediction row, come in a second part of #77 (needed by Phase 4, #88).

### Source
- The per-second serving site of the traces (§7), with the same handover source as the labels (A3 by default, §10).
- The stays follow the answer key's rule (§9): site visits under 10 s are bounces and count in the stay before them.
  Edge stays join consecutive site stays on one edge server (`--edge-map`, one server per site if none).
- **Short stay** (v3 rule, [0018](decisions.md#0018--hmm-design-choices-for-the-next-site-predictor) choice 7): dwell under
  max(preparation time + 5 s margin + 5, 15) s. The preparation time is not measured yet (0007), so 15 s for now; the
  test preparation times of 0017 are printed too. Only stays **between two moves** can be short: the first (the
  ambulance starts there) and the last (the hospital: the trip ends at arrival, the ambulance stays on).

### How to reproduce
```
python scripts/sim/make_coverage.py                      # 1732 m, after make_site_labels.py --source a3
python scripts/sim/make_coverage.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
python -m unittest discover tests
```
The script stops if the stays do not match the labels: every move between two site stays must be a real move of the
labels at the same second, every move between two edge stays a migration, and the stays of a trip must add up to its
recorded seconds.

### Output (in git)
`data/processed/coverage<tag>_a3.csv`, one row per stay:

| Column | Meaning |
|---|---|
| `trip_id`, `traffic`, `seed` | the trip |
| `level` | `site` or `edge` |
| `unit` | the site or edge server |
| `order` | 0 = first stay of the trip |
| `entry_s`, `exit_s`, `dwell_s` | first and last second of the stay (seconds since the trip start), and its length |
| `first`, `last` | first or last stay of the trip |
| `short` | dwell under the v3 minimum, only between two moves |

Counts (checked 2026-12-29; "between" = stays between two moves):

| Layout | Level | Stays | Between | Dwell median (between) | Short (< 15 s) | Under 30 s (20 s prep) | Under 40 s (30 s prep) |
|---|---|---|---|---|---|---|---|
| 800 m | site | 743 | 384 | 46 s | 32 (8.3 %) | 83 (21.6 %) | 176 (45.8 %) |
| 800 m | edge | 621 | 262 | 57 s | 8 (3.1 %) | 34 (13.0 %) | 96 (36.6 %) |
| 1732 m | site = edge | 358 | 33 | 75 s | 0 | 11 (33.3 %) | 11 (33.3 %) |

### Known issues
- `peak-s6-amb26` (800 m): the trace starts at second 3, so its first stay starts there; the labels count the trip
  from 0 (the script prints a note).
- With a preparation time of 30 s, more than a third of the edge stays at 800 m are too short to prepare (v3 rule).
  Whether the AI should then stay on the old server is a Phase 4 question (#88).

---

## 14. Runner logs scored with "stay"
Phase 4 task 4, #105; decision [0019](decisions.md#0019--staying-on-the-current-edge-server-scoring-and-test-values-for-phase-4).
Code: `src/mediedge/stay_scoring.py`, `scripts/sim/score_runs.py`; weights in `configs/stay_scoring.json`; AI speeds,
delay per area and the 100 ms limit in `configs/edge_servers.json`.
```
python scripts/sim/run_trips.py --case runs --prep 20 --switch 1 --pred results/predictions/road_graph_isd800_a3.csv
python scripts/sim/score_runs.py results/runs/always_runs_p20_s1.csv     # or results/runs/*.csv
```
Weights of B5 and B6, and the scores of all simple methods ([EXP-012](experiments.md#exp-012--simple-methods-for-choosing-the-server-tuned-and-scored), about 6 minutes):
`python scripts/sim/tune_baselines.py --jobs 6`. It keeps the played candidates in `results/tuning/` and plays them again when
the code, the values or the predictions have changed.
After it, LinUCB ([EXP-013](experiments.md#exp-013--linucb-with-the-road-graphs-predictions-against-the-simple-methods)):
`python scripts/sim/train_linucb.py --jobs 7`. Both also with `--pred hmm` ([EXP-014](experiments.md#exp-014--linucb-and-b6-with-the-hmms-predictions), after `predict_hmm.py`).

Start at once or wait, with server failures ([EXP-015](experiments.md#exp-015--start-a-preparation-at-once-or-wait), Phase 5, about 30 minutes):
`python scripts/sim/compare_timing.py --jobs 3`, output `results/scores/timing*.csv`.

The first two commands give the numbers of the phase-4.md log (#105). Without `--pred`, `run_trips.py` uses `road_next` (the road graph with
the stay in the next area).

Input: the runner's log (`results/runs/<method>_<case>_p<prep>_s<switch>.csv`, not in git), one row per second of every
trip and repeat. The switch time is read from the name (`_s<n>`), or `--switch`.

Output: `results/scores/runs_<log name>.csv` (not in git), one row per group (`all`, `offpeak`, `peak`) × AI speed ×
delay per area. Values are per run (one trip in one repeat):

| Column | Meaning |
|---|---|
| `interruption_s` | 1. seconds the AI is not running |
| `interruption_switch_s`, `_full_s`, `_late_s` | its cause: switch time; the server to move to is full or down (or ready but full); preparation not ready |
| `over_limit_s`, `over_limit_share` | 2. seconds (share of the running time) with an average response time over 100 ms |
| `wasted`, `preparations` | 3. preparations the AI did not move to (cancelled or open at the end), out of all |
| `moves` | 4. changes of the AI's server |
| `mean_ms`, `p95_ms` | average and 95th percentile response time over every answer while the AI runs |
| `cost`, `cost_check` | the four measures weighted as LinUCB's reward (10 / 3 / 1 / 0.5) and the extra check (100 / 10 / 1 / 0.5) |

- Staying is not a missed move: a move is a change of the AI's server. Staying far from the ambulance shows up in
  `over_limit_s` (extra delay = server areas between them × delay per area).
- Response time per second: AI time / (1 − load) + extra delay. The 95th percentile assumes random (exponential) answer
  times, one answer drawn per second; for one second it equals 3.0 × the average before the delay.
- In the case "AI keeps running" the only interruption is the switch time.
- `interruption_late_s` includes the preparation that starts only after a full server gets free. So it is not only the
  prediction's fault: to see the part of the loads, compare with a run in which every server is free.

## 15. Trips that leave the planned route (detours, hospital change)
Phase 4 task 10, [#111](https://github.com/RidmalChamod/MediEdge-AI/issues/111). Counts, method and second hospital agreed by
all three in #111. Both cases of the hospital change are tested: the system is told about the new hospital, and never told. Code: `scripts/sumo/make_detour_trips.py`. Pickups, ambulance type, background traffic and checks are those
of §5 (decision 0009), off-peak traffic (`--period 4`, as seeds 1–3 of 0016). Only the route differs.
```
python scripts/sumo/make_detour_trips.py --kind detour --seeds 7 --n-trips 30 --run
python scripts/sumo/make_detour_trips.py --kind hospital_change --seeds 8 --n-trips 20 --run
```
| Kind | Planned route | Driven route |
|---|---|---|
| `detour` | shortest route to Gate 1 | passes one extra road 300–800 m from the planned route, near the middle of the trip (40–60 % of its length); at least 200 m longer; leaves the planned route after at least 20 % of it |
| `hospital_change` | shortest route to Gate 1 | follows the planned route to 30–70 % of its length, then the shortest route to a second hospital: Lady Ridgeway Hospital for Children, Borella (6.919541, 79.876410, checked on a map; the ambulance arrives on Park Avenue, about 30 m away; `--hospital`) |

Every driven route is a fixed list of roads in `ambulances.rou.xml`, so SUMO and Simu5G play the same trip.

Output (git-ignored): `sim/sumo/colombo/trips/<kind>/seed<N>/` with the usual files, plus `planned_routes.csv` (one row per
ambulance: planned and driven roads, `leave_at` = index of the first road that is not planned, `leave_edge`, `via_edge` or
`change_edge` and `change_share`), `map.png` (planned and driven routes) and, with `--run`, `warnings.log` (SUMO's warnings,
e.g. which vehicle was teleported). The second at which an ambulance leaves the planned route comes from the traces: the first
second on a normal road that is not in `planned_edges`. Junction roads (names starting with `:`) are ignored: they are never
in `planned_edges`, so they would count as leaving at the first junction.

Run in SUMO (2027-01-01; the same numbers in RidmalChamod's own run):

| Kind | Trips | Arrived | Ambulance teleports | Background teleports | Planned route (median) | Driven − planned | Travel time (median) |
|---|---|---|---|---|---|---|---|
| `detour`, seed 7 | 30 | 30 | 0 | 0 of 944 cars | 1.8 km | +728 m (+208 to +1,645) | 4.6 min |
| `hospital_change`, seed 8 | 20 | 20 | 0 | 1 of 795 cars | 2.0 km | +647 m (−164 to +1,032) | 4.3 min |

Check of 0009 (every ambulance arrives, 0 ambulance teleports, background teleports below 0.1 %): passed. Over both seeds, 1 of
1,739 background cars (0.06 %) was teleported: `bg273` in seed 8, after a collision in a junction at 1,353 s; SUMO moves it 3 s
ahead. The script prints this check for each seed.

**Simu5G traces at 800 m** (2027-01-02, both runs at the same time, no errors; detours 3 h 54 min, hospital changes 3 h 1 min):
```
python scripts/sim/make_trace_runs.py --isd 800 --levels detour --seeds 7
python scripts/sim/make_trace_runs.py --isd 800 --levels hospital_change --seeds 8
# run both in WSL as in §7 (configs Trace-isd800-detour-s7 and Trace-isd800-hospital_change-s8), then:
python scripts/sim/export_traces.py --isd 800 --runs detour-s7 hospital_change-s8 --out data/processed/traces_isd800_offroute
python scripts/sim/make_a3_handovers.py --cells data/processed/towers_uniform_isd800.csv --traces data/processed/traces_isd800_offroute --out data/processed/a3_isd800_offroute
python scripts/sim/make_site_labels.py --source a3 --traces data/processed/traces_isd800_offroute --a3 data/processed/a3_isd800_offroute --edge-map data/processed/edge_groups_isd800.csv --tag _isd800_offroute
```
Always give `--runs`: without it the export writes every run it finds into the folder. In git: `traces_isd800_offroute/`,
`a3_isd800_offroute/`, `site_labels_isd800_offroute_a3.csv` and `site_labels_trips_isd800_offroute_a3.csv`, same formats as §7, §9
and §10. They have their own folder so that road speeds and the road → cell map are still learned from the 180 normal trips only.

| | `detour` | `hospital_change` | 180 normal trips (EXP-010) |
|---|---|---|---|
| Trips / seconds | 30 / 8,454 | 20 / 5,269 | 180 / 37,647 |
| Missing seconds | 0 | 0 | 0 |
| Packets received while `stream_on` | 99.81 % | 99.81 % | 99.80–99.83 % |
| Leaves the planned route at (median) | 118.5 s | 123 s | never |
| Changes of edge server (per trip) | 96 (3.2) | 88 (4.4) | 441 (2.45) |
| Last edge server | `E-H`, all 30 | `E-06`, all 20 | |
| Ping-pong handovers, A3 3 dB / 0 s | 18 of 207 (8.7 %) | 7 of 154 (4.5 %) | 30 of 839 (3.6 %) |

- Every ambulance drove the roads of its route file, in the same order.
- **Ping-pong** is 6.9 % over both kinds, more than the 5 % limit of 0015, which was set for the 180 normal trips. All 25 are between
  cells of the same site, in 10 trips, so they change no site and no edge server. The A3 values stay the same as for the normal trips.
- **Going back is more common:** 59 of the 184 changes of edge server (32 %) go back to the server just left, on the normal trips 54 of
  441 (12 %). A rule that ignores the server just left (B4b) should therefore be weaker here.

These trips are reported separately from the 180 normal trips.

## 16. Network Agent: first model test (Phase 6)
Phase 6 task 2 (proposed in [#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126)); message format proposed there,
changed after the review of [#132](https://github.com/RidmalChamod/MediEdge-AI/pull/132).
Code: `src/mediedge/network_agent.py` (messages, instructions for the model, the rules as code, the safety check of an answer),
`scripts/agents/test_ollama.py`. Needs [Ollama](https://ollama.com) running, with a model pulled, e.g. `ollama pull llama3.2:3b`.
```
python scripts/agents/test_ollama.py --dry-run                        # no model: messages and the rules' own answers
python scripts/agents/test_ollama.py --model llama3.2:3b --n 100
```
- Messages: 800 m, the held-out predictions of the road graph (`road_next`) and the HMM (§11), the SINR of the A3 serving cell
  (average of the last 5 s). 100 seconds by default, drawn with a fixed seed, 20 of each kind: tools agree, tools disagree, only
  the HMM, only the road graph, no prediction.
- Flags worked out by code: `tools_agree`, `road_graph_right_last_move`, `seconds_since_last_move` and
  `road_graph_names_server_just_left` (the road graph names the server the ambulance has just left, the waste of EXP-011).
- Rule 2 (tools disagree): follow the HMM if the road graph was wrong on the last move (alert `off_route`) or names the server just
  left (alert `none`); otherwise the road graph. Over the 1,039 seconds where the tools disagree the rules are right in 59 %, 43 %
  without the second part. It was found on all seeds, so it is checked per group: off-peak 451 seconds 54 % → 69 %, peak 588 seconds
  34 % → 52 %. `road_graph_right_last_move` is false in only 6 of these seconds: `off_route` can only be tested with the trips of §15.
- How often the rules are right: 84 % of the 100 drawn seconds (the same number from each kind, so the hard kinds count more), 93.6 %
  of all 37,650 seconds.
- The HMM's next server is shown from a probability of 0.2 (v3 STANDBY), with the tier of that server probability. The `tier`
  column of the HMM file is for the next *site*, which is often in the same edge group, so it is not used.
- When both tools agree but the HMM is under 0.6, the answer's `prob` is under 0.6, so B6 does not prepare, while today it does
  with the road graph alone. This is on purpose: of these 944 seconds, 422 are within 60 s of the predicted move, and there the road
  graph is right in only 46 %.
- The safety check rejects: an answer that is not JSON, a missing field or a wrong type (checked first, so a list or an object
  cannot stop the run), a server no tool named, `source: "both"` when the tools do not agree, a number or `stay_open` not copied
  from the tool in `source` ("both": times and `stay_open` from the road graph, `prob` from the HMM), no server named although a
  tool predicts one (allowed only when a weak HMM under 0.6 is followed and the tools do not agree, with alert `low_confidence`),
  and `off_route` when the tools do not disagree.
- Measured per model: time per answer, answers that timed out, share of answers that pass the safety check, same server and alert
  as the rules, right next server (the one the ambulance enters next; no server is right if none comes within 60 s), and where the
  model names another server than the rules, how often each of them is right.
- `--format schema` (default) holds the answer to the JSON format; `json` asks for any JSON; `none` for free text.
- The default address is `http://127.0.0.1:11434`: on Windows each request to `localhost` waits about 2 s first.

Output (git-ignored): `results/agents/ollama_<model>_<format>.csv` (one row per message, with the answer and the rules'
answer) and `results/agents/ollama_summary.csv` (one row per run).

### Resource Agent: messages
Phase 6 task 3 ([#138](https://github.com/RidmalChamod/MediEdge-AI/issues/138)); format proposed in
[#126](https://github.com/RidmalChamod/MediEdge-AI/issues/126). Code: `src/mediedge/resource_agent.py` (messages, instructions for the model,
the rules as code, the check of an answer).
```
python scripts/agents/make_resource_messages.py --jobs 4      # a message for every decision of the 180 trips, under a minute
python scripts/agents/test_resource_model.py --group new      # the model test, needs Ollama with qwen2.5:3b, about a minute
```
- **Servers:** the three of B6: where the AI runs (`stay`), the area of the decision (`next`) and its free neighbour with the lowest load.
  `stay` and `next` are also shown when they are full or down. B6 leaves out such a server, but the Coordinator should know why it cannot be used.
  A server that is down has no load and no response time (`null`).
- **What the model does:** it gets only the texts of the notices and writes, for each one, the server, what happens, if the server stops
  (`stops`) and the words that say when. Code fills in the servers, the numbers, the status and the alert. This differs from #126,
  where the model copied the whole server list. With no notice the model is not asked.
- **Notices:** the meaning of each text (does the server stop, in how many seconds) is stored next to it in `configs/notices.json` and is
  the right answer of the test. The five `examples` were used to improve the instructions. The ten of the group `new` were written before the
  final instructions. The fixed list is task 6 ([#141](https://github.com/RidmalChamod/MediEdge-AI/issues/141)).
- **Rejected answer:** the rules as code answer instead. They do not read the notices, so the test shows what the agent adds.
- **The check cannot see** that a notice was not understood: `stops: false` for a server that will stop passes, and so does the
  opposite. Both must be counted with `right_answer()`.
- **Model test** (`qwen2.5:3b`, laptop, each text for four servers, temperature 0):

  | Version | Texts | Right answers | Median time |
  |---|---|---|---|
  | First: the model copies the server list | examples and messages without a notice | 14 of 32 | 2.5 s |
  | Final: the model only reads the notices | `examples` | 20 of 20 | 0.7 s |
  | Final | `new` | 36 of 40 (9 of 10 texts) | 0.8 s |

  The four wrong answers are one text: "Attention: E-01 reboots in 75 seconds." The model says that the server does not stop, and the check
  accepts it. The four servers give almost the same question, so count the texts, not the answers: ten texts are few.
  The check was corrected after a run with the new texts: it had rejected "soon" for "shortly" (32 of 40 before). The instructions were not changed.
- **On the 180 trips** (B6 with the response time, main case, 5 load repeats): 3,399 decisions in 900 runs, about 4 per trip. In 39 of them no server is
  `ok`. The numbers of the messages lead to B6's choice in all 3,399. The server of `next` is slow in 43 % and full in 12 % of the
  messages that have one.

Output (git-ignored): `results/agents/resource_messages.jsonl`, one line per decision: `repeat`, `seed`, `b6_choice`, `message`.

### One trip with and without the Resource Agent
Code: `scripts/agents/notice_demo.py`; a first part of task 5 ([#140](https://github.com/RidmalChamod/MediEdge-AI/issues/140)), made for a demonstration.
```
python scripts/agents/notice_demo.py --all-times              # needs Ollama and the files of compare_timing.py, under a minute
```
- **Story:** in trip `peak-s5-amb14` (the one in the web app) the AI runs on E-05. At second 60 comes "E-05 restarts for maintenance in 60 seconds.";
  E-05 stops at second 120 until the end of the trip. Trip, text and second were chosen before the first run.
- **Without the agent** nobody reads the notice; the backup plan of 0020 starts when E-05 is down. **With the agent** the real model reads it
  (`qwen2.5:3b`, 0.7 s, counted as 1 s), and the AI moves to E-H before the stop.
- **Simple rules take the place of the other agents.** New server = the lowest response time in the agent's answer. Otherwise B6 as in the web
  app: preparation 30 s, switch 1 s, case "AI stops". Loads and failure are simulated.

| Seconds without the AI | Without the agent | With the agent |
|---|---|---|
| From the notice to the end of this trip | 31 | 1 |
| The whole trip (22 s are lost before the notice) | 53 | 23 |
| Average of the whole trip, notice at every possible second, 5 load repeats (585 cases) | 30.3 | 11.2 |

- Of the 585 cases, the agent made it better in 459, equal in 93 and **worse in 33** (1 to 35 s more). In those the notice was understood, but the
  simple rule does not look ahead: the AI soon had to move again. This is the work of the Coordinator.
- Seconds over 100 ms: 8.6 with and 7.4 without the agent on average (a little worse); equal (9) in the trip shown.
- **Limits:** one trip, one text, and a text that was used to improve the instructions. It shows how the agent works, not how good it is. A
  simple search for words such as "restart" could also read this text; the comparison with other ways is task 7.

Output (git-ignored): `results/agents/notice_demo.json` (message, real answer, both plays second by second with the fields of the web app's
`replays.json`) and `notice_demo_times.csv`.

## 17. Docker test of the preparation and answer times
Phase 4 task 8 ([#109](https://github.com/RidmalChamod/MediEdge-AI/issues/109)), method of decision
[0007](decisions.md#0007--l2l3-measure-with-real-docker-simulate-for-experiments-validate-on-a-small-kubernetes-testbed). Code: `docker/standin/` (the stand-in for
the third-party medical AI) and `scripts/docker/measure_times.py`. Needs Docker with access to an NVIDIA GPU; the base image is a
3.3 GB download.
```
python scripts/docker/measure_times.py --build --repeats 3      # builds the image first; a short trial
python scripts/docker/measure_times.py --repeats 20             # warm
python scripts/docker/measure_times.py --repeats 20 --cold
```
- **Stand-in:** an untrained ResNet-50 in PyTorch with made-up patient data. Only its times mean something, not its answers.
- **Every repeat** starts a new container, waits until the AI is ready, sends 200 pictures, copies 1, 10 and 100 MB of patient data
  out and back with a checksum, and removes the container.
- **Preparation** = container start + load libraries + load model + GPU start + model to GPU + warm-up (10 answers). The image is
  already on the computer. The script asks the AI every 0.02 s if it is ready.
- **Download:** not measured by the script. By hand, 3 times: remove the stand-in and the base image, then time `docker pull` of the
  base image; a repeat counts only if no layer says "Already exists". Also calculated for other networks:
  `image_mb` × 8 / network speed in Mbit/s = seconds, without the unpacking.
- **Warm or cold:** `--cold` empties the disk cache of Docker's Linux before every start, like a server that has the image but has not
  used it for a while. The disk cache of Windows is not emptied, so a really cold start can take longer.
- **Extra start:** the warm test first does one start that is printed but not counted or saved, because the first start after a build
  or a break is slower (10.8 s against 6.4 s in a trial). The cold test has no extra start.
- The script stops if other containers are running, because they would change the times.

Output (git-ignored): `results/docker/docker_times_<warm|cold>.csv`, one row per repeat, times in ms. It also has
three sizes in MB: `gpu_mb` (GPU memory), `model_mb` (model file, to estimate the load time of a larger AI) and `image_mb` (the image;
this is the download size only with Docker's containerd image store, otherwise the unpacked size). **No results yet:** the 20 repeats
start when the choices in #109 are agreed.
