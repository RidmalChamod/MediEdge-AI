"""Ambulance trips that leave the planned route: detours and a hospital change during the trip (Phase 4 task 10, #111).

Until now every simulated ambulance follows the route the decision engine expects (the shortest route to Gate 1). These
trips test what happens when it does not. Pickups, background traffic, ambulance type and checks are those of
make_ambulance_trips.py (decision 0009), so only the route differs.

  detour           The planned route is the shortest route to Gate 1. The driven route passes one extra road, 300-800 m
                   away from the planned route near the middle of the trip (40-60 % of its length): shortest route
                   pickup -> extra road -> Gate 1. It is at least 200 m longer and leaves the planned route after at
                   least 20 % of it. Like a closed road, or a driver who takes another way.
  hospital_change  The ambulance drives the planned route to Gate 1 and turns, at 30-70 % of its length, to a second
                   hospital (--hospital, default: Lady Ridgeway Hospital for Children, Borella).

Every driven route is written as a fixed list of roads in ambulances.rou.xml, so SUMO and Simu5G play the same trip.
The planned route and the point where the driven route leaves it are in planned_routes.csv: the second at which it leaves
comes from the traces (the first second on a normal road that is not in `planned_edges`; junction roads, whose names start
with ":", are ignored, because they are never in `planned_edges`).

Check (0009): every ambulance arrives, 0 ambulance teleports, background teleports below 0.1 % (over all seeds).

Usage (off-peak traffic as seeds 1-3 of decision 0016; the counts and seeds are proposed in #111):
  python scripts/sumo/make_detour_trips.py --kind detour --seeds 7 --n-trips 30 --run
  python scripts/sumo/make_detour_trips.py --kind hospital_change --seeds 8 --n-trips 20 --run
  sumo-gui -c sim/sumo/colombo/trips/detour/seed7/trips.sumocfg                  # watch one seed

Output (git-ignored, regenerate any time)
  sim/sumo/colombo/trips/<kind>/seed<N>/ambulances.rou.xml, background.rou.xml, trips.sumocfg, pickups.csv,
      planned_routes.csv, map.png
  sim/sumo/colombo/trips/<kind>/seed<N>/tripinfo.xml, stats.xml          (with --run)
  sim/sumo/colombo/trips/<kind>/summary.csv                               (with --run: one row per ambulance)
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ambulance_trips as mat  # noqa: E402  (also finds SUMO and sets SUMO_HOME)
from test_ambulance import GATE  # noqa: E402

KINDS = ("detour", "hospital_change")
# Lady Ridgeway Hospital for Children, Borella (point checked on a map by Dilumi26, #111). The ambulance arrives on the
# nearest road, Park Avenue, about 30 m away.
SECOND_HOSPITAL = (6.919541, 79.876410)
DETOUR_AT = (0.4, 0.6)          # share of the planned route where the extra road is looked for
DETOUR_M = (300, 800)           # distance of the extra road from that point
MIN_EXTRA_M = 200               # a detour is at least this much longer than the planned route
MIN_LEAVE = 0.2                 # ... and leaves it after at least this share of its length (not at the pickup)
CHANGE_AT = (0.3, 0.7)          # share of the planned route where the hospital changes
TRIES = 200                     # per pickup, to find a usable detour or change


# ---------------------------------------------------------------- routes
def point_at(net, edges, depart_pos, share):
    """(index of the edge, x, y) at `share` of the route length, counted from the departure position."""
    lengths = np.array([net.getEdge(e).getLength() for e in edges])
    lengths[0] -= depart_pos
    target = share * lengths.sum()
    k = int(np.searchsorted(np.cumsum(lengths), target))
    k = min(k, len(edges) - 1)
    before = lengths[:k].sum()
    along = target - before + (depart_pos if k == 0 else 0.0)
    shape = net.getEdge(edges[k]).getShape()
    x, y = _along(shape, along)
    return k, x, y


def _along(shape, dist):
    for (x1, y1), (x2, y2) in zip(shape[:-1], shape[1:]):
        seg = float(np.hypot(x2 - x1, y2 - y1))
        if dist <= seg and seg > 0:
            f = dist / seg
            return x1 + f * (x2 - x1), y1 + f * (y2 - y1)
        dist -= seg
    return shape[-1]


def route_length(net, edges, depart_pos, arrival_pos):
    return sum(net.getEdge(e).getLength() for e in edges[:-1]) - depart_pos + arrival_pos


def shortest(net, a, b):
    path, _ = net.getShortestPath(net.getEdge(a), net.getEdge(b), vClass="passenger")
    return [e.getID() for e in path] if path else None


def leave_index(planned, driven):
    """First position where the driven route is no longer the planned one."""
    for i, (p, d) in enumerate(zip(planned, driven)):
        if p != d:
            return i
    return min(len(planned), len(driven))


def detour(net, pk, rng):
    """Driven route through one extra road, or None."""
    planned, on_route = pk["edges"], set(pk["edges"])
    for _ in range(TRIES):
        _, x, y = point_at(net, planned, pk["depart_pos"], rng.uniform(*DETOUR_AT))
        near = [e for e, d in net.getNeighboringEdges(x, y, DETOUR_M[1])
                if d >= DETOUR_M[0] and e.allows("passenger") and e.getID() not in on_route]
        if not near:
            continue
        via = near[rng.integers(len(near))].getID()
        a, b = shortest(net, planned[0], via), shortest(net, via, planned[-1])
        if not a or not b:
            continue
        driven = a + b[1:]
        if len(set(driven)) < len(driven):            # no road twice: no loops or U-turns through the extra road
            continue
        planned_m = route_length(net, planned, pk["depart_pos"], pk["arrival_pos"])
        extra = route_length(net, driven, pk["depart_pos"], pk["arrival_pos"]) - planned_m
        left = route_length(net, planned[:leave_index(planned, driven) + 1], pk["depart_pos"], 0.0)
        if extra < MIN_EXTRA_M or left < MIN_LEAVE * planned_m:
            continue
        return driven, {"via_edge": via}
    return None


def hospital_change(net, pk, rng, target, target_pos):
    """Driven route that turns to the second hospital, or None."""
    planned = pk["edges"]
    for _ in range(TRIES):
        share = rng.uniform(*CHANGE_AT)
        k, _, _ = point_at(net, planned, pk["depart_pos"], share)
        rest = shortest(net, planned[k], target)
        if not rest:
            continue
        driven = planned[:k] + rest
        if len(set(driven)) < len(driven) or leave_index(planned, driven) >= len(planned):
            continue
        return driven, {"change_share": round(share, 3), "change_edge": planned[k]}
    return None


def hospital_edge(net, lat, lon):
    """The road nearest to the second hospital and the position on it."""
    x, y = net.convertLonLat2XY(lon, lat)
    near = sorted(((e, d) for e, d in net.getNeighboringEdges(x, y, 300) if e.allows("passenger")), key=lambda t: t[1])
    if not near:
        sys.exit(f"No road within 300 m of the second hospital {lat}, {lon}")
    edge = near[0][0]
    _, pos, _ = edge.getClosestLanePosDist((x, y))
    return edge.getID(), float(min(max(pos, 1.0), edge.getLength() - 1.0)), near[0][1]


def teleported(warnings_log):
    """Ids of the vehicles SUMO teleported, from its warnings."""
    text = Path(warnings_log).read_text(encoding="utf-8", errors="replace") if Path(warnings_log).is_file() else ""
    return sorted(set(re.findall(r"Teleporting vehicle '([^']+)'", text)))


# ---------------------------------------------------------------- map
def draw_map(net, pickups, title, out, hospital=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def xy(edges):
        pts = [p for e in edges for p in net.getEdge(e).getShape()]
        return [p[0] for p in pts], [p[1] for p in pts]

    fig, ax = plt.subplots(figsize=(9, 9))
    for e in net.getEdges():
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#d0d0d0", lw=0.5, zorder=1)
    for i, pk in enumerate(pickups):
        ax.plot(*xy(pk["planned"]), color="#1f6fd1", lw=1.2, ls="--", alpha=0.5, zorder=2,
                label="Planned route (shortest to Gate 1)" if i == 0 else None)
        ax.plot(*xy(pk["edges"]), color="#d62728", lw=1.2, alpha=0.45, zorder=3,
                label="Driven route" if i == 0 else None)
    ax.plot(*net.convertLonLat2XY(GATE[1], GATE[0]), "P", color="#1f6fd1", ms=15, mec="black", zorder=4,
            label="Gate 1, National Hospital")
    if hospital:
        ax.plot(*net.convertLonLat2XY(hospital[1], hospital[0]), "P", color="#d62728", ms=15, mec="black", zorder=4,
                label="Second hospital")
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(title)
    fig.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kind", choices=KINDS, required=True)
    ap.add_argument("--n-trips", type=int, default=30, help="ambulance trips per seed (#111: 30 detours, 20 changes)")
    ap.add_argument("--seeds", type=int, nargs="+", required=True, help="new seeds, not 1-6 (#111: 7 detour, 8 change)")
    ap.add_argument("--period", type=float, default=4.0, help="background traffic, s per new car (0016 off-peak: 4)")
    ap.add_argument("--warmup", type=int, default=600)
    ap.add_argument("--spacing", type=int, default=60)
    ap.add_argument("--min-route", type=float, default=500, help="min planned route length to Gate 1, m (0009)")
    ap.add_argument("--hospital", type=float, nargs=2, default=SECOND_HOSPITAL, metavar=("LAT", "LON"),
                    help="second hospital for --kind hospital_change")
    ap.add_argument("--run", action="store_true", help="run SUMO for each seed and check the trips")
    ap.add_argument("--out", type=Path, default=None, help="default sim/sumo/colombo/trips/<kind>")
    args = ap.parse_args()
    if set(args.seeds) & set(range(1, 7)):
        sys.exit("Seeds 1-6 are the 180 normal trips (0016): use new seeds")

    import sumolib

    if not mat.NET_FILE.exists():
        sys.exit(f"{mat.NET_FILE} missing: run scripts/sumo/build_sumo_net.py first")
    net = sumolib.net.readNet(str(mat.NET_FILE), withInternal=False)
    out_dir = args.out or mat.TRIPS_DIR / args.kind
    target = None
    if args.kind == "hospital_change":
        target = hospital_edge(net, *args.hospital)
        print(f"second hospital: road {target[0]} at {target[1]:.0f} m ({target[2]:.0f} m from the point given)")

    end = args.warmup + (args.n_trips - 1) * args.spacing + 1800
    summary = []
    for seed in args.seeds:
        seed_dir = out_dir / f"seed{seed}"
        seed_dir.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(seed)
        pickups, skipped = [], 0
        while len(pickups) < args.n_trips:
            pk = mat.sample_pickups(net, 1, rng, args.min_route)[0]
            found = detour(net, pk, rng) if args.kind == "detour" else hospital_change(net, pk, rng, *target[:2])
            if found is None:
                skipped += 1
                continue
            driven, extra = found
            pk["planned"], pk["planned_m"], pk["edges"] = pk["edges"], pk["route_m"], driven
            if args.kind == "hospital_change":
                pk["arrival_pos"] = round(target[1], 1)
            pk["route_m"] = round(route_length(net, driven, pk["depart_pos"], pk["arrival_pos"]), 1)
            pk.update(extra, leave_at=leave_index(pk["planned"], driven), kind=args.kind)
            pk["leave_edge"] = driven[pk["leave_at"]]
            pickups.append(pk)
        mat.write_ambulances(seed_dir / "ambulances.rou.xml", pickups, args.warmup, args.spacing, True)
        mat.write_background(seed_dir / "background.rou.xml", seed, args.period, end)
        mat.write_config(seed_dir / "trips.sumocfg", seed, end, True)
        cols = ["id", "kind", "depart", "start_edge", "depart_pos", "planned_m", "route_m", "leave_at", "leave_edge",
                "via_edge", "change_share", "change_edge", "planned_edges", "driven_edges"]
        with open(seed_dir / "planned_routes.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for pk in pickups:
                w.writerow({**pk, "planned_edges": " ".join(pk["planned"]), "driven_edges": " ".join(pk["edges"])})
        with open(seed_dir / "pickups.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "depart", "home_lat", "home_lon", "snap_m", "start_edge",
                                              "depart_pos", "route_m"], extrasaction="ignore")
            w.writeheader()
            w.writerows(pickups)
        extra = np.array([pk["route_m"] - pk["planned_m"] for pk in pickups])
        print(f"seed {seed}: {len(pickups)} {args.kind} trips ({skipped} pickups skipped), planned "
              f"{np.median([pk['planned_m'] for pk in pickups]) / 1000:.1f} km median, driven minus planned "
              f"{np.median(extra):+.0f} m median ({extra.min():+.0f} to {extra.max():+.0f}) -> {seed_dir}")
        draw_map(net, pickups, f"{args.kind.replace('_', ' ').capitalize()} trips, seed {seed}", seed_dir / "map.png",
                 args.hospital if args.kind == "hospital_change" else None)

        if args.run:
            trips, st = mat.run_seed(seed_dir, seed_dir / "warnings.log")
            gone = teleported(seed_dir / "warnings.log")
            amb_gone = [v for v in gone if v.startswith("amb")]
            arrived = 0
            for pk in pickups:
                t = trips.get(pk["id"])
                ok = t is not None and float(t.get("arrival", -1)) > 0
                arrived += ok
                dur = float(t.get("duration")) if ok else float("nan")
                summary.append({"seed": seed, "id": pk["id"], "kind": args.kind, "planned_m": pk["planned_m"],
                                "route_m": pk["route_m"], "arrived": ok, "travel_s": dur,
                                "avg_kmh": round(pk["route_m"] / dur * 3.6, 1) if ok else ""})
            durs = [r["travel_s"] for r in summary if r["seed"] == seed and r["arrived"]]
            flag = "ok" if arrived == len(pickups) and not amb_gone else "!!"
            bg_gone = len(gone) - len(amb_gone)
            print(f"  [{flag}] arrived {arrived}/{len(pickups)}, ambulance teleports {len(amb_gone)}, background teleports "
                  f"{bg_gone} of {st['bg_cars']} cars ({100 * bg_gone / max(st['bg_cars'], 1):.2f} %; 0009: below 0.1 % "
                  f"over all seeds)")
            print(f"       ambulance travel "
                  f"{np.median(durs) / 60:.1f} min median ({min(durs) / 60:.1f}-{max(durs) / 60:.1f}); "
                  f"background {st['bg_cars']} cars, avg {st['bg_speed_kmh']:.1f} km/h")

    if args.run and summary:
        path = out_dir / "summary.csv"
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
            w.writeheader()
            w.writerows(summary)
        print(f"saved {path}")


if __name__ == "__main__":
    main()
