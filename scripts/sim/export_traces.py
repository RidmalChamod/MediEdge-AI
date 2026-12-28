"""Export the task 4 Simu5G runs as per-second ambulance traces for the decision layer (#43).

One CSV per run (traffic level + seed, 30 ambulances): one row per ambulance per second of its trip.
Sources: SUMO's fcd.xml in the run folder (position, road, speed) and Simu5G's run-0.vec (serving cell, every
cell's beacon SINR from patch 2e, data SINR, packets). The .vec file is read directly, so this runs on Windows
without opp_scavetool. Columns: docs/data.md section 7.

Usage (after the runs from make_trace_runs.py have finished):
  python scripts/sim/export_traces.py                       # all runs found in generated/runs/
  python scripts/sim/export_traces.py --runs offpeak-s1     # one run
  python scripts/sim/export_traces.py --isd 800             # 800 m layout -> data/processed/traces_isd800/
"""
import argparse
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer

from make_trace_runs import DEFAULT_ISD, layout

ROOT = Path(__file__).resolve().parents[2]
SIM_DIR = ROOT / "sim" / "omnetpp" / "colombo"
RESULTS_DIR = SIM_DIR / "results"
NET_FILE = ROOT / "sim" / "sumo" / "colombo" / "colombo.net.xml"
# Network, cell list and folders of a layout: layout() in make_trace_runs.py. The cell list (mac_cell_id -> cell_id,
# site_id) is the one make_simu5g_cells.py writes with the .ned/.ini, not the tower CSV, so cell IDs stay right if
# the generator drops sites (--radius).
OUT_DIR = ROOT / "data" / "processed"

PING_PONG_S = 10.0     # a handover back to the previous cell within this time is a ping-pong (both marked)
ATTACH_FIX_S = 1.0     # Simu5G attaches a new car to cell 1 before any beacon; see clean_initial_attach()
PACKET_PERIOD = 0.02   # s, server stream per ambulance (make_trace_runs.py)
# Stream window (make_trace_runs.py): starts 2 s after the car appears, stops 1 s before the *planned* arrival
# (task 3's SUMO run). In the Veins run some ambulances arrive later, so their last seconds have no stream.
APP_START_AFTER_DEPART = 2.0
APP_STOP_BEFORE_ARRIVAL = 1.0

# vectors we need from each car (module suffix, vector name)
WANTED = {("rrc.nrConnectionControl", "servingCell:vector"): "serving",
          ("rrc.nrConnectionControl", "beaconCell:vector"): "beacon_cell",
          ("rrc.nrConnectionControl", "beaconSinr:vector"): "beacon_sinr",
          ("nrChannelModel[0]", "rcvdSinrDl:vector"): "data_sinr",
          ("app[0]", "cbrFrameDelay:vector"): "delay"}


def read_vec(path: Path) -> dict:
    """Return {car index: {key: (times, values)}} for the WANTED vectors of all cars."""
    ids = {}
    data = defaultdict(lambda: ([], []))
    car_re = re.compile(r"\.car\[(\d+)\]\.(?:cellularNic\.)?(.+)$")
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line[0].isdigit():
                vid, _, t, v = line.split("\t")
                if vid in ids:
                    d = data[ids[vid]]
                    d[0].append(float(t))
                    d[1].append(float(v))
            elif line.startswith("vector "):
                parts = line.split()
                m = car_re.search(parts[2])
                if m and (m.group(2), parts[3]) in WANTED:
                    ids[parts[1]] = (int(m.group(1)), WANTED[(m.group(2), parts[3])])
    out = defaultdict(dict)
    for (car, key), (t, v) in data.items():
        out[car][key] = (np.array(t), np.array(v))
    return out


def read_fcd(path: Path, to_ll: Transformer, off_x: float, off_y: float) -> pd.DataFrame:
    """Ambulance rows of SUMO's fcd.xml, with UTM and lat/lon positions."""
    rows = []
    for ts in ET.parse(path).getroot().iter("timestep"):
        t = float(ts.get("time"))
        for veh in ts.iter("vehicle"):
            rows.append((veh.get("id"), t, float(veh.get("x")), float(veh.get("y")),
                         veh.get("lane"), float(veh.get("speed")), float(veh.get("angle"))))
    df = pd.DataFrame(rows, columns=["amb", "time_s", "x", "y", "lane", "speed_mps", "heading_deg"])
    df["utm_x"] = (df.x - off_x).round(1)
    df["utm_y"] = (df.y - off_y).round(1)
    lon, lat = to_ll.transform(df.utm_x.values, df.utm_y.values)
    df["lat"], df["lon"] = np.round(lat, 6), np.round(lon, 6)
    df["road_id"] = df.lane.str.rsplit("_", n=1).str[0]
    return df.drop(columns=["x", "y", "lane"])


def per_second(t: np.ndarray, v: np.ndarray, seconds: np.ndarray, how: str) -> np.ndarray:
    """Aggregate a vector into the 1 s bins [s, s+1) of `seconds`."""
    out = np.full(len(seconds), np.nan)
    if not len(t):
        return out
    s = pd.Series(v, index=np.floor(t).astype(int))
    g = getattr(s.groupby(level=0), how)()
    return g.reindex(seconds.astype(int)).to_numpy(dtype=float)


def clean_initial_attach(ts: np.ndarray, sv: np.ndarray, first_beacon: float) -> tuple:
    """Drop Simu5G's start-up attach to cell 1, which happens before the car has heard any beacon.

    If the car's first serving record comes before its first beacon and a later record follows within
    ATTACH_FIX_S of that beacon, the first record is not a radio decision and is removed, so the trip starts on
    the cell chosen at the first beacon (no fake handover). If no new choice follows, the car really stayed on
    that cell and the record is kept.
    """
    if len(ts) > 1 and ts[0] < first_beacon and ts[1] <= first_beacon + ATTACH_FIX_S:
        return ts[1:], sv[1:]
    return ts, sv


def export_run(name: str, lay: dict, cells: pd.DataFrame, to_ll, off_x, off_y) -> pd.DataFrame:
    run_dir = lay["runs"] / name
    level, seed = re.match(r"(.+)-s(\d+)$", name).groups()
    if not re.search(rf"\b{lay['network']}\b", (run_dir / "run.ini").read_text(encoding="utf-8")):
        raise SystemExit(f"{name}: run.ini does not use network {lay['network']}; {lay['cells'].name} would not match")
    amb = pd.read_csv(run_dir / "ambulances.csv")
    vec = read_vec(RESULTS_DIR / f"{lay['prefix']}{name}" / "run-0.vec")
    fcd = read_fcd(run_dir / "fcd.xml", to_ll, off_x, off_y)
    cell_id = dict(zip(cells.mac_cell_id, cells.cell_id))
    site_id = dict(zip(cells.cell_id, cells.site_id))
    seen = {int(c) for v in vec.values() for k in ("serving", "beacon_cell") if k in v for c in v[k][1]}
    unknown = seen - set(cell_id)
    if unknown:
        raise SystemExit(f"{name}: cell IDs {sorted(unknown)} are not in {lay['cells'].name}; regenerate the cells")

    trips = []
    for _, a in amb.iterrows():
        tr = fcd[fcd.amb == a.id].sort_values("time_s").reset_index(drop=True)
        sec = tr.time_s.to_numpy()
        v = vec.get(int(a.car), {})
        tr.insert(0, "trip_id", f"{name}-{a.id}")
        tr.insert(1, "traffic", level)
        tr.insert(2, "seed", int(seed))
        tr.insert(5, "t_trip_s", sec - a.depart)

        # serving cell at the end of each second; handover = serving cell changed during that second.
        # Before the first kept record (only after the start-up attach is removed) the trip uses that first cell.
        ts, sv = v.get("serving", (np.array([]), np.array([])))
        tb = v.get("beacon_cell", (np.array([]), np.array([])))[0]
        if len(tb):
            ts, sv = clean_initial_attach(ts, sv, tb[0])
        idx = np.searchsorted(ts, sec + 1, side="left") - 1
        serv = sv[np.clip(idx, 0, None)].astype(int) if len(sv) else np.zeros(len(sec), int)
        tr["serving_cell"] = [cell_id.get(c, "") for c in serv]
        tr["serving_site"] = tr.serving_cell.map(site_id).fillna("")
        tr["handover"] = (tr.serving_cell != tr.serving_cell.shift()).astype(int)
        tr.loc[0, "handover"] = 0
        tr["site_change"] = ((tr.serving_site != tr.serving_site.shift()) & (tr.handover == 1)).astype(int)

        # ping-pong: back to the previous cell within PING_PONG_S; mark both handovers of the pair
        ho = tr.index[tr.handover == 1].tolist()
        pp = np.zeros(len(tr), int)
        for i in range(1, len(ho)):
            prev_cell = tr.serving_cell[ho[i - 1] - 1]
            if tr.serving_cell[ho[i]] == prev_cell and sec[ho[i]] - sec[ho[i - 1]] < PING_PONG_S:
                pp[ho[i - 1]] = pp[ho[i]] = 1
        tr["ping_pong"] = pp

        # every cell's beacon SINR (patch 2e), one column per cell
        tb, bc = v.get("beacon_cell", (np.array([]), np.array([])))
        _, bs = v.get("beacon_sinr", (np.array([]), np.array([])))
        b = pd.DataFrame({"s": np.floor(tb).astype(int), "cell": bc.astype(int), "sinr": bs})
        wide = b.pivot_table(index="s", columns="cell", values="sinr", aggfunc="last")
        beacons = {}
        for k, cid in cell_id.items():
            col = wide[k] if k in wide.columns else pd.Series(dtype=float)
            beacons[f"sinr_{cid}"] = col.reindex(sec.astype(int)).round(2).to_numpy()
        tr = pd.concat([tr, pd.DataFrame(beacons, index=tr.index)], axis=1)   # all at once: 114 cells at 800 m
        tr["serving_sinr_db"] = [tr.at[i, f"sinr_{c}"] if c else np.nan for i, c in enumerate(tr.serving_cell)]

        # data plane: SINR of received data, packets and delay per second.
        # stream_on = 1 when the server stream ran for the whole second; pkts_rx/delay mean nothing outside it.
        tr["stream_on"] = ((sec >= a.depart + APP_START_AFTER_DEPART)
                           & (sec + 1 <= a.arrival - APP_STOP_BEFORE_ARRIVAL)).astype(int)
        tr["data_sinr_db"] = per_second(*v.get("data_sinr", (np.array([]), np.array([]))), sec, "mean").round(2)
        td, dl = v.get("delay", (np.array([]), np.array([])))
        tr["pkts_rx"] = np.nan_to_num(per_second(td, dl, sec, "count")).astype(int)
        tr["delay_ms_mean"] = (per_second(td, dl, sec, "mean") * 1e3).round(2)
        tr["delay_ms_max"] = (per_second(td, dl, sec, "max") * 1e3).round(2)
        trips.append(tr)

    df = pd.concat(trips, ignore_index=True)
    front = ["trip_id", "traffic", "seed", "amb", "time_s", "t_trip_s", "utm_x", "utm_y", "lat", "lon", "road_id",
             "speed_mps", "heading_deg", "serving_cell", "serving_site", "serving_sinr_db", "handover",
             "site_change", "ping_pong", "stream_on", "data_sinr_db", "pkts_rx", "delay_ms_mean", "delay_ms_max"]
    return df[front + [c for c in df.columns if c.startswith("sinr_")]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="*", help="run names, e.g. offpeak-s1 (default: all run folders of the layout)")
    ap.add_argument("--isd", type=int, default=DEFAULT_ISD, help="tower layout: m between sites (1732 or 800)")
    ap.add_argument("--out", type=Path, help="default data/processed/traces (--isd 800: traces_isd800)")
    args = ap.parse_args()
    lay = layout(args.isd)
    out = (args.out or OUT_DIR / lay["traces"]).resolve()

    names = args.runs or sorted(p.name for p in lay["runs"].iterdir() if (p / "run.ini").exists())
    loc = ET.parse(NET_FILE).getroot().find("location")
    off_x, off_y = (float(x) for x in loc.get("netOffset").split(","))
    to_ll = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)
    cells = pd.read_csv(lay["cells"]).sort_values("mac_cell_id")
    out.mkdir(parents=True, exist_ok=True)

    for name in names:
        df = export_run(name, lay, cells, to_ll, off_x, off_y)
        path = out / f"trace_{name}.csv"
        df.to_csv(path, index=False)
        per_trip = df.groupby("trip_id").agg(ho=("handover", "sum"), sc=("site_change", "sum"),
                                             pp=("ping_pong", "sum"))
        on = df[df.stream_on == 1]
        print(f"[ok] {name}: {len(per_trip)} trips, {len(df)} rows | handovers {per_trip.ho.sum()}, "
              f"site changes {per_trip.sc.sum()}, ping-pong handovers {per_trip.pp.sum()} | "
              f"packets received {on.pkts_rx.sum() * PACKET_PERIOD / len(on):.2%} of sent while streaming | "
              f"empty serving cell rows {(df.serving_cell == '').sum()} -> {path}")


if __name__ == "__main__":
    main()
