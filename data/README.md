# Data

| Folder | In git? | Contents |
|---|---|---|
| `raw/` | **No** (only `.gitkeep`) | Original downloads, exactly as received. Recreate with the scripts in `scripts/data/` |
| `processed/` | Small files only (< ~5 MB) | Cleaned / filtered data used by the simulation |

Expected files after Phase 0:

```
raw/osm/kandy_drive.osm               scripts/data/download_osm.py
raw/opencellid/413.csv.gz             manual download (docs/data/02-opencellid.md)
raw/rsrp/<date>_<route>_<op>.csv      drive test (docs/data/03-rsrp-signal-data.md)
processed/kandy_drive.graphml         scripts/data/download_osm.py
processed/opencellid_kandy.csv        scripts/data/filter_opencellid.py
```

Every dataset has a guide in [docs/data/](../docs/data/) recording its source, licence, download date and row counts.
