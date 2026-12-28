"""Group the macro sites of a tower layout into edge servers: the hospital site alone, the others in compact groups.

One edge server serves a group of neighbouring sites (supervisor, 2026-12-26). The hospital keeps its own server
because every trip ends there. The other sites are split into groups of almost equal size (they differ by at most
one site); sites are swapped between groups until the total squared distance to the group centres stops falling.
Best of several random starts, fixed seed, so the result is always the same.

Usage
  python scripts/sim/make_edge_groups.py --tag _isd800 --edges 11

Input   data/processed/towers_uniform<tag>.csv   (scripts/sim/tower_layout.py)
Output  data/processed/edge_groups<tag>.csv      site_id,edge_id: input of make_site_labels.py --edge-map
        docs/img/edge-groups<tag>.png            map
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, REPO_ROOT  # noqa: E402

GATE_UTM = (374870.0, 764934.0)  # Gate 1 (mediedge.road_graph.GATE) in UTM 44N, m
HOSPITAL_EDGE = "E-H"


def spread(xy: np.ndarray) -> float:
    """Sum of squared distances to the centre of the points."""
    return float(((xy - xy.mean(axis=0)) ** 2).sum())


def group_sites(xy: np.ndarray, k: int, starts: int = 20, seed: int = 1) -> np.ndarray:
    """Split points into k compact groups whose sizes differ by at most one. Returns a group number per point."""
    n = len(xy)
    if not 1 <= k <= n:
        raise ValueError(f"cannot split {n} sites into {k} groups")
    rng = np.random.default_rng(seed)
    best, best_cost = None, np.inf
    for _ in range(starts):
        g = rng.permutation(np.arange(n) % k)
        improved = True
        while improved:
            improved = False
            for i in range(n):
                for j in range(i + 1, n):
                    a, b = g[i], g[j]
                    if a == b:
                        continue
                    before = spread(xy[g == a]) + spread(xy[g == b])
                    g[i], g[j] = b, a
                    if spread(xy[g == a]) + spread(xy[g == b]) < before - 1e-6:
                        improved = True
                    else:
                        g[i], g[j] = a, b
        cost = sum(spread(xy[g == c]) for c in range(k))
        if cost < best_cost - 1e-6:
            best, best_cost = g.copy(), cost
    return best


def edge_groups(sites: pd.DataFrame, edges: int, hospital=GATE_UTM) -> pd.DataFrame:
    """site_id, edge_id for sites (site_id, utm_x, utm_y): the site nearest to the hospital alone, the rest grouped."""
    sites = sites.reset_index(drop=True)
    xy = sites[["utm_x", "utm_y"]].to_numpy(float)
    h = int(np.hypot(*(xy - np.asarray(hospital)).T).argmin())
    rest = np.array([i for i in range(len(sites)) if i != h])
    g = group_sites(xy[rest], edges - 1)
    edge = np.empty(len(sites), dtype=object)
    edge[h] = HOSPITAL_EDGE
    # number the groups in the order of their first site (north to south, as the site IDs)
    for number, c in enumerate(dict.fromkeys(g), start=1):
        edge[rest[g == c]] = f"E-{number:02d}"
    return pd.DataFrame({"site_id": sites.site_id, "edge_id": edge})


def draw_map(sites: pd.DataFrame, groups: pd.DataFrame, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = sites.merge(groups, on="site_id")
    fig, ax = plt.subplots(figsize=(8, 8))
    colours = plt.get_cmap("tab20").colors
    for n, (edge, d) in enumerate(df.groupby("edge_id")):
        x, y = d.utm_x / 1000, d.utm_y / 1000
        c = "#d62728" if edge == HOSPITAL_EDGE else colours[[0, 2, 4, 8, 10, 12, 14, 16, 18, 1, 3, 5][n % 12]]
        for xi, yi in zip(x, y):
            ax.plot([x.mean(), xi], [y.mean(), yi], color=c, lw=5, alpha=0.4, zorder=1)
        ax.scatter(x, y, s=420, color=c, edgecolor="black", zorder=2)
        for xi, yi, s in zip(x, y, d.site_id):
            ax.annotate(s, (xi, yi), ha="center", va="center", fontsize=7, zorder=3)
        ax.annotate(edge, (x.mean(), y.mean()), xytext=(0, 15), textcoords="offset points", ha="center",
                    fontsize=9, weight="bold", zorder=4)
    ax.set_aspect("equal")
    ax.set_xlabel("UTM east, km")
    ax.set_ylabel("UTM north, km")
    ax.set_title(f"{df.site_id.nunique()} sites, {df.edge_id.nunique()} edge servers ({HOSPITAL_EDGE} = hospital)")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, bbox_inches="tight")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True, help="layout suffix, as in tower_layout.py --tag, e.g. _isd800")
    ap.add_argument("--edges", type=int, required=True, help="number of edge servers, with the hospital's")
    args = ap.parse_args()

    towers = DATA_PROCESSED / f"towers_uniform{args.tag}.csv"
    if not towers.is_file():
        sys.exit(f"{towers} missing: run scripts/sim/tower_layout.py first")
    sites = pd.read_csv(towers).drop_duplicates("site_id")
    if not 2 <= args.edges <= len(sites):
        sys.exit(f"--edges must be between 2 and the number of sites ({len(sites)})")
    groups = edge_groups(sites, args.edges)
    out = DATA_PROCESSED / f"edge_groups{args.tag}.csv"
    groups.to_csv(out, index=False)
    fig = REPO_ROOT / "docs" / "img" / f"edge-groups{args.tag}.png"
    draw_map(sites, groups, fig)
    for edge, s in groups.groupby("edge_id").site_id:
        print(f"{edge}: {' '.join(s)}")
    print(f"{len(sites)} sites, {groups.edge_id.nunique()} edge servers\nsaved {out}\nsaved {fig}")


if __name__ == "__main__":
    main()
