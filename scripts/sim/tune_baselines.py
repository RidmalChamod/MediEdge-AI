"""Tune the weights of B5 and B6 and score all simple methods (Phase 4 task 5, #106; decisions 0017 and 0019).

Main case only (configs/choosers.json, main_case), with the Phase 5 engine, without its 100 ms rule and without server
failures. The same rules are used for LinUCB (#107). --pred hmm uses the HMM's predictions instead of the road graph's (#108):
then only b6r is tuned, and the names of the output files end in _hmm.

1. Every candidate of configs/choosers.json is played on all trips and repeats. b6r = B6 with the response time instead
   of the load.
2. One seed is left out in turn. The weights with the lowest cost (0019: 10 / 3 / 1 / 0.5) on the other seeds are used
   for the trips of the seed left out. A tie: the smaller weights.
3. If a chosen weight is the largest of its list, one more value (twice as large) is tried, once. Weights start at 0,
   so there is nothing to add below.
4. The trips of the seeds left out, together, are scored with src/mediedge/stay_scoring.py, next to always, never and skip.

Output (git-ignored): results/tuning/candidates.csv (four measures per candidate, trip and repeat; used again when the
script is started again, unless the code, the values or the predictions have changed), results/tuning/weights.csv, results/runs/<method>-tuned_engine-wait-nolimit_*.csv,
results/scores/simple_methods.csv.

Usage (800 m; needs results/predictions/road_next_isd800_a3.csv or hmm_isd800_a3.csv, data.md section 12):
  python scripts/sim/tune_baselines.py --jobs 5
  python scripts/sim/tune_baselines.py --jobs 5 --pred hmm
"""
import argparse
import hashlib
import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mediedge import choosers as ch, edge_servers as es, engine as en, preparation as pr  # noqa: E402
from mediedge import runner, safety, stay_scoring as ss, trigger  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, truth_table  # noqa: E402
from run_trips import DATA, signals  # noqa: E402

LISTS = {"b5": ("b5_load_db",), "b6": ("b6_move", "b6_route", "b6_signal")}
LISTS["b6r"] = LISTS["b6"]
FIXED = ("always", "never", "skip")
PREDS = {k: ROOT / "results" / "predictions" / f"{n}_isd800_a3.csv" for k, n in (("road", "road_next"), ("hmm", "hmm"))}
TUNED = {"road": ("b5", "b6", "b6r"), "hmm": ("b6r",)}
CODE = ("choosers", "edge_servers", "engine", "patient_history", "preparation", "runner", "safety", "stay_scoring", "trigger")
VALUES = ("choosers", "edge_servers", "preparation", "runner", "safety", "stay_scoring", "trigger")
W = {}                                                    # what every worker keeps


def suffix(pred: str) -> str:
    """End of the output file names."""
    return "" if pred == "road" else f"_{pred}"


def setup(pred: str = "road"):
    """Load everything once per worker. pred: whose predictions (PREDS)."""
    ccfg, scfg, rcfg = ch.load_config(), es.load_config(), runner.load_config()
    main = ccfg["main_case"]
    edge_map = load_edge_map(DATA / "edge_groups_isd800.csv")
    towers = pd.read_csv(DATA / "towers_uniform_isd800.csv")
    truth = truth_table(*load_labels(DATA / "site_labels_isd800_a3.csv"), edge_map=edge_map)
    rows = runner.trip_rows(pd.read_csv(PREDS[pred]), truth, edge_map)
    trips = {k: g for k, g in rows.groupby("trip_id", sort=False)}
    near = es.neighbours(towers, edge_map, scfg["neighbour_m"])
    areas = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict()
    checks = {**safety.load_config(), "limit_rule": False}
    plan = {"areas": areas, "near": near, "limit_ms": scfg["limit_ms"], "trigger": trigger.load_config(),
            "preparation": pr.load_config(), "safety": checks}
    W.update(ccfg=ccfg, scfg=scfg, main=main, trips=trips, near=near, areas=areas, plan=plan,
             heard=signals(DATA / "traces_isd800", towers, edge_map),
             rules=runner.Rules(prep_s=main["prep_s"], switch_s=main["switch_s"], case=main["case"],
                                cancel_after_s=rcfg["cancel_after_s"], full_after_s=rcfg["full_after_s"]))


def chooser(method: str, weights: tuple):
    c, m = W["ccfg"], W["main"]
    if method == "b5":
        return ch.SignalLoad(*weights, c["min_sinr_db"])
    if method in ("b6", "b6r"):
        response = (m["ai_ms"], m["rtt_per_area_ms"], c["response_cap_ms"]) if method == "b6r" else None
        return ch.FixedMix(*weights, W["near"], W["areas"], response)
    return {"always": runner.always_move, "never": ch.never_move,
            "skip": ch.SkipShort(m["prep_s"], c["margin_s"], c["floor_s"])}[method]


def play_run(tid: str, g: pd.DataFrame, r: int, choose, at_once: bool = False) -> pd.DataFrame:
    """The runner's log of one trip and repeat, in the main case. choose: a new chooser."""
    states = W.setdefault("states", {})                   # the loads of a run are always the same: made once per worker
    if (tid, r) not in states:
        states[tid, r] = es.server_state(tid, r, int(g.t_trip_s.max()) + 1, list(W["near"]), W["scfg"])
    state = states[tid, r]
    engine = en.Engine(tid, r, g.cur_edge.iat[0], W["rules"], en.Setup(**W["plan"], at_once=at_once))
    log = runner.play(g, choose, W["rules"], state, W["scfg"]["load_max"], W["heard"].get(tid), engine)
    log.insert(1, "repeat", r)
    log.insert(2, "seed", g.seed.iat[0])
    return log


def play(method: str, weights: tuple, seeds=None) -> pd.DataFrame:
    """The runner's log of all trips (of these seeds) and repeats."""
    logs = []
    for tid, g in W["trips"].items():
        if seeds is not None and g.seed.iat[0] not in seeds:
            continue
        if method == "b5":
            g = g.assign(next_edge=None, next_in_s=np.inf, prob=0.0)
        for r in range(1, W["scfg"]["repeats"] + 1):
            logs.append(play_run(tid, g, r, chooser(method, weights), method == "b5"))  # b5 has no time to wait for
    return pd.concat(logs, ignore_index=True)


def over_limit(log: pd.DataFrame) -> np.ndarray:
    """Per row: the AI runs and its average response time is over the limit, in the main case."""
    m = W["main"]
    ms = es.response_ms(m["ai_ms"], log.load, ss.extra_areas(log, W["areas"]) * m["rtt_per_area_ms"])
    return (log.running.astype(bool) & (ms > W["scfg"]["limit_ms"])).to_numpy()


def measures(log: pd.DataFrame) -> pd.DataFrame:
    """The four measures of 0019 per trip and repeat, in the main case. The same as stay_scoring.score()."""
    d = log[["trip_id", "repeat", "seed"]].assign(
        interruption_s=~log.running.astype(bool), over_limit_s=over_limit(log),
        starts=log.command == "start", moves=log.command == "switch")
    out = d.groupby(["trip_id", "repeat", "seed"], sort=False).sum().reset_index()
    out["wasted"] = out.starts - out.moves
    return out[["trip_id", "repeat", "seed", *ss.MEASURES]]


def candidate(job):
    method, weights = job
    return measures(play(method, weights)).assign(method=method, weights=name(weights))


def held_out(job):
    method, weights, seeds = job
    return play(method, weights, seeds)


def name(weights) -> str:
    return "-".join(f"{w:g}" for w in weights)


def values(text: str) -> tuple:
    return tuple(float(x) for x in text.split("-")) if text else ()


def choose(table: pd.DataFrame, cost: dict) -> pd.DataFrame:
    """One row per method and seed left out: the weights with the lowest cost per run on the other seeds."""
    t = table.assign(cost=sum(cost[m] * table[m] for m in ss.MEASURES))
    rows = []
    for method, g in t.groupby("method", sort=False):
        for seed in sorted(g.seed.unique()):
            c = g[g.seed != seed].groupby("weights").cost.mean().round(9)
            best = min(c.index, key=lambda w: (c[w], values(w)))
            rows.append((method, seed, best, c[best]))
    return pd.DataFrame(rows, columns=["method", "seed_left_out", "weights", "training_cost"])


def longer(lists: tuple, best: pd.Series) -> tuple:
    """Every list whose largest value was chosen gets one more value, twice as large."""
    chosen = [values(w) for w in best]
    return tuple([*v, 2 * v[-1]] if any(c[i] == v[-1] for c in chosen) else list(v) for i, v in enumerate(lists))


def fingerprint(pred: str) -> str:
    """Changes when the code, the values or the predictions behind the candidates change (line ends do not count)."""
    files = [ROOT / "src" / "mediedge" / f"{n}.py" for n in CODE] + [ROOT / "configs" / f"{n}.json" for n in VALUES]
    h = hashlib.sha256()
    for f in (*files, PREDS[pred]):
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=4, help="candidates played at the same time")
    ap.add_argument("--pred", choices=list(PREDS), default="road", help="predictions of the road graph or of the HMM")
    ap.add_argument("--fresh", action="store_true", help="play every candidate again")
    a = ap.parse_args()
    cost, ccfg = ss.load_config()["weights"], ch.load_config()
    if not PREDS[a.pred].is_file():
        sys.exit(f"[stop] {PREDS[a.pred]} not found: see data.md section 12")
    end = suffix(a.pred)
    store = ROOT / "results" / "tuning" / f"candidates{end}.csv"
    store.parent.mkdir(parents=True, exist_ok=True)
    mark = store.with_name(f"fingerprint{end}.txt")
    done = pd.DataFrame()
    if store.is_file() and not a.fresh and mark.is_file() and mark.read_text() == fingerprint(a.pred):
        done = pd.read_csv(store, dtype={"weights": str}, keep_default_na=False)
        print(f"[note] {store.relative_to(ROOT)} is used again: nothing has changed")
    mark.write_text(fingerprint(a.pred))
    if not len(done):
        store.unlink(missing_ok=True)
    with Pool(a.jobs, initializer=setup, initargs=(a.pred,)) as pool:
        def played(grids: dict) -> pd.DataFrame:
            nonlocal done
            jobs = [(m, w) for m, lists in grids.items() for w in itertools.product(*lists)]
            old = set(zip(done.method, done.weights)) if len(done) else set()
            for d in pool.imap_unordered(candidate, [j for j in jobs if (j[0], name(j[1])) not in old]):
                done = pd.concat([done, d], ignore_index=True)
                done.to_csv(store, index=False)
            keep = pd.MultiIndex.from_tuples([(m, name(w)) for m, w in jobs])
            return done[pd.MultiIndex.from_frame(done[["method", "weights"]]).isin(keep)]

        grids = {m: tuple(ccfg[k] for k in LISTS[m]) for m in TUNED[a.pred]}
        best = choose(played(grids), cost)
        wider = {m: longer(v, best[best.method == m].weights) for m, v in grids.items()}
        for m in grids:
            if any(len(x) != len(y) for x, y in zip(wider[m], grids[m])):
                print(f"[note] {m}: the largest value was chosen, tried with one more: {wider[m]}")
        best = choose(played(wider), cost)
        for m in grids:
            again = longer(wider[m], best[best.method == m].weights)
            if any(len(x) != len(y) and len(y) != len(z) for x, y, z in zip(again, wider[m], grids[m])):
                print(f"[note] {m}: the added value was chosen too: the best weight may be larger still")
        best.to_csv(store.with_name(f"weights{end}.csv"), index=False, float_format="%.4f")
        print("\nWeights chosen without the seed left out:\n" + best.to_string(index=False))

        setup(a.pred)
        m = W["main"]
        jobs = [(k, (), None) for k in FIXED] + [(r.method, values(r.weights), {r.seed_left_out}) for r in best.itertuples()]
        logs = {}
        for job, log in zip(jobs, pool.map(held_out, jobs, chunksize=1)):
            logs.setdefault(job[0], []).append(log)
    rows, runs = [], ROOT / "results" / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    for method, parts in logs.items():
        log = pd.concat(parts, ignore_index=True)
        assert log.groupby(["trip_id", "repeat"]).ngroups == len(W["trips"]) * W["scfg"]["repeats"]
        tuned = "" if method in FIXED else "-tuned"
        start = "once" if method == "b5" else "wait"
        log.to_csv(runs / f"{method}{tuned}{end.replace('_', '-')}_engine-{start}-nolimit_{m['case']}_p{m['prep_s']}_s{m['switch_s']}.csv",
                   index=False, float_format="%.4f")
        t = ss.score(log, W["areas"], m["switch_s"], [m["ai_ms"]], [m["rtt_per_area_ms"]], W["scfg"]["limit_ms"])
        rows.append({"method": method, **t.iloc[0].to_dict(), "cost": ss.cost(t.iloc[0], cost)})
    out = ROOT / "results" / "scores" / f"simple_methods{end}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows).drop(columns="group")
    table.to_csv(out, index=False, float_format="%.4f")
    print(f"\nSeeds left out, per run ({m}):")
    print(table[["method", "runs", *ss.MEASURES, "over_limit_share", "p95_ms", "cost"]].round(3).to_string(index=False))
    print(f"[ok] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
