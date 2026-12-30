"""Check the simulated edge servers against decision 0019 (Phase 4 task 2, #94; src/mediedge/edge_servers.py).

Prints the neighbour table, the areas between servers, and the loads of all trips and repeats: average, range and time
full per chosen average. The loads are made from the seed and are not stored; --trip saves one trip to look at.

Usage (800 m):
  python scripts/sim/check_edge_servers.py
  python scripts/sim/check_edge_servers.py --trip peak-s1-amb01 --repeat 1     # -> results/edge_servers/ (not in git)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import edge_servers as es  # noqa: E402
from mediedge.scoring import load_edge_map  # noqa: E402

DATA = ROOT / "data" / "processed"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--towers", type=Path, default=DATA / "towers_uniform_isd800.csv", help="site_id, utm_x, utm_y")
    ap.add_argument("--edge-map", type=Path, default=DATA / "edge_groups_isd800.csv", help="site_id, edge_id")
    ap.add_argument("--trips", type=Path, default=DATA / "site_labels_trips_isd800_a3.csv", help="trip_id, duration_s")
    ap.add_argument("--config", type=Path, default=es.CONFIG_FILE)
    ap.add_argument("--trip", help="save the loads of this trip")
    ap.add_argument("--repeat", type=int, default=1)
    a = ap.parse_args()

    cfg = es.load_config(a.config)
    near = es.neighbours(pd.read_csv(a.towers), load_edge_map(a.edge_map), cfg["neighbour_m"])
    trips = pd.read_csv(a.trips).set_index("trip_id").duration_s.astype(int) + 1
    edges = list(near)

    if a.trip:
        if a.trip not in trips.index:
            sys.exit(f"[stop] {a.trip} is not in {a.trips.name}")
        out = ROOT / "results" / "edge_servers" / f"{a.trip}_r{a.repeat}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        es.server_state(a.trip, a.repeat, trips[a.trip], edges, cfg).to_csv(out, index=False, float_format="%.4f")
        print(f"[ok] {out.relative_to(ROOT)}")
        return

    print("Neighbours")
    for e, n in near.items():
        print(f"  {e}: {', '.join(n)}")
    print("Areas between two servers (pairs):", es.areas_between(near).areas.value_counts().sort_index().to_dict())

    loads, drawn, moves = {m: [] for m in cfg["load_means"]}, [], {m: [] for m in cfg["load_means"]}
    for tid, seconds in trips.items():
        for r in range(1, cfg["repeats"] + 1):
            for e in edges:
                mean, x = es.server_load(tid, r, e, seconds, cfg)
                loads[mean].append(x)
                drawn.append(mean)
                moves[mean].append(np.abs(x[30:] - x[:-30]))
    print(f"\nLoads: {len(trips)} trips x {cfg['repeats']} repeats x {len(edges)} servers")
    rows = []
    for m in cfg["load_means"]:
        x = np.concatenate(loads[m])
        rows.append({"chosen average": m, "drawn": np.mean(np.array(drawn) == m), "real average": x.mean(),
                     "5 %": np.quantile(x, 0.05), "95 %": np.quantile(x, 0.95),
                     "time full": (x >= cfg["load_max"]).mean(), "change in 30 s": np.concatenate(moves[m]).mean(),
                     **{f"over {cfg['limit_ms']} ms, AI {b} ms": (es.response_ms(b, x) > cfg["limit_ms"]).mean()
                        for b in cfg["ai_ms"]}})
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
