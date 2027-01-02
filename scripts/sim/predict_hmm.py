"""HMM next-site predictions, holding out whole seeds (Phase 3 task 3, #76).

For each seed: learn the road -> site map and the transitions between sites from the other seeds (and with
--holdout-speeds the road speeds too, as predict_road_graph.py; without it data/processed/road_speeds.csv), pick beta and
road_ratio (configs/hmm.json candidates) by the f1 of used preparations and prepared migrations on the other seeds
(as B3 in predict_baselines.py), then predict every second of the held-out trips (src/mediedge/hmm.py). The current
site comes from the same handover source as the labels (A3, data.md §11).

The HMM predicts sites only. The scoring tool looks up the edge server of the predicted site in the fixed map, as for
the baselines (choosing the edge server is LinUCB's job, Phase 4).

Also writes the checks of what the HMM adds beyond the road graph (EXP-007):
  1. hmm_no_road:          the HMM without the road graph (beta tuned alone, time from the signal trend only);
                           compare with B1-B3.
  2. hmm_wrong_road and    the road graph given a wrong next site on purpose on a share of the stays in a site
     road_next_wrong_road: (configs/hmm.json wrong_road_share); the HMM keeps the values tuned on correct roads.
                           road_next = the road graph's next site from the same route features (B4 rebuilt here),
                           so the two compare like for like.
  3. calibration:          per probability bin, how often the predicted site is right (printed, and saved).

Output (git-ignored), in the scoring tool's format: results/predictions/<name><tag>_a3.csv
    trip_id, t_trip_s, pred_site, pred_in_s [, prob, tier, test_seed, beta, road_ratio]
hmm and road_next also have the Phase 4 columns (#77, #88; data.md §11): pred_next_edge, pred_next_edge_in_s,
stay_s, stay_open, after_edge, and for the HMM pred_edge_prob, pred_same_edge_prob. They are forecasts from what is
known at that second; check them with scripts/sim/check_stay_forecast.py against the real stays (data.md §13).
and results/hmm<tag>_calibration.csv.

Usage:
  python scripts/sim/predict_hmm.py                                    # 1732 m
  python scripts/sim/predict_hmm.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 \
      --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv \
      --edge-map data/processed/edge_groups_isd800.csv --tag _isd800 --holdout-speeds
then
  python scripts/sim/score_baselines.py --tag _isd800 --labels data/processed/site_labels_isd800_a3.csv \
      --edge-map data/processed/edge_groups_isd800.csv --pred results/predictions/hmm_isd800_a3.csv ...

Other test trips (--test-traces, --test-a3, --test-labels; #111): learn everything (road speeds, road -> site map,
transitions, beta and road_ratio) on all trips of --traces, then predict the trips of --test-traces. Writes hmm and
road_next only. With --told, the hospital-change trips are also predicted with a road graph that knows the new hospital
from the second the ambulance leaves the route to Gate 1 (hmm_told, road_next_told); without it the road graph always
leads to Gate 1 (never told). Detours are never told: the road graph finds the shortest way to Gate 1 from wherever the
ambulance is.
  python scripts/sim/predict_hmm.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 \
      --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv \
      --edge-map data/processed/edge_groups_isd800.csv --holdout-speeds --tag _isd800_offroute --told \
      --test-traces data/processed/traces_isd800_offroute --test-a3 data/processed/a3_isd800_offroute \
      --test-labels data/processed/site_labels_isd800_offroute_a3.csv
"""
import argparse
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
sys.path.insert(0, str(ROOT / "scripts" / "sumo"))
import make_road_speeds  # noqa: E402
from make_road_cells import fit  # noqa: E402
from mediedge import a3, hmm  # noqa: E402
from mediedge.preparations import f1, preparations  # noqa: E402
from mediedge.road_graph import RoadGraph  # noqa: E402
from mediedge.scoring import edge_of, load_edge_map, load_labels, prepare, seed_folds, truth_table  # noqa: E402
from predict_road_graph import A3_DIR, use_a3  # noqa: E402

OUT_DIR = ROOT / "results" / "predictions"
NO_ROAD = "no road"
CHANGE_KIND = "hospital_change"           # trip ids of the hospital-change trips start with this (#111)


def load_folder(g0: RoadGraph, traces: Path, a3_dir: Path) -> pd.DataFrame:
    """All trace rows of one folder with the road position and A3's serving cell."""
    files = sorted(traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {traces}")
    pos = make_road_speeds.load(g0, traces)[["edge", "pos_m"]]   # reads the same files in the same order
    return use_a3(pd.concat([pd.read_csv(f) for f in files], ignore_index=True).join(pos), a3_dir)


def told_rows(g0: RoadGraph, df: pd.DataFrame) -> np.ndarray:
    """Rows of the hospital-change trips from the second the ambulance leaves the route to Gate 1 (the first normal
    road not on the shortest route from its first road, as planned_routes.csv of make_detour_trips.py)."""
    told = np.zeros(len(df), dtype=bool)
    for tid, tr in df[df.trip_id.str.startswith(CHANGE_KIND)].groupby("trip_id", sort=False):
        planned = set(g0.route(tr.edge.iat[0])[0])
        off = ~tr.road_id.str.startswith(":") & ~tr.edge.isin(planned)
        if off.any():
            told[tr.index[np.argmax(off.to_numpy())]:tr.index[-1] + 1] = True
    return told


def road_features(g: RoadGraph, df: pd.DataFrame, site_idx: dict, site_edge: np.ndarray, lookahead: float,
                  stay_lookahead: float, min_stay: float = 0.0):
    """Per row: first time each site appears on the route ahead and the next site that differs from the current one
    (-1 = none), both within `lookahead` (the HMM's inputs); and, within `stay_lookahead`, the edge server areas on
    the route [(edge, entry s)] and the time of the last road shown (for stay_s and after_edge)."""
    times, nxt, runs, end = [], [], [], []
    for e, pos, cs in zip(df.edge, df.pos_m, df.cur_site):
        st, seq = {}, []
        ns = -1
        for road, t in g.ahead(e, pos, max(lookahead, stay_lookahead)):
            s = site_idx.get(g.cell_of(road)["site_id"])
            if s is None:
                continue
            seq.append((s, t))
            if t <= lookahead:
                st.setdefault(s, t)
                if ns < 0 and s != cs:
                    ns = s
        times.append(st), nxt.append(ns)
        runs.append(hmm.edge_runs(seq, site_edge, min_stay)), end.append(seq[-1][1] if seq else 0.0)
    return times, np.array(nxt), runs, np.array(end)


def edge_columns(tr: dict, nxt_edge: np.ndarray, runs: list, end: np.ndarray, site_edge: np.ndarray,
                 edges: list) -> dict:
    """For each second: when the given next edge server starts, the stay there and the server after it (route
    ahead); time from the signal trend of its sites when it is not on the route."""
    names = np.array(edges + [None], dtype=object)
    cur_e = site_edge[tr["cur"]]
    trend_e = np.full((len(nxt_edge), len(edges)), np.nan)
    for k in range(len(edges)):
        cols = np.flatnonzero(site_edge == k)
        if len(cols):
            with np.errstate(all="ignore"):
                v = np.nanmin(np.where(np.isnan(tr["trend"][:, cols]), np.inf, tr["trend"][:, cols]), axis=1)
            trend_e[:, k] = np.where(np.isfinite(v), v, np.nan)
    f = [hmm.stay_forecast(r, c, k, x) if k >= 0 else (np.nan, np.nan, -1, False)
         for r, c, k, x in zip(runs, cur_e, nxt_edge, end)]
    in_s = np.array([x[0] for x in f])
    rows = np.arange(len(nxt_edge))
    in_s = np.where(np.isnan(in_s) & (nxt_edge >= 0), trend_e[rows, np.maximum(nxt_edge, 0)], in_s)
    return {"pred_next_edge": names[np.where(nxt_edge >= 0, nxt_edge, len(edges))], "pred_next_edge_in_s": in_s,
            "stay_s": np.array([x[1] for x in f]), "stay_open": np.array([x[3] for x in f]),
            "after_edge": names[np.array([x[2] if x[2] >= 0 else len(edges) for x in f])]}


def run_hmm(trips: dict, ids, A: np.ndarray, p: hmm.Params, road: dict, keep_belief: bool = False) -> dict:
    """Filter the given trips; road: trip -> (road_next, road_times) or NO_ROAD. Returns
    {trip: (best, prob, in_s[, belief])}."""
    out = {}
    for tid in ids:
        tr = trips[tid]
        if road is NO_ROAD:
            nxt, times = np.full(len(tr["t"]), -1), [{}] * len(tr["t"])
        else:
            nxt, times = road[tid]
        r = hmm.filter_trip(tr["cur"], tr["sig"], nxt, A, p, keep_belief=keep_belief)
        out[tid] = (r[0], r[1], hmm.predict_time(r[0], times, tr["trend"]), *r[2:])
    return out


def hmm_frame(trips: dict, res: dict, sites: list, cfg: dict, phase4: dict | None = None) -> pd.DataFrame:
    """The HMM's predictions; with phase4 (route runs per trip, site_edge, edges) also the Phase 4 columns: the
    next edge server from the site belief (pred_edge_prob, #88) and the stay there (stay_s, after_edge, #77)."""
    names = np.array(sites, dtype=object)
    parts = []
    for tid, (best, prob, in_s, *belief) in res.items():
        d = {"trip_id": tid, "t_trip_s": trips[tid]["t"],
             "pred_site": np.where(best >= 0, names[np.maximum(best, 0)], None),
             "pred_in_s": in_s, "prob": prob, "tier": hmm.tier(prob, cfg["prepare_p"], cfg["standby_p"])}
        if phase4 is not None:
            se, edges = phase4["site_edge"], phase4["edges"]
            nxt_e, e_prob, same = hmm.edge_forecast(belief[0], trips[tid]["cur"], se, len(edges))
            runs, end = phase4["runs"][tid]
            d.update(edge_columns(trips[tid], nxt_e, runs, end, se, edges), pred_edge_prob=e_prob,
                     pred_same_edge_prob=same)
        parts.append(pd.DataFrame(d))
    return pd.concat(parts, ignore_index=True)


def road_frame(trips: dict, road: dict, ids, sites: list, phase4: dict | None = None) -> pd.DataFrame:
    """The road graph alone: its next site and the time to it (B4 from the same route features); with phase4 also
    its next edge server on the route, the stay there and the server after it (no probability)."""
    names = np.array(sites, dtype=object)
    parts = []
    for tid in ids:
        nxt, times = road[tid]
        d = {"trip_id": tid, "t_trip_s": trips[tid]["t"],
             "pred_site": np.where(nxt >= 0, names[np.maximum(nxt, 0)], None),
             "pred_in_s": [tm.get(k, np.nan) if k >= 0 else np.nan for k, tm in zip(nxt, times)]}
        if phase4 is not None:
            se = phase4["site_edge"]
            runs, end = phase4["runs"][tid]
            cur_e = se[trips[tid]["cur"]]
            nxt_e = np.array([next((e for e, _ in r if e != c), -1) for r, c in zip(runs, cur_e)])
            d.update(edge_columns(trips[tid], nxt_e, runs, end, se, phase4["edges"]))
        parts.append(pd.DataFrame(d))
    return pd.concat(parts, ignore_index=True)


def tune(trips, ids, A, grid, cfg, road, truth, edge_map, sites):
    """The (beta, road_ratio) with the best f1 of 0017 preparations on the given (training) trips."""
    score = {}
    for beta, ratio in grid:
        prm = hmm.Params(beta=beta, road_ratio=ratio, eps=cfg["eps"], alpha=cfg["alpha"])
        pr = hmm_frame(trips, run_hmm(trips, ids, A, prm, road), sites, cfg)
        score[beta, ratio] = f1(*preparations(prepare(pr, truth, edge_map)))
    best = max(grid, key=lambda k: (round(score[k], 6), -k[0], k[1]))
    return best, score


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--traces", type=Path, default=a3.TRACES_DIR, help="folder of trace_*.csv")
    p.add_argument("--a3", type=Path, default=A3_DIR, help="folder with a3_serving.csv")
    p.add_argument("--towers", type=Path, default=a3.CELLS_FILE, help="tower file: cell_id, site_id")
    p.add_argument("--labels", type=Path, default=ROOT / "data" / "processed" / "site_labels_a3.csv")
    p.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id: edge servers (default: one per site)")
    p.add_argument("--config", type=Path, default=hmm.CONFIG_FILE)
    p.add_argument("--a3-config", type=Path, default=a3.CONFIG_FILE)
    p.add_argument("--tag", default="", help="layout suffix of the output files, e.g. _isd800")
    p.add_argument("--holdout-speeds", action="store_true", help="learn the road speeds on the training seeds only")
    p.add_argument("--test-traces", type=Path, help="other test trips: learn on all of --traces, predict these")
    p.add_argument("--test-a3", type=Path, help="A3 folder of --test-traces")
    p.add_argument("--test-labels", type=Path, help="site labels of --test-traces")
    p.add_argument("--told", action="store_true", help="with --test-traces: also hmm_told and road_next_told")
    a = p.parse_args()

    other = a.test_traces is not None
    if other and not (a.test_a3 and a.test_labels and a.test_labels.is_file()):
        sys.exit("[stop] --test-traces needs --test-a3 and --test-labels")
    if a.told and not other:
        sys.exit("[stop] --told needs --test-traces")
    if not a.labels.is_file():
        sys.exit(f"[stop] need {a.labels}")
    cfg, a3_cfg = hmm.load_config(a.config), a3.load_config(a.a3_config)

    # traces with road position and A3's serving cell; with --test-traces both folders
    g0 = RoadGraph(cells_file=None)
    df = load_folder(g0, a.traces, a.a3)
    if other:
        df = pd.concat([df, load_folder(g0, a.test_traces, a.test_a3)], ignore_index=True)
    df = df.copy()                                        # one block: many cell columns
    cells = a3.load_cells(a.towers)
    cols = a3.cell_columns(df, cells)
    cell_names = [c[len(a3.SINR_PREFIX):] for c in cols]

    edge_map = load_edge_map(a.edge_map)
    sites = sorted(set(cells.values()))
    site_idx = {s: i for i, s in enumerate(sites)}
    edges = sorted({edge_of(s, edge_map) for s in sites})
    site_edge = np.array([edges.index(edge_of(s, edge_map)) for s in sites])
    cell_site = np.array([site_idx[cells[c]] for c in cell_names])
    cur_site = df.serving_site.map(site_idx)
    if cur_site.isna().any():
        sys.exit(f"[stop] serving sites not in {a.towers.name}: {sorted(set(df.serving_site[cur_site.isna()]))[:5]}")
    df = df.assign(cur_site=cur_site.astype(int))
    cell_col = {c: i for i, c in enumerate(cell_names)}

    # per trip, independent of the fold: signals and trend times
    trips = {}
    df = df.sort_values(["trip_id", "t_trip_s"]).reset_index(drop=True)
    for tid, tr in df.groupby("trip_id", sort=False):
        sinr = tr[cols].to_numpy(dtype=float)
        serving = tr.serving_cell.map(cell_col).to_numpy(dtype=int)
        trips[tid] = {"rows": tr.index.to_numpy(), "t": tr.t_trip_s.round().astype(int).to_numpy(),
                      "cur": tr.cur_site.to_numpy(),
                      "sig": hmm.site_signal(sinr, serving, cell_site, len(sites), cfg["signal_floor_db"],
                                             cfg["top_sites"]),
                      "trend": hmm.trend_time(sinr, serving, cell_site, len(sites), a3_cfg.margin_db, a3_cfg.ttt_s,
                                              cfg["trend_window_s"], cfg["lookahead_s"])}

    labels, trip_tab = load_labels(a.labels)
    if other:
        test_labels, test_tab = load_labels(a.test_labels)
        folds = [("other", list(trip_tab.trip_id), list(test_tab.trip_id))]
        labels, trip_tab = pd.concat([labels, test_labels], ignore_index=True), pd.concat([trip_tab, test_tab], ignore_index=True)
    else:
        folds = seed_folds(trip_tab)
    truth = truth_table(labels, trip_tab, edge_map=edge_map)
    grid = list(product(cfg["beta"], cfg["road_ratio"]))
    grid_no_road = [(b, 1.0) for b in cfg["beta"]]
    rng = np.random.default_rng(cfg["wrong_road_seed"])
    names = ("hmm", "road_next", "hmm_told", "road_next_told") if other else \
        ("hmm", "hmm_no_road", "hmm_wrong_road", "road_next", "road_next_wrong_road")
    out = {k: [] for k in names[:2] + (names[2:] if a.told or not other else ())}
    told = told_rows(g0, df) if a.told else None
    if told is not None:
        import make_detour_trips as mdt
        edge, pos, _ = mdt.hospital_edge(g0.net, *mdt.SECOND_HOSPITAL)
        second = {edge: pos}
        ends = df[df.trip_id.str.startswith(CHANGE_KIND)].groupby("trip_id").edge.last()
        print(f"  second hospital on {edge} at {pos:.0f} m; hospital-change trips ending there: {(ends == edge).sum()} of {len(ends)}")
        print(f"  told: {df[told].trip_id.nunique()} hospital-change trips, {int(told.sum())} seconds after leaving the route")
    for seed, train, test in folds:
        dtrain = df[df.trip_id.isin(train)]
        if a.holdout_speeds:
            sp = make_road_speeds.fit(g0, dtrain)
            gfold = RoadGraph(speeds_file=None, speeds=dict(zip(sp.road_id, sp.speed_mps)), cells_file=None,
                              cells=fit(g0, dtrain))
        else:
            gfold = RoadGraph(cells_file=None, cells=fit(g0, dtrain))
        times, nxt, runs, end = road_features(gfold, df, site_idx, site_edge, cfg["lookahead_s"],
                                              cfg["stay_lookahead_s"], cfg["route_min_stay_s"])
        road = {tid: (nxt[tr["rows"]], [times[i] for i in tr["rows"]]) for tid, tr in trips.items()}
        phase4 = {"site_edge": site_edge, "edges": edges,
                  "runs": {tid: ([runs[i] for i in tr["rows"]], end[tr["rows"]]) for tid, tr in trips.items()}}
        A = hmm.transitions(hmm.real_moves(labels, train), sites, cfg["alpha"])
        train_ids = [t for t in train if t in trips]
        test_ids = sorted(t for t in test if t in trips)

        if other:                                          # other test trips: tune on all training trips, predict
            best, score = tune(trips, train_ids, A, grid, cfg, road, truth, edge_map, sites)
            print(f"  learned on {len(train_ids)} trips: beta {best[0]}, road ratio {best[1]} (f1 {score[best]:.3f})")
            prm = hmm.Params(beta=best[0], road_ratio=best[1], eps=cfg["eps"], alpha=cfg["alpha"])
            tag = {"test_seed": seed, "beta": best[0], "road_ratio": best[1]}
            out["hmm"].append(hmm_frame(trips, run_hmm(trips, test_ids, A, prm, road, keep_belief=True), sites, cfg,
                                        phase4).assign(**tag))
            out["road_next"].append(road_frame(trips, road, test_ids, sites, phase4).assign(test_seed=seed))
            if told is not None:
                gtold = RoadGraph(speeds_file=None, speeds=gfold.speeds, cells_file=None, cells=list(gfold.cells.values()),
                                  goal=second)
                t2, n2, r2, e2 = road_features(gtold, df[told], site_idx, site_edge, cfg["lookahead_s"],
                                               cfg["stay_lookahead_s"], cfg["route_min_stay_s"])
                rows = np.flatnonzero(told)
                for k, i in enumerate(rows):
                    times[i], runs[i] = t2[k], r2[k]
                nxt, end = nxt.copy(), end.copy()
                nxt[rows], end[rows] = n2, e2
                road_t = {tid: (nxt[tr["rows"]], [times[i] for i in tr["rows"]]) for tid, tr in trips.items()}
                p4 = {**phase4, "runs": {tid: ([runs[i] for i in tr["rows"]], end[tr["rows"]]) for tid, tr in trips.items()}}
                out["hmm_told"].append(hmm_frame(trips, run_hmm(trips, test_ids, A, prm, road_t, keep_belief=True), sites,
                                                 cfg, p4).assign(**tag))
                out["road_next_told"].append(road_frame(trips, road_t, test_ids, sites, p4).assign(test_seed=seed))
            continue

        wrong = {tid: hmm.wrong_road(trips[tid]["cur"], *road[tid], A, cfg["wrong_road_share"], rng)
                 for tid in test_ids}

        best, score = tune(trips, train_ids, A, grid, cfg, road, truth, edge_map, sites)
        best_nr, score_nr = tune(trips, train_ids, A, grid_no_road, cfg, NO_ROAD, truth, edge_map, sites)
        print(f"  seed {seed} held out: beta {best[0]}, road ratio {best[1]} (f1 {score[best]:.3f}); "
              f"no road: beta {best_nr[0]} (f1 {score_nr[best_nr]:.3f})")
        prm = hmm.Params(beta=best[0], road_ratio=best[1], eps=cfg["eps"], alpha=cfg["alpha"])
        prm_nr = hmm.Params(beta=best_nr[0], road_ratio=1.0, eps=cfg["eps"], alpha=cfg["alpha"])
        tag = {"test_seed": seed}
        out["hmm"].append(hmm_frame(trips, run_hmm(trips, test_ids, A, prm, road, keep_belief=True), sites, cfg, phase4)
                          .assign(**tag, beta=best[0], road_ratio=best[1]))
        out["hmm_no_road"].append(hmm_frame(trips, run_hmm(trips, test_ids, A, prm_nr, NO_ROAD), sites, cfg)
                                  .assign(**tag, beta=best_nr[0], road_ratio=1.0))
        out["hmm_wrong_road"].append(hmm_frame(trips, run_hmm(trips, test_ids, A, prm, wrong), sites, cfg)
                                     .assign(**tag, beta=best[0], road_ratio=best[1]))
        out["road_next"].append(road_frame(trips, road, test_ids, sites, phase4).assign(**tag))
        out["road_next_wrong_road"].append(road_frame(trips, wrong, test_ids, sites).assign(**tag))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    calib = []
    for name, parts in out.items():
        res = pd.concat(parts, ignore_index=True)
        f = OUT_DIR / f"{name}{a.tag}_a3.csv"
        res.to_csv(f, index=False)
        extra = ""
        if "prob" in res.columns:
            extra = (f"; PREPARE in {(res.tier == 'PREPARE').mean():.1%} of seconds, "
                     f"STANDBY {(res.tier == 'STANDBY').mean():.1%}")
            calib.append(hmm.calibration(prepare(res, truth, edge_map)).assign(method=name))
        print(f"[ok] {f.relative_to(ROOT)}: {res.trip_id.nunique()} trips, {len(res)} rows{extra}")

    c = pd.concat(calib, ignore_index=True)
    cf = ROOT / "results" / f"hmm{a.tag}_calibration.csv"
    c.to_csv(cf, index=False)
    print(f"\nCheck 3, calibration (seconds with a real next site; right = predicted site is that site) -> "
          f"{cf.relative_to(ROOT)}")
    print(c.pivot_table(index="bin", columns="method", values=["mean_prob", "right"], observed=False)
          .round(2).to_string())


if __name__ == "__main__":
    main()
