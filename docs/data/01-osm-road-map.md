# 01 — Kandy road map (OpenStreetMap)

**Used by:** SUMO (ambulance movement), OSMnx road graph (HMM route planner, coverage analyser, ETA, K-Means gNB placement).

## Source
- OpenStreetMap, downloaded through the Overpass API.
- Licence: **ODbL 1.0**. Credit in thesis/paper: "© OpenStreetMap contributors".

## Study area
Bounding box from `config/params.yaml` → `study_area.bbox`
(N 7.3200, S 7.2550, E 80.6700, W 80.5900, about 8.8 km × 7.2 km). Covers Kandy city, the lake area,
National Hospital Kandy and Peradeniya. Reason for city area instead of the full district: see
[decision 0001](../decisions/0001-study-area-kandy.md).

## How to reproduce
```bash
python scripts/data/download_osm.py
```
The script:
1. Downloads **one raw OSM file** with only drivable roads → `data/raw/osm/kandy_drive.osm`.
   The same file feeds both SUMO and OSMnx, so both simulators see the same roads.
2. Builds the OSMnx graph from that file, adds speeds and travel times, projects to UTM 44N (metres).
3. Saves `data/processed/kandy_drive.graphml` and a preview image `data/processed/kandy_drive.png`.
4. Prints node / edge counts and total road length.

Use `--force` to download again.

## Download record
| Date | Who | Nodes | Edges | Total length (km) | Notes |
|---|---|---|---|---|---|
| | | | | | |

## Known issues
_e.g. missing roads, wrong one-ways, disconnected parts. Fill in after checking in sumo-gui._
