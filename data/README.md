# Data

| Folder | In git? | Contents |
|---|---|---|
| `raw/` | **No** (only `.gitkeep`) | Original downloads, exactly as received. Recreate with the scripts in `scripts/data/` |
| `processed/` | Small files only (< ~5 MB) | Cleaned / filtered data used by the simulation |

Files produced by the scripts:

```
raw/osm/<area-name>.osm                  scripts/data/download_osm.py
raw/opencellid/<MCC>.csv.gz              manual download (docs/data.md section 2)
raw/rsrp/<date>_<route>_<op>.csv         drive test (docs/data.md section 3)
processed/<area-name>.graphml            scripts/data/download_osm.py
processed/opencellid_<area-name>.csv     scripts/data/filter_opencellid.py
raw/worldpop/lka_ppp_2020_UNadj_constrained.tif   manual download (docs/data.md section 4)
processed/towers_hetnet.csv              scripts/sim/tower_layout.py
processed/towers_uniform.csv             scripts/sim/tower_layout.py
processed/towers_uniform_isd1732.csv     scripts/sim/tower_layout.py --tag _isd1732
processed/towers_uniform_isd800.csv      scripts/sim/tower_layout.py --tag _isd800 (docs/data.md section 5)
processed/edge_groups_isd800.csv         scripts/sim/make_edge_groups.py (docs/data.md section 5)
processed/traces/trace_<level>-s<seed>.csv   scripts/sim/export_traces.py (docs/data.md section 7)
processed/traces_isd800/, a3_isd800/, site_labels_isd800_a3.csv, site_labels_trips_isd800_a3.csv
                                         the same scripts for the 800 m layout (docs/data.md sections 7, 9, 10)
processed/road_speeds_isd800.csv, road_cells_isd800_a3.csv   the same for the 800 m layout (docs/data.md sections 8, 12)
processed/road_speeds.csv                scripts/sim/make_road_speeds.py (docs/data.md section 8)
processed/road_cells.csv                 scripts/sim/make_road_cells.py (docs/data.md section 8)
processed/site_labels.csv                scripts/sim/make_site_labels.py (docs/data.md section 9)
processed/site_labels_trips.csv          scripts/sim/make_site_labels.py (docs/data.md section 9)
processed/site_labels_a3.csv, site_labels_trips_a3.csv   make_site_labels.py --source a3 (section 9, the answer key)
processed/a3/a3_serving.csv, a3_events.csv   scripts/sim/make_a3_handovers.py (docs/data.md section 10)
processed/coverage_a3.csv, coverage_isd800_a3.csv   scripts/sim/make_coverage.py (docs/data.md section 13)
```

Every dataset has a guide in [docs/data.md](../docs/data.md) recording its source, licence, download date and row counts.
