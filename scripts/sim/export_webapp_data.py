"""Export real simulation trips for the web app (webapp/, SparkX Submission 4).

The web app must run without the simulation files, so this script writes three small files that are kept in git:
  webapp/backend/data/map.json      main roads, towers with their server, hospital (metres from the top left corner)
  webapp/backend/data/replays.json  a few trips second by second: ambulance, tower, prediction, every command of the
                                    Phase 5 engine, where the AI runs, server loads
  webapp/backend/data/results.json  all 180 trips x 5 repeats: seconds without the AI for three methods

Methods: today    = prepare the new server only after the ambulance has entered its area (the simple step of the runner)
         always   = always move, with the Phase 5 engine (decision 0020)
         mediedge = B6 with the response time (best method so far, EXP-012 to EXP-014), with the Phase 5 engine
Case: the strict one of 0019: the AI does not run while the new server is not ready ("stops"); preparation 30 s (the road
test of Kalalas et al. measured 25 s and 67 s), switch 1 s. Simulated server loads and test values, no measurements.

Replays: for every direction from the hospital, the trip with the most changes of server area (first id if equal).

Usage (needs the 800 m traces, results/predictions/road_next_isd800_a3.csv and the SUMO network; data.md section 12):
  python scripts/sim/export_webapp_data.py --jobs 2
"""
import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts" / "sim")]
import compare_timing as ct  # noqa: E402
from mediedge import edge_servers as es, runner  # noqa: E402

OUT = ROOT / "webapp" / "backend" / "data"
NET = ROOT / "sim" / "sumo" / "colombo" / "colombo.net.xml"
PREP_S, SWITCH_S, CASE = 30, 1, "stops"
METHODS = ("today", "always", "mediedge")
ROADS = ("trunk", "primary", "secondary", "tertiary")
DIRECTIONS = ("east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east")


def after_the_move(s: runner.Seen) -> str | None:
    """Today's method: the AI follows only when the ambulance is already in another area."""
    return s.cur_edge if s.ai_edge != s.cur_edge else None


def play(method: str, tid: str, r: int, state: pd.DataFrame) -> pd.DataFrame:
    if method == "today":
        rules = runner.Rules(PREP_S, SWITCH_S, CASE)
        return runner.play(ct.W["trips"][tid], after_the_move, rules, state, ct.W["scfg"]["load_max"])
    plan = ct.Plan("always" if method == "always" else "b6r", "wait", case=CASE, prep_s=PREP_S, switch_s=SWITCH_S)
    return ct.play_log(plan, tid, r, {"none": state})


def state_of(tid: str, r: int) -> pd.DataFrame:
    return es.server_state(tid, r, int(ct.W["trips"][tid].t_trip_s.max()) + 1, list(ct.W["near"]), ct.W["scfg"])


def score_trip(tid: str) -> list[dict]:
    rows = []
    for r in range(1, ct.W["scfg"]["repeats"] + 1):
        state = state_of(tid, r)
        for m in METHODS:
            t = runner.totals(play(m, tid, r, state))
            rows.append({"trip_id": tid, "method": m, "stop_s": t["interruption_s"], "moves": t["moves"],
                         "wasted": t["wasted"], "only_switch": t["interruption_s"] <= t["moves"] * SWITCH_S})
    return rows


def direction(dx: float, dy_up: float) -> str:
    return DIRECTIONS[round(math.degrees(math.atan2(dy_up, dx)) / 45) % 8]


def positions() -> dict:
    """trip_id -> seconds with utm_x, utm_y and serving_site."""
    cols = ["trip_id", "t_trip_s", "utm_x", "utm_y", "serving_site"]
    d = pd.concat(pd.read_csv(f, usecols=cols) for f in sorted((ct.DATA / "traces_isd800").glob("trace_*.csv")))
    d["t_trip_s"] = d.t_trip_s.round().astype(int)
    return {k: g.sort_values("t_trip_s").reset_index(drop=True) for k, g in d.groupby("trip_id")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    for f in (ct.PRED, NET):
        if not f.is_file():
            sys.exit(f"[stop] {f} not found: see docs/data.md section 12")
    import sumolib
    ct.setup()
    OUT.mkdir(parents=True, exist_ok=True)
    net = sumolib.net.readNet(str(NET))
    off_x, off_y = net.getLocationOffset()
    width, height = net.getBoundary()[2:]
    xy = lambda x, y: [round(x + off_x), round(height - (y + off_y))]                          # noqa: E731

    roads, seen = [], set()
    for e in net.getEdges():
        kind = (e.getType() or "").replace("highway.", "")
        if kind in ROADS and e.getID().lstrip("-") not in seen:
            seen.add(e.getID().lstrip("-"))
            roads.append([ROADS.index(kind), [[round(x), round(height - y)] for x, y in e.getShape()]])
    towers = pd.read_csv(ct.DATA / "towers_uniform_isd800.csv").drop_duplicates("site_id")
    edge_of = dict(pd.read_csv(ct.DATA / "edge_groups_isd800.csv").values)
    sites = {s: [*xy(x, y), edge_of[s]] for s, x, y in zip(towers.site_id, towers.utm_x, towers.utm_y)}

    pos, trips = positions(), ct.W["trips"]
    info = {}
    for tid, g in trips.items():
        p = pos[tid]
        step = ((p.utm_x.diff() ** 2 + p.utm_y.diff() ** 2) ** 0.5).sum()
        end = p.iloc[-1]
        info[tid] = {"id": tid, "traffic": tid.split("-")[0], "km": round(step / 1000, 1), "seconds": len(g),
                     "from": direction(p.utm_x[0] - end.utm_x, p.utm_y[0] - end.utm_y),
                     "areas": int((g.cur_edge != g.cur_edge.shift()).sum()) - 1}
    hospital = xy(end.utm_x, end.utm_y)
    size = {"width": round(width), "height": round(height)}
    (OUT / "map.json").write_text(json.dumps({**size, "hospital": hospital, "sites": sites, "roads": roads},
                                             separators=(",", ":")) + "\n", encoding="utf-8")

    replays = []
    for d in DIRECTIONS:
        group = [i for i in info.values() if i["from"] == d]
        if not group:
            continue
        i = max(group, key=lambda x: x["areas"])
        tid, state = i["id"], state_of(i["id"], 1)
        g, p = trips[tid].reset_index(drop=True), pos[tid].set_index("t_trip_s").reindex(trips[tid].t_trip_s).reset_index()
        logs = {m: play(m, tid, 1, state) for m in METHODS}
        log = logs["mediedge"]
        text = lambda s: [None if pd.isna(v) or v == "" else v for v in s]                     # noqa: E731
        load = state.pivot(index="t_trip_s", columns="edge_id", values="load").loc[g.t_trip_s]
        replays.append({
            **i, "xy": [xy(x, y) for x, y in zip(p.utm_x, p.utm_y)], "tower": text(p.serving_site), "area": list(g.cur_edge),
            "next": [n if n and v <= 60 else None for n, v in zip(g.next_edge, g.next_in_s)],
            "next_in": [round(v) if n and v <= 60 else None for n, v in zip(g.next_edge, g.next_in_s)],
            "command": list(log.command), "reason": text(log.reason), "prep": text(log.prep_edge),
            "prep_state": list(log.prep_state), "ai": list(log.ai_edge), "on": [int(x) for x in log.running],
            "load": {e: [round(v * 100) for v in load[e]] for e in load},
            "others": {m: [int(x) for x in logs[m].running] for m in METHODS if m != "mediedge"}})
    meta = {"prep_s": PREP_S, "switch_s": SWITCH_S}
    (OUT / "replays.json").write_text(json.dumps({**meta, "replays": replays}, separators=(",", ":")) + "\n", encoding="utf-8")

    with Pool(a.jobs, initializer=ct.setup) as pool:
        s = pd.DataFrame([r for part in pool.imap_unordered(score_trip, list(trips), chunksize=5) for r in part])
    by = s.groupby("method")
    methods = {m: {"stop_s": round(by.stop_s.mean()[m], 1), "moves": round(by.moves.mean()[m], 2),
                   "wasted": round(by.wasted.mean()[m], 2), "only_switch": round(100 * by.only_switch.mean()[m], 1),
                   "no_stop": round(100 * by.stop_s.apply(lambda x: (x == 0).mean())[m], 1)} for m in METHODS}
    each = s.pivot_table(index="trip_id", columns="method", values="stop_s").round(1)
    rows = [{**info[t], "stop_s": each.loc[t].to_dict()} for t in sorted(info)]
    (OUT / "results.json").write_text(json.dumps({**meta, "repeats": ct.W["scfg"]["repeats"], "methods": methods, "trips": rows},
                                                 indent=None, separators=(",", ":")) + "\n", encoding="utf-8")
    print(pd.DataFrame(methods).T.to_string())
    print(pd.DataFrame([{k: v for k, v in r.items() if not isinstance(v, (list, dict))} for r in replays]).to_string())
    for f in sorted(OUT.glob("*.json")):
        print(f"[ok] {f.relative_to(ROOT)} {f.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
