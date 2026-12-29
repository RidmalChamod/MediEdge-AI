"""Predictions of the simple baselines B0-B3 of decision 0017, for every trip second (#67, #78).

Uses src/mediedge/baselines.py; values from configs/baselines.json and configs/a3.json. The current site comes from
the same handover source as the labels (data.md §11): --source a3 (default, the answer key) or simu5g.

B3's trend window is tuned per held-out seed, on the training seeds only (0017): the candidate with the best f1 of
used preparations and prepared migrations (src/mediedge/preparations.py); on a tie the shortest.

Output, in the scoring tool's format (git-ignored): results/predictions/<name><tag>[_a3].csv for
b0_a3_only, b1_nearest_tower, b2_strongest_signal, b3_a3_trend. B4 is predict_road_graph.py --source a3.

Usage:
  python scripts/sim/predict_baselines.py
  python scripts/sim/predict_baselines.py --traces data/processed/traces_isd800 --a3 data/processed/a3_isd800 \
      --towers data/processed/towers_uniform_isd800.csv --labels data/processed/site_labels_isd800_a3.csv \
      --edge-map data/processed/edge_groups_isd800.csv --tag _isd800
then
  python scripts/sim/score_baselines.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
from mediedge import a3, baselines as bl  # noqa: E402
from mediedge.preparations import f1, preparations  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, prepare, seed_folds, truth_table  # noqa: E402
from predict_road_graph import A3_DIR, use_a3  # noqa: E402

OUT_DIR = ROOT / "results" / "predictions"


def predict_trip(tr: pd.DataFrame, cols: list[str], cells: dict, sites: pd.DataFrame, a3_cfg, cfg: dict) -> dict:
    """name -> predictions of one trip; B3 once per window, as ("b3_a3_trend", window)."""
    tr = tr.sort_values("t_trip_s")
    names = [c[len(a3.SINR_PREFIX):] for c in cols]
    cell_sites = np.array([cells[c] for c in names], dtype=object)
    sinr = tr[cols].to_numpy(dtype=float)
    site = tr.serving_site.to_numpy(dtype=object)
    serving = tr.serving_cell.map({c: i for i, c in enumerate(names)}).to_numpy(dtype=int)
    out = {"b0_a3_only": bl.a3_only(len(tr)),
           "b1_nearest_tower": bl.nearest_tower(tr[["utm_x", "utm_y"]].to_numpy(), site, sites),
           "b2_strongest_signal": bl.strongest_signal(sinr, cell_sites, site)}
    for w in cfg["trend_windows_s"]:
        out["b3_a3_trend", w] = bl.a3_trend(sinr, cell_sites, serving, a3_cfg.margin_db, a3_cfg.ttt_s, w,
                                            cfg["trend_max_s"])
    t = tr.t_trip_s.round().astype(int).to_numpy()
    for p in out.values():
        p.insert(0, "trip_id", tr.trip_id.iat[0])
        p.insert(1, "t_trip_s", t)
    return out


def tune_window(by_window: dict, truth: pd.DataFrame, edge_map: dict, trips: pd.DataFrame) -> pd.DataFrame:
    """B3 predictions where every seed uses the window that was best on the other seeds."""
    results = {w: preparations(prepare(p, truth, edge_map)) for w, p in by_window.items()}
    out = []
    for seed, train, test in seed_folds(trips):
        score = {w: f1(pr[pr.trip_id.isin(train)], mg[mg.trip_id.isin(train)]) for w, (pr, mg) in results.items()}
        best = max(sorted(score), key=score.get)
        print(f"  B3, seed {seed} held out: f1 on the other seeds "
              + ", ".join(f"{w} s {s:.3f}" for w, s in sorted(score.items())) + f" -> window {best} s")
        p = by_window[best]
        out.append(p[p.trip_id.isin(test)].assign(test_seed=seed, window_s=best))
    return pd.concat(out, ignore_index=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", choices=["a3", "simu5g"], default="a3", help="handover source, as in the labels")
    p.add_argument("--traces", type=Path, default=a3.TRACES_DIR, help="folder of trace_*.csv")
    p.add_argument("--a3", type=Path, default=A3_DIR, help="folder with a3_serving.csv (--source a3)")
    p.add_argument("--towers", type=Path, default=a3.CELLS_FILE, help="tower file: cell_id, site_id, utm_x, utm_y")
    p.add_argument("--labels", type=Path, help="site_labels*.csv, to tune B3 (default: the source's 1732 m labels)")
    p.add_argument("--edge-map", type=Path, help="CSV site_id,edge_id (default: one edge server per site)")
    p.add_argument("--config", type=Path, default=bl.CONFIG_FILE)
    p.add_argument("--a3-config", type=Path, default=a3.CONFIG_FILE)
    p.add_argument("--tag", default="", help="layout suffix of the output files, e.g. _isd800")
    a = p.parse_args()

    suffix = "_a3" if a.source == "a3" else ""
    labels_file = a.labels or ROOT / "data" / "processed" / f"site_labels{suffix}.csv"
    files = sorted(a.traces.glob("trace_*.csv"))
    if not files:
        sys.exit(f"[stop] no trace_*.csv in {a.traces}")
    if not labels_file.is_file():
        sys.exit(f"[stop] {labels_file} not found")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    if a.source == "a3":
        df = use_a3(df, a.a3)
    cells = a3.load_cells(a.towers)
    cols = a3.cell_columns(df, cells)
    sites = bl.site_positions(pd.read_csv(a.towers))
    cfg, a3_cfg = bl.load_config(a.config), a3.load_config(a.a3_config)

    parts: dict = {}
    for _, tr in df.groupby("trip_id", sort=False):
        for name, res in predict_trip(tr, cols, cells, sites, a3_cfg, cfg).items():
            parts.setdefault(name, []).append(res)
    preds = {k: pd.concat(v, ignore_index=True) for k, v in parts.items()}

    edge_map = load_edge_map(a.edge_map)
    labels, trips = load_labels(labels_file)
    truth = truth_table(labels, trips, edge_map=edge_map)
    windows = {k[1]: preds.pop(k) for k in list(preds) if isinstance(k, tuple)}
    preds["b3_a3_trend"] = tune_window(windows, truth, edge_map, trips)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, res in preds.items():
        f = OUT_DIR / f"{name}{a.tag}{suffix}.csv"
        res.to_csv(f, index=False)
        print(f"[ok] {f.relative_to(ROOT)}: {res.trip_id.nunique()} trips, {len(res)} rows, "
              f"a prediction in {res.pred_site.notna().mean():.1%}")


if __name__ == "__main__":
    main()
