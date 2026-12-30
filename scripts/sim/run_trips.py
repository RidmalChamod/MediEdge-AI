"""Play all trips with the test runner and a simple method (Phase 4 tasks 3 and 5, #95, #106; src/mediedge/runner.py,
src/mediedge/choosers.py).

--check: compare the runner with the metrics of decision 0017 (EXP-011): always move, "the AI stops", no switch time,
every server free. The two count differently: 0017 lets several preparations run at the same time and never cancels
one before 60 s; the runner has one preparation and one command per second.

Without --check: plays one method with the simulated loads (decision 0019), all repeats, and saves one row per second.
b5 and b6 need weights, which are also in the file name (b6-0.1-0.1-0.01_runs_p20_s1.csv). The defaults are NOT
tuned: they only show that the methods run (configs/choosers.json).

--engine: the Phase 5 engine (decision 0020, src/mediedge/engine.py) instead of the simple preparation step. It waits
with the start (--start once: does not), checks every plan and has a backup plan. --failure: one server goes down.

Usage (800 m; the prediction files come from predict_road_graph.py for --check, and from predict_hmm.py for the
methods: road_next = the road graph with the stay in the next area. data.md section 12):
  python scripts/sim/run_trips.py --check
  python scripts/sim/run_trips.py --case runs --prep 20 --switch 1      # -> results/runs/ (not in git)
  python scripts/sim/run_trips.py --method skip --prep 20 --switch 1    # always, never, skip, b5, b6
  python scripts/sim/run_trips.py --engine --switch 1 --failure current
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import a3, choosers as ch, edge_servers as es  # noqa: E402
from mediedge import engine as en, preparation as pr, runner, safety, trigger  # noqa: E402
from mediedge.preparations import preparations, summary  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, prepare, truth_table  # noqa: E402

DATA = ROOT / "data" / "processed"
METHODS = ("always", "never", "skip", "b5", "b6")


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


def signals(folder: Path, towers: pd.DataFrame, edge_map: dict) -> dict:
    """trip_id -> seconds x servers, SINR of the strongest tower (B5, B6)."""
    sites, out = dict(zip(towers.cell_id, towers.site_id)), {}
    for f in sorted(folder.glob("trace_*.csv")):
        d = pd.read_csv(f, usecols=lambda c: c in ("trip_id", "t_trip_s") or c.startswith(a3.SINR_PREFIX))
        d = d.rename(columns=lambda c: c.removeprefix(a3.SINR_PREFIX))
        for tid, g in d.groupby("trip_id"):
            g = g.assign(t_trip_s=g.t_trip_s.round().astype(int)).sort_values("t_trip_s")
            out[tid] = ch.server_signals(g.set_index("t_trip_s").drop(columns="trip_id"), sites, edge_map)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--method", choices=METHODS, default="always")
    ap.add_argument("--pred", type=Path, help="prediction file (default: road_graph or road_next, see above)")
    ap.add_argument("--traces", type=Path, default=DATA / "traces_isd800", help="folder of trace_*.csv (b5, b6)")
    ap.add_argument("--b5", type=float, default=20, help="weight load_db, not tuned")
    ap.add_argument("--b6", type=float, nargs=3, default=[0.1, 0.1, 0.01], metavar=("MOVE", "ROUTE", "SIGNAL"),
                    help="weights, not tuned")
    ap.add_argument("--labels", type=Path, default=DATA / "site_labels_isd800_a3.csv")
    ap.add_argument("--edge-map", type=Path, default=DATA / "edge_groups_isd800.csv")
    ap.add_argument("--towers", type=Path, default=DATA / "towers_uniform_isd800.csv")
    ap.add_argument("--check", action="store_true", help="compare with the metrics of 0017")
    ap.add_argument("--case", choices=runner.CASES, default="runs", help="new server not ready: the AI runs / stops")
    ap.add_argument("--prep", type=int, default=20, help="preparation time, s")
    ap.add_argument("--switch", type=int, default=0, help="switch time, s")
    ap.add_argument("--engine", action="store_true", help="use the Phase 5 engine")
    ap.add_argument("--start", choices=("wait", "once"), default="wait", help="engine: wait (0020) or start at once")
    ap.add_argument("--no-limit", action="store_true", help="engine: without the 100 ms rule of the safety check")
    ap.add_argument("--spread", type=float, help="engine: spread of the preparation time (default: configs/trigger.json)")
    ap.add_argument("--failure", choices=safety.FAILURES, help="engine: this server goes down during every trip")
    a = ap.parse_args()
    if not a.engine and (a.failure or a.no_limit or a.spread is not None or a.start != "wait"):
        sys.exit("[stop] --start, --no-limit, --spread and --failure need --engine")
    if a.pred is None:
        name = "road_graph" if a.check else "road_next"             # every method: the same predictions
        a.pred = ROOT / "results" / "predictions" / f"{name}_isd800_a3.csv"
    if not a.pred.is_file():
        sys.exit(f"[stop] {a.pred} not found: see the usage in this script and data.md section 12")

    cfg, scfg = runner.load_config(), es.load_config()
    if cfg["early_switch"]:
        sys.exit("[stop] early_switch does not fit always move: the AI would jump ahead and straight back")
    edge_map = load_edge_map(a.edge_map)
    truth = truth_table(*load_labels(a.labels), edge_map=edge_map)
    pred = pd.read_csv(a.pred)
    trips = {tid: g for tid, g in runner.trip_rows(pred, truth, edge_map).groupby("trip_id", sort=False)}
    if a.check:
        return check(trips, pred, truth, edge_map, cfg)

    towers = pd.read_csv(a.towers)
    near = es.neighbours(towers, edge_map, scfg["neighbour_m"])
    areas = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict()
    rules = runner.Rules(prep_s=a.prep, switch_s=a.switch, case=a.case, cancel_after_s=cfg["cancel_after_s"],
                         full_after_s=cfg["full_after_s"])
    ccfg = ch.load_config()
    make = {"always": lambda: runner.always_move, "never": lambda: ch.never_move,
            "skip": lambda: ch.SkipShort(a.prep, ccfg["margin_s"], ccfg["floor_s"]),
            "b5": lambda: ch.SignalLoad(a.b5, ccfg["min_sinr_db"]),
            "b6": lambda: ch.FixedMix(*a.b6, near, areas)}[a.method]
    heard = signals(a.traces, towers, edge_map) if a.method in ("b5", "b6") else {}
    if a.method == "b5":                                  # does not know the route
        trips = {k: g.assign(next_edge=None, next_in_s=np.inf, prob=0.0) for k, g in trips.items()}
    setup = None
    if a.engine:
        tcfg, sfcfg, pcfg = trigger.load_config(), safety.load_config(), pr.load_config()
        if a.spread is not None:
            tcfg["prep_spread"] = a.spread
        sfcfg["limit_rule"] = sfcfg["limit_rule"] and not a.no_limit
        # b5 does not know the route, so it has no time to wait for
        setup = en.Setup(near, areas, scfg["limit_ms"], tcfg, pcfg, sfcfg, at_once=a.start == "once" or a.method == "b5")
    logs = []
    for r in range(1, scfg["repeats"] + 1):
        for tid, g in trips.items():
            state = es.server_state(tid, r, int(g.t_trip_s.max()) + 1, list(near), scfg)
            engine = en.Engine(tid, r, g.cur_edge.iat[0], rules, setup) if a.engine else None
            failure = safety.draw_failure(g, r, a.failure, scfg["seed"]) if a.failure else None
            if failure:
                state = safety.with_failure(state, *failure)
            log = runner.play(g, make(), rules, state, scfg["load_max"], heard.get(tid), engine)
            log.insert(1, "repeat", r)
            logs.append(log)
    log = pd.concat(logs, ignore_index=True)
    weights = {"b5": [a.b5], "b6": a.b6}.get(a.method, [])                # in the name: tuning runs stay separate
    name = "-".join([a.method, *(f"{w:g}" for w in weights)])
    if a.engine:
        name += f"_engine-{'once' if setup.at_once else 'wait'}" + ("-nolimit" if not setup.safety["limit_rule"] else "")
        name += (f"-spread{a.spread:g}" if a.spread is not None else "") + (f"-fail-{a.failure}" if a.failure else "")
    out = ROOT / "results" / "runs" / f"{name}_{a.case}_p{a.prep}_s{a.switch}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    log.to_csv(out, index=False, float_format="%.4f")

    n = len(trips) * scfg["repeats"]
    print(f"[ok] {out.relative_to(ROOT)}: {len(trips)} trips x {scfg['repeats']} repeats")
    print("Per trip: " + ", ".join(f"{k} {v / n:.2f}" for k, v in {**runner.totals(log), **(en.totals(log) if a.engine else {})}.items()))
    print("Reasons: " + str(log[log.reason != ""].groupby(["command", "reason"]).size().to_dict()))
    on = log[log.running]
    dist = np.array([areas[x] for x in zip(on.ai_edge, on.cur_edge)])
    print(f"Time over {scfg['limit_ms']} ms (share of the time the AI runs):")
    print(pd.DataFrame({f"AI {b} ms": {f"{d} ms per area": (es.response_ms(b, on.load, dist * d) > scfg["limit_ms"]).mean()
                                       for d in scfg["rtt_per_area_ms"]} for b in scfg["ai_ms"]}).round(3).to_string())


if __name__ == "__main__":
    main()
