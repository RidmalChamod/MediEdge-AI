"""Compare starting a preparation at once with waiting (Phase 5 task 7, #116; decisions 0019 and 0020).

Two methods choose the server: always move, and B6 with the response time (the best method of EXP-012, with the weights
all six folds chose there). For each, the Phase 5 engine starts at once, or waits (0020). Same trips, loads and failures.

Plays (plans()):
  main    every preparation time x no failure / the current server fails / the target server fails; the AI keeps running
  stops   every preparation time, the AI stops when the new server is not ready (second case of 0019), no failure
  checks  one value changed from the main case, without and with a failure of the current server: switch time, spread of
          the preparation time, cancel time, 100 ms rule on
The 100 ms rule is off except in its own check, as in EXP-012. Every play is scored for all AI speeds and delays per
area. B6 always decides with the AI speed and delay of the main case.

Output (git-ignored): results/scores/timing_runs.csv (one row per play, trip and repeat), timing.csv (averages per run)
and timing_diff.csv (wait - at once, paired bootstrap over trips).

Usage (800 m; needs results/predictions/road_next_isd800_a3.csv, data.md section 12):
  python scripts/sim/compare_timing.py --jobs 3              # about 30 minutes
  python scripts/sim/compare_timing.py --report              # only the tables, from timing_runs.csv
"""
import argparse
import sys
from multiprocessing import Pool
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import choosers as ch, edge_servers as es, engine as en, preparation as pr  # noqa: E402
from mediedge import runner, safety, stay_scoring as ss, trigger  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, truth_table  # noqa: E402

DATA = ROOT / "data" / "processed"
PRED = ROOT / "results" / "predictions" / "road_next_isd800_a3.csv"
OUT = ROOT / "results" / "scores"
B6R = (0.05, 0, 0)                                        # move, route, signal: chosen on all six folds (EXP-012)
SWITCH_S, SPREAD, CANCEL_S = (0, 2), 0.2, (1, 3, 10)      # the checks of 0019 and 0020, next to the main values
EXTRA = ["idle_ready_s", "history_lost", "rejected"]
W = {}                                                    # what every worker keeps


class Plan(NamedTuple):
    method: str
    start: str                                            # once / wait
    failure: str = "none"
    case: str = "runs"
    prep_s: int = 20
    switch_s: int = 1
    spread: float = 0.0
    cancel_s: int = 5
    limit_rule: bool = False


def plans(prep_times, main: dict) -> list[Plan]:
    """Every play once. main: main_case of configs/choosers.json."""
    out = []
    for method in ("always", "b6r"):
        for start in ("once", "wait"):
            p = Plan(method, start, case=main["case"], prep_s=main["prep_s"], switch_s=main["switch_s"])
            out += [p._replace(prep_s=t, failure=f) for t in prep_times for f in ("none", *safety.FAILURES)]
            out += [p._replace(prep_s=t, case="stops") for t in prep_times]
            for f in ("none", "current"):
                q = p._replace(failure=f)
                out += [q._replace(switch_s=s) for s in SWITCH_S] + [q._replace(cancel_s=s) for s in CANCEL_S]
                out += [q._replace(spread=SPREAD), q._replace(limit_rule=True)]
    return list(dict.fromkeys(out))


def over_name(ai_ms: float, area_ms: float) -> str:
    return f"over_{ai_ms:g}_{area_ms:g}"


def setup():
    """Load everything once per worker."""
    ccfg, scfg = ch.load_config(), es.load_config()
    edge_map = load_edge_map(DATA / "edge_groups_isd800.csv")
    truth = truth_table(*load_labels(DATA / "site_labels_isd800_a3.csv"), edge_map=edge_map)
    rows = runner.trip_rows(pd.read_csv(PRED), truth, edge_map)
    near = es.neighbours(pd.read_csv(DATA / "towers_uniform_isd800.csv"), edge_map, scfg["neighbour_m"])
    W.update(ccfg=ccfg, scfg=scfg, rcfg=runner.load_config(), tcfg=trigger.load_config(), pcfg=pr.load_config(),
             sfcfg=safety.load_config(), trips={k: g for k, g in rows.groupby("trip_id", sort=False)}, near=near,
             areas=es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict())
    W["plans"] = plans(W["rcfg"]["prep_time_s"], ccfg["main_case"])


def chooser(method: str):
    """A new one for every trip: B6 has a memory."""
    if method == "always":
        return runner.always_move
    m = W["ccfg"]["main_case"]
    return ch.FixedMix(*B6R, W["near"], W["areas"], (m["ai_ms"], m["rtt_per_area_ms"], W["ccfg"]["response_cap_ms"]))


def play_log(p: Plan, tid: str, r: int, states: dict) -> pd.DataFrame:
    """The runner's log of one play. states: failure -> server state."""
    rules = runner.Rules(prep_s=p.prep_s, switch_s=p.switch_s, case=p.case, cancel_after_s=p.cancel_s,
                         full_after_s=W["rcfg"]["full_after_s"])
    plan = en.Setup(W["near"], W["areas"], W["scfg"]["limit_ms"], {**W["tcfg"], "prep_spread": p.spread}, W["pcfg"],
                    {**W["sfcfg"], "limit_rule": p.limit_rule}, at_once=p.start == "once")
    g = W["trips"][tid]
    engine = en.Engine(tid, r, g.cur_edge.iat[0], rules, plan)
    return runner.play(g, chooser(p.method), rules, states[p.failure], W["scfg"]["load_max"], None, engine)


def count(log: pd.DataFrame) -> dict:
    """The measures of 0019 of one play (as stay_scoring.score), over the limit for every AI speed and delay."""
    on, hops = log.running.to_numpy(dtype=bool), ss.extra_areas(log, W["areas"])
    t, x = runner.totals(log), en.totals(log)
    over = {over_name(a, d): int((on & (es.response_ms(a, log.load.to_numpy(), hops * d) > W["scfg"]["limit_ms"])).sum())
            for a in W["scfg"]["ai_ms"] for d in W["scfg"]["rtt_per_area_ms"]}
    return {"interruption_s": t["interruption_s"], "wasted": t["wasted"], "moves": t["moves"],
            **{k: x[k] for k in EXTRA}, **over}


def play_trip(tid: str) -> pd.DataFrame:
    """Every plan on one trip, all repeats. One trip at a time, so little memory is needed."""
    g, rows = W["trips"][tid], []
    for r in range(1, W["scfg"]["repeats"] + 1):
        state = es.server_state(tid, r, int(g.t_trip_s.max()) + 1, list(W["near"]), W["scfg"])
        states = {"none": state}
        for f in safety.FAILURES:
            failure = safety.draw_failure(g, r, f, W["scfg"]["seed"])
            states[f] = safety.with_failure(state, *failure) if failure else state
        rows += [{**p._asdict(), "trip_id": tid, "repeat": r, **count(play_log(p, tid, r, states))} for p in W["plans"]]
    return pd.DataFrame(rows)


def add_cost(t: pd.DataFrame, main: dict, cfg: dict) -> pd.DataFrame:
    """over_limit_s, cost and cost_check in the main case of 0019."""
    t = t.assign(over_limit_s=t[over_name(main["ai_ms"], main["rtt_per_area_ms"])])
    return t.assign(cost=sum(w * t[m] for m, w in cfg["weights"].items()),
                    cost_check=sum(w * t[m] for m, w in cfg["weights_check"].items()))


def differences(t: pd.DataFrame, columns, draws: int = 5000, seed: int = 2026) -> pd.DataFrame:
    """Wait - at once for every other setting: average per run and 95 % interval, paired bootstrap over whole trips."""
    keys = [k for k in Plan._fields if k != "start"]
    trip = t.groupby([*keys, "start", "trip_id"])[list(columns)].mean()
    d = (trip.xs("wait", level="start") - trip.xs("once", level="start")).reset_index()
    n = d.trip_id.nunique()
    pick = np.random.default_rng(seed).integers(n, size=(draws, n))
    rows = []
    for key, g in d.groupby(keys, sort=False):
        row = dict(zip(keys, key))
        for c in columns:
            x = g[c].to_numpy(dtype=float)
            low, high = np.percentile(x[pick].mean(axis=1), [2.5, 97.5])
            row.update({c: x.mean(), f"{c}_low": low, f"{c}_high": high})
        rows.append(row)
    return pd.DataFrame(rows)


def report(t: pd.DataFrame):
    t = add_cost(t, ch.load_config()["main_case"], ss.load_config())
    over = [c for c in t.columns if c.startswith("over_") and c != "over_limit_s"]
    show = [*ss.MEASURES, *EXTRA, "cost", "cost_check"]
    mean = t.groupby(list(Plan._fields), sort=False)[show + over].mean().reset_index()
    diff = differences(t, ["interruption_s", "over_limit_s", "wasted", "moves", "idle_ready_s", "cost", "cost_check", *over])
    mean.to_csv(OUT / "timing.csv", index=False, float_format="%.4f")
    diff.to_csv(OUT / "timing_diff.csv", index=False, float_format="%.4f")
    print(f"{t.trip_id.nunique()} trips x {t['repeat'].nunique()} repeats, per run:")
    print(mean[[*Plan._fields, *show]].round(2).to_string(index=False))
    print("\nWait - at once (95 % interval):")
    print(diff[[c for c in diff.columns if not c.startswith("over_") or c.startswith("over_limit_s")]].round(2)
          .to_string(index=False))
    print(f"[ok] timing.csv and timing_diff.csv in {OUT.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=3, help="trips played at the same time")
    ap.add_argument("--trips", type=int, help="only the first trips, to try the script (saves nothing)")
    ap.add_argument("--report", action="store_true", help="do not play again, only make the tables")
    a = ap.parse_args()
    store = OUT / "timing_runs.csv"
    OUT.mkdir(parents=True, exist_ok=True)
    if not a.report:
        if not PRED.is_file():
            sys.exit(f"[stop] {PRED} not found: see data.md section 12")
        ids = list(dict.fromkeys(pd.read_csv(PRED, usecols=["trip_id"]).trip_id))[:a.trips]
        parts = []
        with Pool(a.jobs, initializer=setup) as pool:
            for i, d in enumerate(pool.imap_unordered(play_trip, ids), 1):
                parts.append(d)
                if i % 20 == 0:
                    print(f"{i} of {len(ids)} trips", flush=True)
        t = pd.concat(parts, ignore_index=True).sort_values(["trip_id", "repeat"], kind="stable")
        if a.trips:
            print(t.groupby(list(Plan._fields), sort=False)[["interruption_s", "moves"]].mean().round(2).to_string())
            return
        t.to_csv(store, index=False)
    report(pd.read_csv(store))


if __name__ == "__main__":
    main()
