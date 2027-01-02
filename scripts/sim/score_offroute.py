"""The simple methods on the trips that leave the planned route: detours and hospital changes (Phase 4 task 10, #111).

Same main case, engine, loads and scoring as tune_baselines.py (EXP-012), so the costs can be compared with the 180
normal trips. Nothing is tuned on these trips: B6 keeps the weights the normal trips chose in EXP-012 (B6 move 0.2,
route 0, signal 0 on four of six folds; B6 with the response time move 0.05, route 0, signal 0 on all six).

Every method is played twice: with the road graph that never knows about the new hospital (road_next) and with the one
that is told when the ambulance leaves the route to Gate 1 (road_next_told, predict_hmm.py --told). The detours are the
same in both: the road graph always finds the shortest way to Gate 1 from wherever the ambulance is. LinUCB is not played
here: it needs the models trained on the normal trips (train_linucb.py).

Output (git-ignored): results/scores/offroute_methods.csv, one row per method, prediction and kind of trip.

Usage (after predict_hmm.py --test-traces ... --told, data.md section 15):
  python scripts/sim/score_offroute.py
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tune_baselines as tb  # noqa: E402
from mediedge import choosers as ch, edge_servers as es, preparation as pr, runner, safety  # noqa: E402
from mediedge import stay_scoring as ss, trigger  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, truth_table  # noqa: E402
from run_trips import DATA, signals  # noqa: E402

PRED = ROOT / "results" / "predictions"
PREDS = {"never told": "road_next_isd800_offroute_a3.csv", "told": "road_next_told_isd800_offroute_a3.csv"}
METHODS = {"always": ("always", ()), "never": ("never", ()), "skip": ("skip", ()),
           "B6 fixed mix": ("b6", (0.2, 0.0, 0.0)), "B6 with the response time": ("b6r", (0.05, 0.0, 0.0))}


def setup(pred_file: Path, traces: Path, labels: Path):
    """tune_baselines.setup() with other trips and predictions."""
    ccfg, scfg, rcfg = ch.load_config(), es.load_config(), runner.load_config()
    main = ccfg["main_case"]
    edge_map = load_edge_map(DATA / "edge_groups_isd800.csv")
    towers = pd.read_csv(DATA / "towers_uniform_isd800.csv")
    truth = truth_table(*load_labels(labels), edge_map=edge_map)
    rows = runner.trip_rows(pd.read_csv(pred_file), truth, edge_map)
    near = es.neighbours(towers, edge_map, scfg["neighbour_m"])
    areas = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict()
    plan = {"areas": areas, "near": near, "limit_ms": scfg["limit_ms"], "trigger": trigger.load_config(),
            "preparation": pr.load_config(), "safety": {**safety.load_config(), "limit_rule": False}}
    tb.W.clear()
    tb.W.update(ccfg=ccfg, scfg=scfg, main=main, trips={k: g for k, g in rows.groupby("trip_id", sort=False)},
                near=near, areas=areas, plan=plan, heard=signals(traces, towers, edge_map),
                rules=runner.Rules(prep_s=main["prep_s"], switch_s=main["switch_s"], case=main["case"],
                                   cancel_after_s=rcfg["cancel_after_s"], full_after_s=rcfg["full_after_s"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traces", type=Path, default=DATA / "traces_isd800_offroute")
    ap.add_argument("--labels", type=Path, default=DATA / "site_labels_isd800_offroute_a3.csv")
    a = ap.parse_args()
    missing = [PRED / f for f in PREDS.values() if not (PRED / f).is_file()]
    if missing:
        sys.exit(f"[stop] not found: {', '.join(map(str, missing))}: run predict_hmm.py --test-traces ... --told first")

    cost = ss.load_config()["weights"]
    rows = []
    for told, f in PREDS.items():
        setup(PRED / f, a.traces, a.labels)
        m = tb.W["main"]
        for name, (method, weights) in METHODS.items():
            log = tb.play(method, weights)
            kind = log.trip_id.str.split("-").str[0]
            for k in ("all", *sorted(kind.unique())):
                part = log if k == "all" else log[kind == k]
                t = ss.score(part, tb.W["areas"], m["switch_s"], [m["ai_ms"]], [m["rtt_per_area_ms"]],
                             tb.W["scfg"]["limit_ms"]).iloc[0]
                rows.append({"prediction": told, "trips": k, "method": name, "runs": part.groupby(["trip_id", "repeat"]).ngroups,
                             **{c: t[c] for c in ss.MEASURES}, "p95_ms": t["p95_ms"], "cost": ss.cost(t, cost)})
        print(f"[ok] {told}: {len(tb.W['trips'])} trips x {tb.W['scfg']['repeats']} repeats")

    table = pd.DataFrame(rows)
    out = ROOT / "results" / "scores" / "offroute_methods.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    print(table.round(2).to_string(index=False))
    print(f"[ok] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
