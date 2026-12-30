"""Simple next-site baselines B0-B3 of decision 0017 (Phase 2 task 5, #67; Phase 3 task 5a, #78).

Each predictor takes one trip (rows = seconds) and returns, per second, the site it expects next and in how many
seconds, in the format of the scoring tool (docs/data.md §11). B4, the road graph, is scripts/sim/predict_road_graph.py.

    B0  a3_only           never predicts: the new edge server is prepared when the handover happens (lead 0)
    B1  nearest_tower     the closest other tower site
    B2  strongest_signal  the other site with the strongest cell (beacon SINR)
    B3  a3_trend          the other site whose cell will pass the A3 margin first, if the signals keep their trend
    B4b no_quick_return   a filter on B4 (decision 0018): drop a prediction of the edge server the ambulance left at
                          most w seconds ago (scripts/sim/predict_b4b.py tunes w on the training seeds)

"Other" = not the current serving site, which must come from the same handover source as the labels (data.md §11).

Time: B1 and B2 do not know when the change comes. They always expect one, so pred_in_s = 0 ("prepare now") and their
time error means nothing. B3 does: the gap to the margin divided by how fast it closes.

B3 needs the trend, not only the signal now: at one instant, the cell closest to the margin is always the strongest
other cell (the margin is the same for all), so B3 without a trend would be B2.

Cells and sites come from the files, nothing here depends on the layout.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "baselines.json"
MIN_POINTS = 3          # fewest seconds of signal to fit a trend on


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    if not cfg.get("trend_windows_s") or min(cfg["trend_windows_s"]) < MIN_POINTS - 1:
        raise ValueError(f"{path}: trend_windows_s needs values of at least {MIN_POINTS - 1} s")
    if not cfg.get("no_return_windows_s") or min(cfg["no_return_windows_s"]) < 0:
        raise ValueError(f"{path}: no_return_windows_s needs values of 0 s or more")
    return cfg


def site_positions(towers: pd.DataFrame) -> pd.DataFrame:
    """site_id -> utm_x, utm_y from a tower file (one row per cell; cells of a site share its position)."""
    return towers.groupby("site_id")[["utm_x", "utm_y"]].mean()


def _result(site, in_s) -> pd.DataFrame:
    site = np.asarray(site, dtype=object)
    return pd.DataFrame({"pred_site": site,
                         "pred_in_s": np.where(pd.isna(site), np.nan, np.asarray(in_s, dtype=float))})


def _best(score: np.ndarray, sites: np.ndarray, serving_site: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per row, the column with the lowest score that is not on the serving site: (its site or None, its score).
    NaN = not a candidate."""
    s = np.where(np.isnan(score) | (sites[None, :] == serving_site[:, None]), np.inf, score)
    k = s.argmin(axis=1)
    low = s[np.arange(len(s)), k]
    return np.where(np.isfinite(low), sites[k], None), low


def a3_only(n: int) -> pd.DataFrame:
    """B0: no prediction in any of the n seconds."""
    return _result([None] * n, np.full(n, np.nan))


def nearest_tower(xy: np.ndarray, serving_site: np.ndarray, sites: pd.DataFrame) -> pd.DataFrame:
    """B1. xy: ambulance position per second (UTM); sites: site_positions()."""
    d = np.hypot(xy[:, [0]] - sites.utm_x.to_numpy()[None, :], xy[:, [1]] - sites.utm_y.to_numpy()[None, :])
    site, _ = _best(d, sites.index.to_numpy(dtype=object), np.asarray(serving_site, dtype=object))
    return _result(site, np.zeros(len(xy)))


def strongest_signal(sinr: np.ndarray, cell_sites: np.ndarray, serving_site: np.ndarray) -> pd.DataFrame:
    """B2. sinr: seconds x cells; cell_sites: site of each column. A missing beacon keeps the cell's last value."""
    sinr = pd.DataFrame(sinr).ffill().to_numpy()
    site, _ = _best(-sinr, np.asarray(cell_sites, dtype=object), np.asarray(serving_site, dtype=object))
    return _result(site, np.zeros(len(sinr)))


def slopes(sinr: np.ndarray, window_s: int) -> np.ndarray:
    """Least-squares slope (dB/s) of every cell over the last window_s seconds, using the past only. NaN until a cell
    has MIN_POINTS values."""
    ok = ~np.isnan(sinr)
    x = np.arange(len(sinr), dtype=float)[:, None] * ok
    y = np.where(ok, sinr, 0.0)

    def window_sum(v):
        c = np.vstack([np.zeros((1, v.shape[1])), v.cumsum(axis=0)])
        end = np.arange(1, len(v) + 1)
        return c[end] - c[np.maximum(end - window_s - 1, 0)]       # rows t - window_s ... t
    n, sx, sy, sxx, sxy = (window_sum(v) for v in (ok.astype(float), x, y, x * x, x * y))
    with np.errstate(invalid="ignore", divide="ignore"):
        s = (n * sxy - sx * sy) / (n * sxx - sx ** 2)
    return np.where(n >= MIN_POINTS, s, np.nan)


def a3_trend(sinr: np.ndarray, cell_sites: np.ndarray, serving: np.ndarray, margin_db: float, ttt_s: int,
             window_s: int, max_s: float) -> pd.DataFrame:
    """B3. serving: column index of the serving cell per second. For every cell of another site: gap still to close
    (serving + margin - cell) / how fast it closes; the shortest time wins. No prediction when no cell is closing in,
    or when it needs more than max_s."""
    sinr = pd.DataFrame(sinr).ffill().to_numpy()
    cell_sites = np.asarray(cell_sites, dtype=object)
    rows = np.arange(len(sinr))
    sl = slopes(sinr, window_s)
    gap = sinr[rows, serving][:, None] + margin_db - sinr
    closing = sl - sl[rows, serving][:, None]                      # dB/s, the gap shrinks when > 0
    with np.errstate(invalid="ignore", divide="ignore"):
        t = np.where(closing > 0, np.maximum(gap, 0.0) / closing, np.nan) + ttt_s
    t[t > max_s] = np.nan
    site, in_s = _best(t, cell_sites, cell_sites[serving])
    return _result(site, in_s)


def last_left(cur_edge, t) -> tuple[np.ndarray, np.ndarray]:
    """B4b. One trip, rows = seconds in time order, cur_edge = the edge server of the serving site at that second (as
    the handover source sees it live, short visits included). Per second: the edge server left at the latest edge
    change and the seconds since that change; None and inf before the first change. Uses only the past."""
    cur_edge = np.asarray(cur_edge, dtype=object)
    t = np.asarray(t, dtype=float)
    left = np.full(len(t), None, dtype=object)
    since = np.full(len(t), np.inf)
    prev, change_t = None, None
    for i in range(len(t)):
        if i and cur_edge[i] != cur_edge[i - 1]:
            prev, change_t = cur_edge[i - 1], t[i]
        if change_t is not None:
            left[i], since[i] = prev, t[i] - change_t
    return left, since


def no_quick_return(pred_edge, left, since, window_s: float) -> np.ndarray:
    """B4b. True where a prediction is kept: False where it names the edge server left at most window_s ago.
    window_s = 0 keeps everything (plain B4)."""
    if window_s <= 0:
        return np.ones(len(pred_edge), dtype=bool)
    pred_edge = np.asarray(pred_edge, dtype=object)
    back = (pred_edge == np.asarray(left, dtype=object)) & (np.asarray(since) <= window_s)
    return ~(back & pd.notna(pred_edge))
