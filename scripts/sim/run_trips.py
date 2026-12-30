"""Play all trips with the test runner (Phase 4 task 3, #95; src/mediedge/runner.py).

--check: compare the runner with the metrics of decision 0017 (EXP-011): always move, "the AI stops", no switch time,
every server free. The two count differently: 0017 lets several preparations run at the same time and never cancels
one before 60 s; the runner has one preparation and one command per second.

Without --check: plays "always move" with the simulated loads (decision 0019), all repeats, and saves one row per second.

Usage (800 m; the prediction file comes from scripts/sim/predict_road_graph.py, data.md section 12):
  python scripts/sim/run_trips.py --check
  python scripts/sim/run_trips.py --case runs --prep 20 --switch 1      # -> results/runs/ (not in git)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import edge_servers as es  # noqa: E402
from mediedge import runner  # noqa: E402
from mediedge.preparations import preparations, summary  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, prepare, truth_table  # noqa: E402

DATA = ROOT / "data" / "processed"


def check(trips: dict, pred: pd.DataFrame, truth: pd.DataFrame, edge_map: dict, cfg: dict):
    preps, migs = preparations(prepare(pred, truth, edge_map))
    old = summary(preps, migs, len(trips))
    rows = []
    for T in cfg["prep_time_s"]:
        row = {"prep_s": T, "0017": old[f"interruption_{T:g}s"], "0017 preps": len(preps),
               "0017 wasted": int((~preps.used.astype(bool)).sum())}
        for name, wait in ((f"runner (cancel after {cfg['cancel_after_s']} s)", cfg["cancel_after_s"]),
                           ("runner (cancel at once)", 1)):
            rules = runner.Rules(prep_s=T, case="stops", cancel_after_s=wait)
            t = runner.totals(pd.concat([runner.play(g, runner.always_move, rules) for g in trips.values()]))
            row.update({name: t["interruption_s"] / len(trips), f"{name}: preps": t["preparations"],
                        f"{name}: wasted": t["wasted"], f"{name}: moves": t["moves"]})
        rows.append(row)
    print(f"{len(trips)} trips, {len(migs)} real changes of server area. Interruption in seconds per trip:")
    print(pd.DataFrame(rows).set_index("prep_s").T.round(2).to_string())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pred", type=Path, default=ROOT / "results" / "predictions" / "road_graph_isd800_a3.csv")
    ap.add_argument("--labels", type=Path, default=DATA / "site_labels_isd800_a3.csv")
    ap.add_argument("--edge-map", type=Path, default=DATA / "edge_groups_isd800.csv")
    ap.add_argument("--towers", type=Path, default=DATA / "towers_uniform_isd800.csv")
    ap.add_argument("--check", action="store_true", help="compare with the metrics of 0017")
    ap.add_argument("--case", choices=runner.CASES, default="runs", help="new server not ready: the AI runs / stops")
    ap.add_argument("--prep", type=int, default=20, help="preparation time, s")
    ap.add_argument("--switch", type=int, default=0, help="switch time, s")
    a = ap.parse_args()
    if not a.pred.is_file():
        sys.exit(f"[stop] {a.pred} not found: run scripts/sim/predict_road_graph.py first (data.md section 12)")

    cfg, scfg = runner.load_config(), es.load_config()
    if cfg["early_switch"]:
        sys.exit("[stop] early_switch does not fit always move: the AI would jump ahead and straight back")
    edge_map = load_edge_map(a.edge_map)
    truth = truth_table(*load_labels(a.labels), edge_map=edge_map)
    pred = pd.read_csv(a.pred)
    trips = {tid: g for tid, g in runner.trip_rows(pred, truth, edge_map).groupby("trip_id", sort=False)}
    if a.check:
        return check(trips, pred, truth, edge_map, cfg)

    near = es.neighbours(pd.read_csv(a.towers), edge_map, scfg["neighbour_m"])
    areas = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict()
    rules = runner.Rules(prep_s=a.prep, switch_s=a.switch, case=a.case, cancel_after_s=cfg["cancel_after_s"],
                         full_after_s=cfg["full_after_s"])
    logs = []
    for r in range(1, scfg["repeats"] + 1):
        for tid, g in trips.items():
            state = es.server_state(tid, r, int(g.t_trip_s.max()) + 1, list(near), scfg)
            log = runner.play(g, runner.always_move, rules, state, scfg["load_max"])
            log.insert(1, "repeat", r)
            logs.append(log)
    log = pd.concat(logs, ignore_index=True)
    out = ROOT / "results" / "runs" / f"always_move_{a.case}_p{a.prep}_s{a.switch}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    log.to_csv(out, index=False, float_format="%.4f")

    n = len(trips) * scfg["repeats"]
    print(f"[ok] {out.relative_to(ROOT)}: {len(trips)} trips x {scfg['repeats']} repeats")
    print("Per trip: " + ", ".join(f"{k} {v / n:.2f}" for k, v in runner.totals(log).items()))
    print("Reasons: " + str(log[log.reason != ""].groupby(["command", "reason"]).size().to_dict()))
    on = log[log.running]
    dist = np.array([areas[x] for x in zip(on.ai_edge, on.cur_edge)])
    print(f"Time over {scfg['limit_ms']} ms (share of the time the AI runs):")
    print(pd.DataFrame({f"AI {b} ms": {f"{d} ms per area": (es.response_ms(b, on.load, dist * d) > scfg["limit_ms"]).mean()
                                       for d in scfg["rtt_per_area_ms"]} for b in scfg["ai_ms"]}).round(3).to_string())


if __name__ == "__main__":
    main()
