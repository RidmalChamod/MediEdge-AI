# 01 — Road map (OpenStreetMap)

**Used by:** SUMO (ambulance movement) and the OSMnx road graph.

## Source
- OpenStreetMap, downloaded through the Overpass API.
- Licence: **ODbL 1.0**. Credit in thesis/paper: "© OpenStreetMap contributors".

## Study area
To be decided by the team.

| Item | Value |
|---|---|
| Area name | |
| Bounding box (N, S, E, W) | |
| Reason for choosing it | |

## How to reproduce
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

## Download record
| Date | Who | Area / bbox | Nodes | Edges | Total length (km) | Notes |
|---|---|---|---|---|---|---|
| | | | | | | |

## Known issues
_e.g. missing roads, wrong one-ways, disconnected parts. Fill in after checking in sumo-gui._
