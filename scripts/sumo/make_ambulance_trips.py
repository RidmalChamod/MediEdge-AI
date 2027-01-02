"""Generate ambulance trips from patient homes to Gate 1 of the National Hospital, with background traffic.

Values: decision 0009 (trips, seeds, traffic level, right of way). Task 3, issue #42.

Per seed:
  1. Pickups: N points sampled from WorldPop 2020 (more people -> more patients), snapped to the nearest road.
     Points whose route to Gate 1 is shorter than --min-route are resampled.
  2. Route to Gate 1 (shortest path, both directions of Regent Street: route_to_gate() from test_ambulance.py).
  3. Ambulances (vClass emergency, bluelight device unless --no-bluelight) depart one every --spacing s after a
     --warmup, so the background traffic is already flowing.
  4. Background traffic: SUMO randomTrips.py, one new car every --period s, until the last ambulance has arrived.
  5. With --run: SUMO drives everything; checks every ambulance arrives and nothing teleports (stuck vehicles).

Usage
  python scripts/sumo/make_ambulance_trips.py --seeds 1 2 3 --run
  python scripts/sumo/make_ambulance_trips.py --seeds 1 --period 0.5 --run     # try another traffic level
  sumo-gui -c sim/sumo/colombo/trips/seed1/trips.sumocfg                       # watch one seed

Requires: scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1, and the WorldPop file (data.md section 4)

Output (git-ignored, regenerate any time)
  sim/sumo/colombo/trips/seed<N>/ambulances.rou.xml, background.rou.xml, trips.sumocfg, pickups.csv
      (--out sim/sumo/colombo/trips/offpeak: the same below that folder, one folder per traffic level)
  sim/sumo/colombo/trips/seed<N>/tripinfo.xml, stats.xml          (with --run)
  sim/sumo/colombo/trips/summary.csv                               (with --run: one row per ambulance)
  docs/img/ambulance-trips.png                                     (with --run: map of the first seed)
"""
import argparse
import csv
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401  (finds SUMO, sets SUMO_HOME)
from mediedge.config import DATA_RAW, REPO_ROOT, SIM_DIR  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ambulance import AREA, GATE, STUDY_BOX, route_to_gate  # noqa: E402

WORLDPOP = DATA_RAW / "worldpop" / "lka_ppp_2020_UNadj_constrained.tif"
NET_DIR = SIM_DIR / "sumo" / AREA
NET_FILE = NET_DIR / f"{AREA}.net.xml"
TRIPS_DIR = NET_DIR / "trips"
SNAP_RADIUS_M = 300  # max distance from a home to the road it is snapped to


# ---------------------------------------------------------------- pickups
def load_population():
    """WorldPop pixels in the study box: centre lon/lat, people, pixel size in degrees."""
    with rasterio.open(WORLDPOP) as src:
        win = from_bounds(STUDY_BOX["W"], STUDY_BOX["S"], STUDY_BOX["E"], STUDY_BOX["N"], src.transform)
        pop = src.read(1, window=win, boundless=True, fill_value=0).astype(float)
        tr = src.window_transform(win)
    pop[~np.isfinite(pop) | (pop < 0)] = 0.0
    rows, cols = np.nonzero(pop > 0)
    lon, lat = rasterio.transform.xy(tr, rows, cols)
    lon, lat = np.asarray(lon), np.asarray(lat)
    inside = ((lat >= STUDY_BOX["S"]) & (lat <= STUDY_BOX["N"]) &
              (lon >= STUDY_BOX["W"]) & (lon <= STUDY_BOX["E"]))
    return lon[inside], lat[inside], pop[rows, cols][inside], (abs(tr.a), abs(tr.e))


def sample_pickups(net, n, rng, min_route_m):
    """n pickup points weighted by population, each with a route to Gate 1 of at least min_route_m."""
    lon, lat, people, (dlon, dlat) = load_population()
    p = people / people.sum()
    pickups, tries = [], 0
    while len(pickups) < n:
        tries += 1
        if tries > 50 * n:
            sys.exit(f"Only {len(pickups)} of {n} pickups found: check the network and the WorldPop file")
        k = rng.choice(len(p), p=p)
        # a random home inside the ~100 m WorldPop pixel
        hlon = lon[k] + rng.uniform(-dlon / 2, dlon / 2)
        hlat = lat[k] + rng.uniform(-dlat / 2, dlat / 2)
        x, y = net.convertLonLat2XY(hlon, hlat)
        near = [(e, d) for e, d in net.getNeighboringEdges(x, y, SNAP_RADIUS_M) if e.allows("passenger")]
        if not near:
            continue
        edge, dist = min(near, key=lambda t: t[1])
        _, pos, _ = edge.getClosestLanePosDist((x, y))
        pos = float(min(max(pos, 1.0), edge.getLength() - 1.0))
        route = route_to_gate(net, edge)
        if route is None or len(route[1]) < 2:
            continue
        length = route[0] - pos  # the route starts at pos, not at the start of the first edge
        if length < min_route_m:
            continue
        pickups.append({"home_lat": round(hlat, 6), "home_lon": round(hlon, 6), "snap_m": round(dist, 1),
                        "start_edge": edge.getID(), "depart_pos": round(pos, 1),
                        "route_m": round(length, 1), "edges": route[1], "arrival_pos": route[2]})
    return pickups


# ---------------------------------------------------------------- files
def write_ambulances(path, pickups, warmup, spacing, bluelight):
    device = ""
    if bluelight:
        # bluelight device: other cars make way (rescue lane); may cross red lights slowly (SUMO "Emergency vehicles")
        device = ('\n        <param key="has.bluelight.device" value="true"/>')
    jm = ' jmDriveAfterRedTime="300" jmDriveRedSpeed="5.56"' if bluelight else ""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<routes>",
             f'    <vType id="ambulance" vClass="emergency" guiShape="emergency" color="255,0,0" '
             f'length="6.0" maxSpeed="27.78"{jm}>{device}\n    </vType>']
    for i, pk in enumerate(pickups, start=1):
        pk["id"] = f"amb{i:02d}"
        pk["depart"] = warmup + (i - 1) * spacing
        lines.append(f'    <vehicle id="{pk["id"]}" type="ambulance" depart="{pk["depart"]}" '
                     f'departPos="{pk["depart_pos"]}" arrivalPos="{pk["arrival_pos"]}">\n'
                     f'        <route edges="{" ".join(pk["edges"])}"/>\n    </vehicle>')
    lines.append("</routes>\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_background(path, seed, period, end):
    random_trips = Path(os.environ["SUMO_HOME"]) / "tools" / "randomTrips.py"
    trips = path.with_suffix("").with_suffix(".trips.xml")
    cmd = [sys.executable, str(random_trips), "-n", str(NET_FILE), "-o", str(trips), "-r", str(path),
           "-b", "0", "-e", str(end), "-p", str(period), "--seed", str(seed), "--validate",
           "--prefix", "bg", "--min-distance", "300"]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    trips.unlink(missing_ok=True)


def write_config(path, seed, end, bluelight):
    sublane = '\n    <processing><lateral-resolution value="0.8"/></processing>' if bluelight else ""
    path.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <input>
        <net-file value="{Path(os.path.relpath(NET_FILE, path.parent)).as_posix()}"/>
        <route-files value="ambulances.rou.xml,background.rou.xml"/>
    </input>
    <time><begin value="0"/><end value="{end}"/><step-length value="1"/></time>
    <random_number><seed value="{seed}"/></random_number>{sublane}
    <report><no-step-log value="true"/></report>
</configuration>
""", encoding="utf-8")


# ---------------------------------------------------------------- run + check
def run_seed(seed_dir, warnings_log=None):
    """warnings_log: write SUMO's warnings there (e.g. which vehicles were teleported) instead of hiding them."""
    cfg = seed_dir / "trips.sumocfg"
    tripinfo, stats = seed_dir / "tripinfo.xml", seed_dir / "stats.xml"
    warn = ["--error-log", str(warnings_log)] if warnings_log else ["--no-warnings"]
    subprocess.run(["sumo", "-c", str(cfg), "--tripinfo-output", str(tripinfo),
                    "--tripinfo-output.write-unfinished", "--statistic-output", str(stats),
                    *warn, "--duration-log.disable"], check=True,
                   stderr=subprocess.DEVNULL if warnings_log else None)
    trips = {t.get("id"): t for t in ET.parse(tripinfo).getroot().iter("tripinfo")}
    st = ET.parse(stats).getroot()
    tele = st.find("teleports")
    vts = st.find("vehicleTripStatistics")
    bg = [t for i, t in trips.items() if not i.startswith("amb") and float(t.get("arrival", -1)) > 0]
    bg_speed = (sum(float(t.get("routeLength")) for t in bg) / sum(float(t.get("duration")) for t in bg) * 3.6
                if bg else float("nan"))
    return trips, {"teleports": int(tele.get("total")) if tele is not None else 0,
                   "bg_cars": len(bg), "bg_speed_kmh": bg_speed,
                   "bg_waiting_s": float(vts.get("waitingTime")) if vts is not None else float("nan")}


def draw_map(net, pickups, seed, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 9))
    for e in net.getEdges():
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#d0d0d0", lw=0.5, zorder=1)
    for pk in pickups:
        pts = [p for eid in pk["edges"] for p in net.getEdge(eid).getShape()]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#d62728", lw=1.2, alpha=0.35, zorder=2)
    hx, hy = zip(*(net.convertLonLat2XY(pk["home_lon"], pk["home_lat"]) for pk in pickups))
    ax.scatter(hx, hy, s=28, color="#1f6fd1", edgecolor="white", lw=0.6, zorder=3,
               label=f"Pickup (patient home, WorldPop-weighted): {len(pickups)}")
    ax.plot(*net.convertLonLat2XY(GATE[1], GATE[0]), "P", color="#d62728", ms=16, mec="black", zorder=4,
            label="Gate 1, National Hospital")
    ax.plot([], [], color="#d62728", lw=1.5, alpha=0.6, label="Route to Gate 1")
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(f"Ambulance trips, seed {seed} (SUMO, Colombo network)")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, bbox_inches="tight")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n-trips", type=int, default=30, help="ambulance trips per seed (0009: 30)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3], help="random seeds (0009: 1 2 3)")
    ap.add_argument("--period", type=float, default=1.0,
                    help="background traffic: one new car every PERIOD s (0009: calibrated level)")
    ap.add_argument("--warmup", type=int, default=600, help="s of background traffic before the first ambulance")
    ap.add_argument("--spacing", type=int, default=60, help="s between ambulance departures")
    ap.add_argument("--min-route", type=float, default=500, help="min route length to Gate 1, m")
    ap.add_argument("--no-bluelight", dest="bluelight", action="store_false",
                    help="ambulances drive like normal cars (0009: bluelight on)")
    ap.add_argument("--run", action="store_true", help="run SUMO for each seed and check the trips")
    ap.add_argument("--map", type=Path, default=REPO_ROOT / "docs" / "img" / "ambulance-trips.png")
    ap.add_argument("--out", type=Path, default=TRIPS_DIR,
                    help="output folder (default sim/sumo/colombo/trips), e.g. .../trips/offpeak for one traffic level")
    args = ap.parse_args()

    import sumolib

    if not NET_FILE.exists():
        sys.exit(f"{NET_FILE} missing: run scripts/sumo/build_sumo_net.py --name {AREA} --lefthand --seed 1 first")
    if not WORLDPOP.exists():
        sys.exit(f"{WORLDPOP} missing: download it (docs/data.md section 4)")
    net = sumolib.net.readNet(str(NET_FILE), withInternal=False)

    # last departure + 30 min for the last ambulance to arrive
    end = args.warmup + (args.n_trips - 1) * args.spacing + 1800
    summary, seed1_pickups = [], None
    for seed in args.seeds:
        seed_dir = args.out / f"seed{seed}"
        seed_dir.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(seed)
        pickups = sample_pickups(net, args.n_trips, rng, args.min_route)
        write_ambulances(seed_dir / "ambulances.rou.xml", pickups, args.warmup, args.spacing, args.bluelight)
        write_background(seed_dir / "background.rou.xml", seed, args.period, end)
        write_config(seed_dir / "trips.sumocfg", seed, end, args.bluelight)
        with open(seed_dir / "pickups.csv", "w", newline="") as f:
            cols = ["id", "depart", "home_lat", "home_lon", "snap_m", "start_edge", "depart_pos", "route_m"]
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(pickups)
        routes = np.array([pk["route_m"] for pk in pickups]) / 1000
        print(f"seed {seed}: {len(pickups)} pickups, route {routes.min():.1f}-{routes.max():.1f} km "
              f"(median {np.median(routes):.1f}) -> {seed_dir}")
        if seed == args.seeds[0]:
            seed1_pickups = pickups

        if args.run:
            trips, st = run_seed(seed_dir)
            arrived = 0
            for pk in pickups:
                t = trips.get(pk["id"])
                ok = t is not None and float(t.get("arrival", -1)) > 0
                arrived += ok
                dur = float(t.get("duration")) if ok else float("nan")
                summary.append({"seed": seed, "id": pk["id"], "route_m": pk["route_m"], "arrived": ok,
                                "travel_s": dur, "avg_kmh": round(pk["route_m"] / dur * 3.6, 1) if ok else "",
                                "waiting_s": float(t.get("waitingTime")) if t is not None else "",
                                "home_lat": pk["home_lat"], "home_lon": pk["home_lon"]})
            durs = [r["travel_s"] for r in summary if r["seed"] == seed and r["arrived"]]
            flag = "ok" if arrived == len(pickups) and st["teleports"] == 0 else "!!"
            print(f"  [{flag}] arrived {arrived}/{len(pickups)}, teleports {st['teleports']}, "
                  f"ambulance travel {np.median(durs) / 60:.1f} min median ({min(durs) / 60:.1f}-"
                  f"{max(durs) / 60:.1f}); background {st['bg_cars']} cars, avg {st['bg_speed_kmh']:.1f} km/h")

    if args.run and summary:
        out = args.out / "summary.csv"
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
            w.writeheader()
            w.writerows(summary)
        ok = [r for r in summary if r["arrived"]]
        print(f"\nAll seeds: {len(ok)}/{len(summary)} ambulances arrived; "
              f"median travel {np.median([r['travel_s'] for r in ok]) / 60:.1f} min, "
              f"median speed {np.median([r['avg_kmh'] for r in ok]):.1f} km/h")
        print(f"saved {out}")
        draw_map(net, seed1_pickups, args.seeds[0], args.map)
        print(f"saved {args.map}")
    print("\n-> record the numbers in docs/data.md and decision 0009")


if __name__ == "__main__":
    main()
