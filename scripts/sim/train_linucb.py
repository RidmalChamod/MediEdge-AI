"""Train LinUCB and test it on the seeds left out (Phase 4 task 6, #107; decision 0019, src/mediedge/linucb.py).

Main case, trips, engine and scoring are those of tune_baselines.py, so the results can be compared with EXP-012.

1. All trips are played once with random choices: these examples give the scaling (per seed left out: the other seeds).
2. One seed is left out in turn. For every exploring value and 5 random orders, LinUCB learns the 750 training runs once,
   and is then played frozen on the same training runs. The exploring value with the lowest cost there (average of the
   orders) is kept. The seed left out is not used for this.
3. The frozen models play the seed left out. 0 (no exploring) is played too, as an extra check.
All of this with and without the signal as an input. --pred hmm uses the HMM's predictions and their probability instead of
the road graph's (#108); the names of the output files then end in _hmm.

Output (git-ignored): results/tuning/linucb.json (everything needed for the tables), results/scores/linucb.csv (per version
and order), results/scores/linucb_learning.png (cost while learning).

Usage (after tune_baselines.py):
  python scripts/sim/train_linucb.py --jobs 6
  python scripts/sim/train_linucb.py --jobs 6 --pred hmm
"""
import argparse
import json
import sys
import zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tune_baselines as tb  # noqa: E402
from mediedge import a3, linucb as lu, stay_scoring as ss  # noqa: E402

VERSIONS = {"with signal": (), "without signal": ("signal_db",)}
W = tb.W


def setup(pred: str = "road"):
    tb.setup(pred)
    cfg, m = lu.load_config(), W["main"]
    cost = ss.load_config()["weights"]
    context = lu.Context(W["near"], W["areas"], m["ai_ms"], m["rtt_per_area_ms"], W["ccfg"]["response_cap_ms"],
                         cfg["time_cap_s"])
    serving = pd.read_csv(tb.DATA / "a3_isd800" / "a3_serving.csv", usecols=["trip_id", "time_s", "a3_serving_cell"])
    serving = serving.set_index(["trip_id", "time_s"]).a3_serving_cell
    signal = {}
    for f in sorted((tb.DATA / "traces_isd800").glob("trace_*.csv")):
        d = pd.read_csv(f, usecols=lambda c: c in ("trip_id", "time_s", "t_trip_s") or c.startswith(a3.SINR_PREFIX))
        d = d.rename(columns=lambda c: c.removeprefix(a3.SINR_PREFIX))
        for tid, g in d.groupby("trip_id"):
            cell = pd.Series(serving.reindex(list(zip(g.trip_id, g.time_s))).to_numpy(), index=g.t_trip_s.round().astype(int))
            sinr = g.drop(columns=["trip_id", "time_s", "t_trip_s"]).set_axis(cell.index)
            signal[tid] = lu.serving_signal(sinr, cell, cfg["signal_s"])
    W.update(lcfg=cfg, cost=cost, context=context, serving=signal)


def runs(seeds) -> list[tuple[str, int]]:
    return [(tid, r) for tid, g in W["trips"].items() if g.seed.iat[0] in seeds
            for r in range(1, W["scfg"]["repeats"] + 1)]


def play(tid: str, r: int, pick):
    """(decisions, log, seconds over the limit) of one run."""
    c = lu.LinUCB(pick, W["context"], W["serving"][tid])
    log = tb.play_run(tid, W["trips"][tid], r, c)
    return c.decisions, log, tb.over_limit(log)


def run_cost(log: pd.DataFrame, over: np.ndarray) -> float:
    """The cost of a whole run: the same as total(tb.measures(log)), faster."""
    n, w = log.command.value_counts(), W["cost"]
    starts, moves = n.get("start", 0), n.get("switch", 0)
    return float(w["interruption_s"] * (~log.running.astype(bool)).sum() + w["over_limit_s"] * over.sum()
                 + w["wasted"] * (starts - moves) + w["moves"] * moves)


def total(m: pd.DataFrame) -> pd.Series:
    """The cost of every run, from its four measures."""
    return sum(W["cost"][k] * m[k] for k in ss.MEASURES)


def random_runs(seed: int) -> tuple:
    """(seed, inputs, costs) of all decisions of this seed's trips, played with random choices."""
    x, cost = [], []
    for tid, r in runs({seed}):
        rng = np.random.default_rng([W["lcfg"]["seed"], r, zlib.crc32(tid.encode())])
        d, log, over = play(tid, r, lambda o: list(o)[rng.integers(len(o))])
        x += [k.x for k in d]
        cost += list(lu.decision_costs(log, d, over, W["cost"]))
    return seed, np.array(x), np.array(cost)


def train(job):
    """Learn once over the training runs, then the frozen cost on them. job: (version, seed left out, order, explore,
    scaler)."""
    version, seed, order, explore, scaler = job
    todo = runs(set(W["seeds"]) - {seed})
    rng = np.random.default_rng([W["lcfg"]["seed"], order, seed])
    model, curve = lu.Model(scaler, W["lcfg"]["ridge"]), []
    for i in rng.permutation(len(todo)):
        d, log, over = play(*todo[i], lambda o: model.choose(o, explore))
        for k, cost in zip(d, lu.decision_costs(log, d, over, W["cost"])):
            model.learn(k.choice, k.x, cost)
        curve.append(run_cost(log, over))
    frozen = np.mean([run_cost(*play(*x, lambda o: model.choose(o, 0))[1:]) for x in todo])
    return {"version": version, "seed": seed, "order": order, "explore": explore, "training_cost": float(frozen),
            "curve": curve, "seen": model.seen, "weights": {k: v.tolist() for k, v in model.weights.items()}}


def test(job):
    """The four measures on the seed left out, frozen, and how often each choice was made."""
    fit, scaler = job
    model = lu.Model(scaler, W["lcfg"]["ridge"])
    model.weights = {k: np.array(v) for k, v in fit["weights"].items()}
    out, made = [], []
    for x in runs({fit["seed"]}):
        d, log, _ = play(*x, lambda o: model.choose(o, 0))
        out.append(tb.measures(log))
        made += [k.choice for k in d]
    return pd.concat(out).assign(version=fit["version"], order=fit["order"], explore=fit["explore"]), \
        pd.Series(made).value_counts().to_dict()


def scalers(examples: list[tuple], seeds: list[int]) -> dict:
    out = {}
    for version, leave_out in VERSIONS.items():
        for seed in seeds:
            use = [(x, c) for s, x, c in examples if s != seed]
            out[version, seed] = lu.Scaler.fit(np.vstack([x for x, _ in use]), np.concatenate([c for _, c in use]), leave_out)
    return out


def keep(fits: list[dict], values: list[float]) -> dict:
    """(version, seed left out) -> the exploring value with the lowest training cost, average of the orders. A tie: the
    smaller value."""
    t = pd.DataFrame(fits)
    t = t[t.explore.isin(values)].groupby(["version", "seed", "explore"]).training_cost.mean().round(9)
    return {k: min(g.items(), key=lambda i: (i[1], i[0][2]))[0][2] for k, g in t.groupby(level=[0, 1])}


def start_worker(seeds, pred="road"):
    setup(pred)
    W["seeds"] = seeds


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=4, help="trainings at the same time")
    ap.add_argument("--pred", choices=list(tb.PREDS), default="road", help="predictions of the road graph or of the HMM")
    a = ap.parse_args()
    end = tb.suffix(a.pred)
    setup(a.pred)
    seeds = sorted({int(g.seed.iat[0]) for g in W["trips"].values()})
    cfg = W["lcfg"]
    with Pool(a.jobs, initializer=start_worker, initargs=(seeds, a.pred)) as pool:
        scaler = scalers(pool.map(random_runs, seeds, chunksize=1), seeds)
        jobs = [(v, s, o, e, scaler[v, s]) for v in VERSIONS for s in seeds for o in range(1, cfg["orders"] + 1)
                for e in [*cfg["explore"], cfg["explore_check"]]]
        fits = []
        for f in pool.imap_unordered(train, jobs):
            fits.append(f)
            if len(fits) % 30 == 0:
                print(f"{len(fits)} of {len(jobs)} trainings", flush=True)
        fits.sort(key=lambda f: (f["version"], f["seed"], f["order"], f["explore"]))
        best = keep(fits, cfg["explore"])
        todo = [f for f in fits if f["explore"] in (best[f["version"], f["seed"]], cfg["explore_check"])]
        tested = pool.map(test, [(f, scaler[f["version"], f["seed"]]) for f in todo], chunksize=1)
    print("\nExploring value kept (seed left out: value)")
    for v in VERSIONS:
        print(f"  {v}: " + ", ".join(f"{s}: {best[v, s]:g}" for s in seeds))
    res = pd.concat([m for m, _ in tested], ignore_index=True)
    res["cost"] = total(res)
    res["check"] = res.explore == cfg["explore_check"]
    table = res.groupby(["version", "check", "order"])[[*ss.MEASURES, "cost"]].mean().reset_index()
    store = ROOT / "results" / "tuning" / f"linucb{end}.json"
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps({"fits": fits, "best": [[*k, v] for k, v in best.items()],
                                 "made": [{**{k: f[k] for k in ("version", "seed", "order", "explore")}, **n}
                                          for f, (_, n) in zip(todo, tested)]}))
    out = ROOT / "results" / "scores" / f"linucb{end}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, float_format="%.4f")
    res.to_csv(store.with_name(f"linucb_runs{end}.csv"), index=False)
    print("\nSeeds left out, per run: average of the orders (spread)")
    g = table.groupby(["version", "check"])[[*ss.MEASURES, "cost"]]
    print((g.mean().round(3).astype(str) + " (" + g.std().round(3).astype(str) + ")").to_string())
    plot(fits, best, out.with_name(f"linucb_learning{end}.png"))
    print(f"[ok] {out.relative_to(ROOT)}")


def plot(fits: list[dict], best: dict, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4))
    for v, color in zip(VERSIONS, ("#1f77b4", "#d95f02")):
        c = np.array([f["curve"] for f in fits if f["version"] == v and f["explore"] == best[v, f["seed"]]])
        c = c[:, :c.shape[1] // 50 * 50].reshape(len(c), -1, 50).mean(axis=(0, 2))
        ax.plot(np.arange(len(c)) * 50 + 25, c, marker="o", color=color, label=f"LinUCB {v}")
    ax.set(xlabel="Training runs seen", ylabel="Cost per run (average of 50 runs)", ylim=(0, None),
           title="Cost while LinUCB learns (exploring included)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    main()
