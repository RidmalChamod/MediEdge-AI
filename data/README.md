# Data

| Folder | In git? | Contents |
|---|---|---|
| `raw/` | **No** (only `.gitkeep`) | Original downloads, exactly as received. Recreate with the scripts in `scripts/data/` |
| `processed/` | Small files only (< ~5 MB) | Cleaned / filtered data used by the simulation |

Files produced by the scripts:

```
raw/osm/<area-name>.osm                  scripts/data/download_osm.py
raw/opencellid/<MCC>.csv.gz              manual download (docs/data/02-opencellid.md)
raw/rsrp/<date>_<route>_<op>.csv         drive test (docs/data/03-rsrp-signal-data.md)
processed/<area-name>.graphml            scripts/data/download_osm.py
processed/opencellid_<area-name>.csv     scripts/data/filter_opencellid.py
```

Every dataset has a guide in [docs/data/](../docs/data/) recording its source, licence, download date and row counts.
