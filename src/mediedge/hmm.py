"""HMM next-site predictor: the Network Agent's prediction tool (Phase 3 task 3, #76; architecture v3.2).

Every second it gives the probability of each tower site the ambulance moves to next, and when. It predicts sites
only: which edge server to prepare is the next step (LinUCB, Phase 4). For scoring and for the fallback plan the edge
server is looked up from the fixed map (edge_groups*.csv), as for the baselines (scoring.prepare). The PREPARE /
STANDBY tiers are the safe fallback plan (v3: P >= 0.60 PREPARE, 0.20-0.60 STANDBY).

The model:

- **Hidden state:** the next site the ambulance moves to (never the current one).
- **Start (prior):** when the ambulance enters a site c, the belief is the transition row A[c]: how often trips in
  the training seeds went from c to each other site (counts + alpha, so unseen moves keep a small chance).
- **Transition each second:** the next site may change (another turn), with probability eps back towards A[c]:
  b <- (1 - eps) b + eps A[c].
- **Observations each second** (forward filter, multiplied into the belief):
  1. signal: L_s = exp(beta * x_s), x_s = strongest beacon SINR of site s minus the serving cell's (dB), for the
     top_sites strongest other sites (the rest count as never heard; 0 = all sites);
  2. road: the road graph's next site on the route (EXP-005) is road_ratio times more likely than any other site
     (1 = ignore the road; the same meaning for any number of sites); no effect when the road graph sees no change
     within the look-ahead.
- **Output:** the site with the highest belief and its probability. Time: from the road graph if that site is on
  the route ahead, otherwise from the signal trend (the gap to the A3 margin / how fast it closes, as baseline B3),
  otherwise none (then it is not a preparation).

beta, road_ratio and eps come from configs/hmm.json; beta and road_ratio are tuned on the training seeds only
(scripts/sim/predict_hmm.py). Sites and cells come from the files: nothing depends on the layout.

Checks of what the HMM adds beyond the road graph (EXP-007): wrong_road() gives the road graph a wrong next site on
purpose; calibration() tests whether the probabilities can be trusted.

    from mediedge.hmm import transitions, filter_trip
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "hmm.json"
PROB_BINS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


@dataclass(frozen=True)
class Params:
    beta: float = 0.1       # signal weight, 1/dB (0 = ignore the signal)
    road_ratio: float = 3.0  # the road graph's next site is this many times more likely (1 = ignore the road)
    eps: float = 0.05       # chance per second that the next site changes (memory of about 1/eps seconds)
    alpha: float = 0.1      # pseudo-count added to every transition


def load_config(path: Path | str = CONFIG_FILE) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = {k: v for k, v in raw.items() if not k.startswith("_")}
    need = {"beta", "road_ratio", "eps", "alpha", "horizon_s", "lookahead_s", "trend_window_s", "signal_floor_db",
            "prepare_p", "standby_p", "wrong_road_share", "wrong_road_seed", "top_sites",
            "stay_lookahead_s", "route_min_stay_s"}
    missing = need - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    for k in ("beta", "road_ratio"):
        if not isinstance(cfg[k], list) or not cfg[k]:
            raise ValueError(f"{path}: {k} must be a non-empty list of candidates (tuned on the training seeds)")
    if not all(r >= 1 for r in cfg["road_ratio"]) or not 0 <= cfg["eps"] <= 1:
        raise ValueError(f"{path}: road_ratio must be 1 or more and eps in [0, 1]")
    if not isinstance(cfg["top_sites"], int) or cfg["top_sites"] < 0:
        raise ValueError(f"{path}: top_sites must be 0 (all sites) or a positive whole number")
    if not 0 <= cfg["wrong_road_share"] <= 1:
        raise ValueError(f"{path}: wrong_road_share must be in [0, 1]")
    return cfg


# --- learned from the training trips ---------------------------------------------------------------------------
def transitions(moves: pd.DataFrame, sites: list, alpha: float) -> np.ndarray:
    """Row-normalised transition matrix between sites from moves (columns `from`, `to`), plus alpha everywhere
    except the diagonal (the next site is never the current one)."""
    idx = {s: i for i, s in enumerate(sites)}
    n = len(sites)
    a = np.full((n, n), float(alpha))
    for f, t in zip(moves["from"], moves["to"]):
        if f in idx and t in idx and f != t:
            a[idx[f], idx[t]] += 1
    np.fill_diagonal(a, 0.0)
    s = a.sum(axis=1, keepdims=True)
    return np.divide(a, s, out=np.zeros_like(a), where=s > 0)


def real_moves(labels: pd.DataFrame, trips: list | None = None) -> pd.DataFrame:
    """Site moves of the answer key (real moves only): columns trip_id, from, to."""
    m = labels[labels.real == 1]
    if trips is not None:
        m = m[m.trip_id.isin(trips)]
    return pd.DataFrame({"trip_id": m.trip_id, "from": m.real_from, "to": m.to_site})


# --- per trip --------------------------------------------------------------------------------------------------
def site_signal(sinr: np.ndarray, serving: np.ndarray, cell_site: np.ndarray, n_sites: int,
                floor_db: float, top: int = 0) -> np.ndarray:
    """seconds x sites: strongest cell of each site minus the serving cell (dB). sinr: seconds x cells, a missing
    beacon keeps the cell's last value, never heard = floor_db. top > 0: only the `top` strongest other sites keep
    their signal each second; the rest count as never heard (floor_db). The serving site always keeps its own."""
    s = pd.DataFrame(sinr).ffill().fillna(floor_db).to_numpy()
    rows = np.arange(len(s))
    own = s[rows, serving]
    out = np.full((len(s), n_sites), floor_db - 100.0)
    for g in range(n_sites):
        cols = np.flatnonzero(cell_site == g)
        if len(cols):
            out[:, g] = s[:, cols].max(axis=1)
    if 0 < top < n_sites - 1:
        cur = cell_site[serving]
        others = out.copy()
        others[rows, cur] = -np.inf
        weak = np.argsort(-others, axis=1, kind="stable")[:, top:]      # not among the `top` strongest others
        weak_mask = np.zeros_like(out, dtype=bool)
        np.put_along_axis(weak_mask, weak, True, axis=1)
        weak_mask[rows, cur] = False
        out = np.where(weak_mask, np.minimum(out, floor_db), out)
    return out - own[:, None]


def trend_time(sinr: np.ndarray, serving: np.ndarray, cell_site: np.ndarray, n_sites: int, margin_db: float,
               ttt_s: int, window_s: int, max_s: float) -> np.ndarray:
    """seconds x sites: when a cell of the site would pass the A3 margin if the signals keep their trend (as
    baseline B3); NaN = not closing in or later than max_s."""
    from mediedge.baselines import slopes
    s = pd.DataFrame(sinr).ffill().to_numpy()
    rows = np.arange(len(s))
    sl = slopes(s, window_s)
    gap = s[rows, serving][:, None] + margin_db - s
    closing = sl - sl[rows, serving][:, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        t = np.where(closing > 0, np.maximum(gap, 0.0) / closing, np.nan) + ttt_s
    t[t > max_s] = np.nan
    out = np.full((len(s), n_sites), np.nan)
    for g in range(n_sites):
        cols = np.flatnonzero(cell_site == g)
        if len(cols):
            with np.errstate(all="ignore"):
                out[:, g] = np.nanmin(np.where(np.isnan(t[:, cols]), np.inf, t[:, cols]), axis=1)
    out[~np.isfinite(out)] = np.nan
    return out


def filter_trip(cur: np.ndarray, signal: np.ndarray, road_next: np.ndarray, A: np.ndarray,
                p: Params, keep_belief: bool = False):
    """Forward filter of one trip. cur: current site per second (index); signal: seconds x sites (site_signal);
    road_next: the road graph's next site per second (index, -1 = none). Returns (best site, its probability), and
    with keep_belief also the whole belief (seconds x sites, each row sums to 1)."""
    n_t, n = signal.shape
    best = np.full(n_t, -1)
    prob = np.zeros(n_t)
    beliefs = np.zeros((n_t, n)) if keep_belief else None
    b = None
    for t in range(n_t):
        c = cur[t]
        prior = A[c]
        if prior.sum() == 0:                                     # a site never left in training: no knowledge
            prior = np.ones(n)
            prior[c] = 0
            prior = prior / prior.sum()
        if b is None or c != cur[t - 1]:
            b = prior.copy()
        else:
            b = (1 - p.eps) * b + p.eps * prior
        x = signal[t]
        like = np.exp(p.beta * (x - x.max())) if p.beta else np.ones(n)
        if road_next[t] >= 0:
            like = like.copy()
            like[road_next[t]] *= p.road_ratio
        like[c] = 0.0
        b = b * like
        s = b.sum()
        b = b / s if s > 0 else prior.copy()
        k = int(b.argmax())
        best[t], prob[t] = k, b[k]
        if keep_belief:
            beliefs[t] = b
    return (best, prob, beliefs) if keep_belief else (best, prob)


def predict_time(best: np.ndarray, road_times: list[dict], trend: np.ndarray) -> np.ndarray:
    """Seconds until the best site: road graph if it is on the route ahead, else the signal trend, else NaN."""
    out = np.full(len(best), np.nan)
    for t, k in enumerate(best):
        if k < 0:
            continue
        rt = road_times[t].get(k)
        out[t] = rt if rt is not None else trend[t, k]
    return out


def tier(prob: np.ndarray, prepare_p: float, standby_p: float) -> np.ndarray:
    """PREPARE / STANDBY / monitor, the fallback plan (v3)."""
    return np.where(prob >= prepare_p, "PREPARE", np.where(prob >= standby_p, "STANDBY", "monitor"))


# --- for Phase 4: the next edge server and the stay there (#77, #88) -------------------------------------------
def edge_forecast(belief: np.ndarray, cur_site: np.ndarray, site_edge: np.ndarray,
                  n_edges: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """From the site belief (seconds x sites) to the next edge server: the site probabilities summed per edge
    server (decision 0019, #88). The share on the current server means the next site move stays on it. Returns
    (most likely other server, its probability = pred_edge_prob, probability of staying on the current server)."""
    onehot = np.zeros((len(site_edge), n_edges))
    onehot[np.arange(len(site_edge)), site_edge] = 1.0
    ep = belief @ onehot
    rows = np.arange(len(ep))
    ce = site_edge[cur_site]
    same = ep[rows, ce].copy()
    ep[rows, ce] = -1.0
    nxt = ep.argmax(axis=1)
    return nxt, ep[rows, nxt], same


def edge_runs(ahead: list[tuple[int, float]], site_edge: np.ndarray, min_s: float = 0.0) -> list[tuple[int, float]]:
    """Sites on the route ahead [(site, seconds until there)] -> edge server areas in order [(edge, entry s)].
    min_s > 0: an area passed in less than min_s seconds (not the first or the last) is a bounce, as in the answer
    key (visits under 10 s): it is dropped and its time counts in the area before it."""
    runs = []
    for s, t in ahead:
        e = int(site_edge[s])
        if not runs or runs[-1][0] != e:
            runs.append((e, t))
    if min_s <= 0 or len(runs) < 3:
        return runs
    n = len(runs)
    long = [k for k in range(n) if k in (0, n - 1) or runs[k + 1][1] - runs[k][1] >= min_s]
    merged = []                                              # [edge, first run index, last run index]
    for k in long:
        if merged and merged[-1][0] == runs[k][0]:
            merged[-1][2] = k
        else:
            merged.append([runs[k][0], k, k])
    out = [(merged[0][0], runs[0][1])]
    for a, b in zip(merged, merged[1:]):                     # entry: the first time on b after the last long stay at a
        j = next(j for j in range(a[2] + 1, b[1] + 1) if runs[j][0] == b[0])
        out.append((b[0], runs[j][1]))
    return out


def stay_forecast(runs: list[tuple[int, float]], cur_edge: int, target: int,
                  end_t: float) -> tuple[float, float, int, bool]:
    """For the edge server `target` on the route ahead (runs of edge_runs; end_t = seconds until the last road the
    route shows): (seconds until it starts, expected stay there, the server after it or -1, open). open = the stay
    goes on past what the route shows (the route ends there, the hospital, or the look-ahead ends): then the stay is
    at least the value given. Not on the route (or the current server): (NaN, NaN, -1, False)."""
    left = False
    for k, (e, t) in enumerate(runs):
        if e != cur_edge:
            left = True
        if left and e == target and e != cur_edge:
            if k + 1 < len(runs):
                return t, runs[k + 1][1] - t, runs[k + 1][0], False
            return t, max(end_t - t, 0.0), -1, True
    return np.nan, np.nan, -1, False


# --- checks: what the HMM adds beyond the road graph -----------------------------------------------------------
def wrong_road(cur: np.ndarray, road_next: np.ndarray, road_times: list[dict], A: np.ndarray, share: float,
               rng: np.random.Generator) -> tuple[np.ndarray, list[dict]]:
    """The road graph made wrong on purpose, for one trip: on a share of the stays in a site, its next site is
    replaced by another one (drawn from the training transitions of the current site, never the right one or the
    current one), with the right site's time, and the route ahead shows only that site. Models a route the road
    graph guessed wrong (detour, other destination). Returns new (road_next, road_times); the inputs are unchanged."""
    nxt = road_next.copy()
    times = list(road_times)
    n = A.shape[0]
    start = np.flatnonzero(np.r_[True, cur[1:] != cur[:-1]])
    for a, b in zip(start, np.r_[start[1:], len(cur)]):
        if rng.random() >= share:
            continue
        c = cur[a]
        for right in np.unique(nxt[a:b][nxt[a:b] >= 0]):
            w = A[c].copy() if A[c].sum() > 0 else np.ones(n)
            w[[c, right]] = 0.0
            if w.sum() == 0:
                w = np.ones(n)
                w[[c, right]] = 0.0
            wrong = int(rng.choice(n, p=w / w.sum()))
            for i in range(a, b):
                if road_next[i] == right:
                    nxt[i] = wrong
                    times[i] = {wrong: road_times[i][right]} if right in road_times[i] else {}
    return nxt, times


def calibration(df: pd.DataFrame, bins=PROB_BINS) -> pd.DataFrame:
    """Can the probabilities be trusted? On the rows of scoring.prepare() with a prob column: for every second with
    a real next site, the share of seconds where the predicted site is that site, per probability bin. A trusted
    model is right about as often as its probability says (e.g. right in 70 % of the seconds with prob 0.6-0.8)."""
    d = df[df.next_site.notna() & df.pred_site.notna() & df.prob.notna()]
    d = d.assign(right=(d.pred_site == d.next_site).astype(float),
                 bin=pd.cut(d.prob, list(bins), include_lowest=True))
    out = d.groupby("bin", observed=False).agg(seconds=("right", "size"), mean_prob=("prob", "mean"),
                                               right=("right", "mean")).reset_index()
    out["bin"] = out["bin"].astype(str)
    return out
