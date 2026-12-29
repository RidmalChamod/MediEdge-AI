"""Place every 5G cell site in the study area: HetNet layout (macro grid + small cells in population hotspots).

Method: decision 0004 (HetNet, WorldPop demand). Values: decision 0005 (UMa / UMi radio) and 0008 (small-cell layer).

  1. Macro layer: hexagonal grid over the box, 500 m apart (UMa), 3 sectors per site.
  2. Small cells: WorldPop population summed into 250 m cells; in cells at or above the population percentile,
     one UMi site at the population-weighted centre, from the most populated cell down, kept only if it is
     >= 200 m from other small cells and >= 75 m from every macro site. 3 sectors per site.
  3. 4G-only sites (optional): a share of macro sites marked tech=4G, chosen with a fixed seed.

Usage
  python scripts/sim/tower_layout.py --bbox 6.9364 6.9002 79.8891 79.8529
  python scripts/sim/tower_layout.py --bbox ... --pop-percentile 85      # sensitivity: more small cells
  python scripts/sim/tower_layout.py --bbox ... --macro-isd 1732 --macro-height 30 --macro-power 43 --tag _isd1732
      # macro-only test set (1732 m ISD, 30 m, 43 dBm/sector): writes towers_uniform_isd1732.csv (+ hetnet, unused)
  python scripts/sim/tower_layout.py --bbox ... --macro-isd 800 --macro-height 30 --macro-power 43 --tag _isd800 \
      --anchor 6.918915 79.867364 --margin 400 --macro-only
      # 800 m, no small cells and no hetnet file, one site exactly at Gate 1, and also the sites up to 400 m outside the box (they serve its edge)

Input
  data/raw/worldpop/lka_ppp_2020_UNadj_constrained.tif   (download: docs/data.md section 4)
  data/processed/colombo.graphml                         (optional, roads on the map; scripts/data/download_osm.py)

Output (<tag> = --tag, empty by default)
  data/processed/towers_hetnet<tag>.csv    one row per cell (macro + small); not with --macro-only
  data/processed/towers_uniform<tag>.csv   baseline: macro grid only
  docs/img/tower-layout<tag>.png           map of both layouts (--macro-only: the macro grid)
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, DATA_RAW, REPO_ROOT  # noqa: E402

WORLDPOP = DATA_RAW / "worldpop" / "lka_ppp_2020_UNadj_constrained.tif"
GRAPHML = DATA_PROCESSED / "colombo.graphml"
UTM = "EPSG:32644"  # UTM zone 44N, metres (Colombo)

# Radio values per site type: decision 0005 (TR 38.901 Tables 7.2-1 and 7.8-1)
SITE_TYPES = {
    "macro": {"scenario": "UMa", "height_m": 25.0, "tx_power_dbm": 49.0},
    "small": {"scenario": "UMi", "height_m": 10.0, "tx_power_dbm": 44.0},
}
SECTOR_AZIMUTHS = (30, 150, 270)  # 3 sectors per site (0005 / 0008), 3GPP hexagonal orientation

COLUMNS = ["cell_id", "site_id", "sector", "type", "scenario", "tech", "lat", "lon",
           "utm_x", "utm_y", "azimuth_deg", "height_m", "tx_power_dbm"]


# ---------------------------------------------------------------- macro layer
def hex_grid(x0: float, y0: float, x1: float, y1: float, isd: float, anchor=None) -> np.ndarray:
    """Hexagonal grid of points inside [x0, x1] x [y0, y1], spacing isd, with one point at anchor (x, y); default:
    the centre of the box."""
    cx, cy = anchor if anchor is not None else ((x0 + x1) / 2, (y0 + y1) / 2)
    dy = isd * math.sqrt(3) / 2
    n_rows = int(math.ceil((y1 - y0) / dy)) + 1
    n_cols = int(math.ceil((x1 - x0) / isd)) + 1
    pts = []
    for r in range(-n_rows, n_rows + 1):
        y = cy + r * dy
        shift = isd / 2 if r % 2 else 0.0
        for c in range(-n_cols, n_cols + 1):
            x = cx + c * isd + shift
            if x0 <= x <= x1 and y0 <= y <= y1:
                pts.append((x, y))
    pts.sort(key=lambda p: (-p[1], p[0]))  # IDs from north-west, row by row
    return np.array(pts)


# ---------------------------------------------------------------- population
def population_grid(bbox, to_utm: Transformer, x0: float, y0: float, cell: float, n_x: int, n_y: int):
    """Sum WorldPop people into cell x cell metre squares. Returns people[n_y, n_x] and the weighted centres."""
    north, south, east, west = bbox
    with rasterio.open(WORLDPOP) as src:
        win = from_bounds(west, south, east, north, src.transform)
        pop = src.read(1, window=win, boundless=True, fill_value=0).astype(float)
        tr = src.window_transform(win)
    pop[~np.isfinite(pop) | (pop < 0)] = 0.0

    rows, cols = np.indices(pop.shape)
    lon, lat = rasterio.transform.xy(tr, rows.ravel(), cols.ravel())
    px, py = to_utm.transform(np.asarray(lon), np.asarray(lat))
    w = pop.ravel()
    gi = np.floor((px - x0) / cell).astype(int)
    gj = np.floor((py - y0) / cell).astype(int)
    ok = (gi >= 0) & (gi < n_x) & (gj >= 0) & (gj < n_y)
    gi, gj, px, py, w = gi[ok], gj[ok], px[ok], py[ok], w[ok]

    people = np.zeros((n_y, n_x))
    sx = np.zeros_like(people)
    sy = np.zeros_like(people)
    np.add.at(people, (gj, gi), w)
    np.add.at(sx, (gj, gi), w * px)
    np.add.at(sy, (gj, gi), w * py)
    with np.errstate(invalid="ignore", divide="ignore"):
        cx = np.where(people > 0, sx / people, x0 + (np.arange(n_x)[None, :] + 0.5) * cell)
        cy = np.where(people > 0, sy / people, y0 + (np.arange(n_y)[:, None] + 0.5) * cell)
    return people, cx, cy


# ---------------------------------------------------------------- small cells
def place_small_cells(people, cx, cy, macro_xy, percentile, min_small, min_macro, cell_area_km2):
    density = people / cell_area_km2
    threshold = float(np.percentile(density, percentile))
    hot = np.argwhere(density >= threshold)
    hot = sorted(hot, key=lambda ij: -density[ij[0], ij[1]])  # most populated first

    placed, skipped = [], 0
    for j, i in hot:
        p = np.array([cx[j, i], cy[j, i]])
        far_macro = np.min(np.hypot(*(macro_xy - p).T)) >= min_macro
        far_small = all(math.hypot(*(p - q)) >= min_small for q in placed)
        if far_macro and far_small:
            placed.append(p)
        else:
            skipped += 1
    return np.array(placed).reshape(-1, 2), threshold, len(hot), skipped


# ---------------------------------------------------------------- output
def cells_table(sites: list[dict], to_wgs: Transformer) -> pd.DataFrame:
    rows = []
    for s in sites:
        lon, lat = to_wgs.transform(s["x"], s["y"])
        for k, az in enumerate(SECTOR_AZIMUTHS, start=1):
            rows.append({
                "cell_id": f"{s['site_id']}-{k}", "site_id": s["site_id"], "sector": k,
                "type": s["type"], "tech": s["tech"],
                "lat": round(lat, 6), "lon": round(lon, 6),
                "utm_x": round(s["x"], 1), "utm_y": round(s["y"], 1),
                "azimuth_deg": az, **SITE_TYPES[s["type"]],
            })
    return pd.DataFrame(rows)[COLUMNS]


def draw_map(bbox, people, uniform: pd.DataFrame, hetnet: pd.DataFrame | None, cell_area_km2, out: Path, isd: float,
             margin: float = 0.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    north, south, east, west = bbox
    roads = None
    if GRAPHML.exists():
        import osmnx as ox
        roads = ox.graph_to_gdfs(ox.load_graphml(GRAPHML), nodes=False).to_crs("EPSG:4326")  # graphml is in metres

    panels = [(uniform, f"Baseline: uniform macro grid (UMa, {isd:g} m)")]
    if hetnet is not None:
        panels.append((hetnet, "HetNet: macro grid + small cells (UMi)"))
    fig, axes = plt.subplots(1, len(panels), figsize=(7 * len(panels), 7.2), constrained_layout=True, squeeze=False)
    axes = axes[0]
    density = people / cell_area_km2
    for ax, (df, title) in zip(axes, panels):
        im = ax.imshow(density, origin="lower", extent=(west, east, south, north),
                       cmap="Greys", alpha=0.55, aspect="auto")
        if roads is not None:
            roads.plot(ax=ax, color="#9aa7b5", linewidth=0.4, zorder=1)
        sites = df.drop_duplicates("site_id")
        for typ, tech, colour, marker, size, label in (
                ("macro", "5G", "#1f6fd1", "^", 70, "Macro site (5G)"),
                ("macro", "4G", "#8a8a8a", "^", 70, "Macro site (4G only)"),
                ("small", "5G", "#e0652b", "o", 34, "Small cell (5G)")):
            sel = sites[(sites.type == typ) & (sites.tech == tech)]
            if len(sel):
                ax.scatter(sel.lon, sel.lat, c=colour, marker=marker, s=size, edgecolor="white",
                           linewidth=0.6, zorder=3, label=f"{label}: {len(sel)}")
        pad = margin * 1.1 / 111_000  # degrees; shows the sites outside the box
        ax.set_xlim(west - pad, east + pad)
        ax.set_ylim(south - pad, north + pad)
        ax.set_aspect(1 / math.cos(math.radians((north + south) / 2)))
        ax.set_title(f"{title}\n{sites.site_id.nunique()} sites, {len(df)} cells", fontsize=11)
        ax.set_xlabel("Longitude")
        ax.set_ylabel("")
        ax.legend(loc="lower left", fontsize=8, framealpha=0.9)
    axes[0].set_ylabel("Latitude")
    fig.colorbar(im, ax=axes, shrink=0.7, label="WorldPop 2020 population (people/km², 250 m cells)")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bbox", required=True, nargs=4, type=float,
                    metavar=("NORTH", "SOUTH", "EAST", "WEST"), help="study area in WGS84 degrees (decision 0003)")
    ap.add_argument("--macro-isd", type=float, default=500, help="macro inter-site distance, m (0005: 500)")
    ap.add_argument("--macro-height", type=float, default=SITE_TYPES["macro"]["height_m"],
                    help="macro antenna height, m (0005: 25)")
    ap.add_argument("--macro-power", type=float, default=SITE_TYPES["macro"]["tx_power_dbm"],
                    help="macro transmit power per sector, dBm (0005: 49)")
    ap.add_argument("--anchor", type=float, nargs=2, metavar=("LAT", "LON"), default=None,
                    help="put one macro site exactly here, e.g. Gate 1 (default: grid centred on the box)")
    ap.add_argument("--margin", type=float, default=0.0,
                    help="also keep macro sites up to this far outside the box, m (default: 0)")
    ap.add_argument("--macro-only", action="store_true",
                    help="no small cells: write only the uniform file, not the hetnet file")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. _isd1732 (default: none)")
    ap.add_argument("--pop-cell", type=float, default=250, help="population grid cell size, m (0008: 250)")
    ap.add_argument("--pop-percentile", type=float, default=90, help="hotspot threshold percentile (0008: 90)")
    ap.add_argument("--small-min-dist", type=float, default=200, help="min small-small distance, m (0008: 200)")
    ap.add_argument("--small-macro-dist", type=float, default=75, help="min small-macro distance, m (0008: 75)")
    ap.add_argument("--share-4g", type=float, default=0.0, help="share of macro sites that are 4G only (0008: 0)")
    ap.add_argument("--seed", type=int, default=1, help="random seed for choosing 4G-only sites")
    ap.add_argument("--map", type=Path, default=None, help="map file (default: docs/img/tower-layout<tag>.png)")
    args = ap.parse_args()
    args.map = args.map or REPO_ROOT / "docs" / "img" / f"tower-layout{args.tag}.png"
    SITE_TYPES["macro"].update(height_m=args.macro_height, tx_power_dbm=args.macro_power)

    if not WORLDPOP.exists():
        sys.exit(f"WorldPop file not found: {WORLDPOP}\n-> download it (docs/data.md section 4)")

    north, south, east, west = args.bbox
    to_utm = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    to_wgs = Transformer.from_crs(UTM, "EPSG:4326", always_xy=True)
    # Box in metres: the UTM corners of a lat/lon box are not exactly square, so use the inner rectangle.
    (xsw, ysw), (xnw, ynw), (xse, yse), (xne, yne) = (to_utm.transform(lo, la) for lo, la in
                                                      ((west, south), (west, north), (east, south), (east, north)))
    x0, x1, y0, y1 = max(xsw, xnw), min(xse, xne), max(ysw, yse), min(ynw, yne)

    # 1. Macro layer
    anchor = to_utm.transform(args.anchor[1], args.anchor[0]) if args.anchor else None
    m = args.margin
    macro_xy = hex_grid(x0 - m, y0 - m, x1 + m, y1 + m, args.macro_isd, anchor)
    rng = np.random.default_rng(args.seed)
    n_4g = int(round(args.share_4g * len(macro_xy)))
    is_4g = np.zeros(len(macro_xy), bool)
    is_4g[rng.choice(len(macro_xy), n_4g, replace=False)] = True
    macro = [{"site_id": f"M{k:02d}", "type": "macro", "tech": "4G" if g else "5G", "x": x, "y": y}
             for k, ((x, y), g) in enumerate(zip(macro_xy, is_4g), start=1)]

    # 2. Small cells in population hotspots (--macro-only: population for the map only)
    n_x = int(math.ceil((x1 - x0) / args.pop_cell))
    n_y = int(math.ceil((y1 - y0) / args.pop_cell))
    cell_area_km2 = (args.pop_cell / 1000) ** 2
    people, cx, cy = population_grid(args.bbox, to_utm, x0, y0, args.pop_cell, n_x, n_y)
    small = []
    if not args.macro_only:
        small_xy, threshold, n_hot, n_skipped = place_small_cells(
            people, cx, cy, macro_xy, args.pop_percentile, args.small_min_dist, args.small_macro_dist, cell_area_km2)
        small = [{"site_id": f"S{k:02d}", "type": "small", "tech": "5G", "x": x, "y": y}
                 for k, (x, y) in enumerate(small_xy, start=1)]

    # 3. Output
    uniform = cells_table(macro, to_wgs)
    hetnet = None if args.macro_only else cells_table(macro + small, to_wgs)
    assert (uniform if hetnet is None else hetnet).cell_id.is_unique, "duplicate cell IDs"
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    out_h = DATA_PROCESSED / f"towers_hetnet{args.tag}.csv"
    out_u = DATA_PROCESSED / f"towers_uniform{args.tag}.csv"
    if hetnet is not None:
        hetnet.to_csv(out_h, index=False)
    uniform.to_csv(out_u, index=False)
    draw_map(args.bbox, people, uniform, hetnet, cell_area_km2, args.map, args.macro_isd, args.margin)

    # Summary (copy into docs/data.md and decision 0008)
    area_km2 = (x1 - x0) * (y1 - y0) / 1e6
    nn = [np.sort(np.hypot(*(macro_xy - p).T))[1] for p in macro_xy]
    print(f"Box: {(x1 - x0):,.0f} m x {(y1 - y0):,.0f} m = {area_km2:.1f} km2   people: {people.sum():,.0f}")
    print(f"Macro (UMa): {len(macro)} sites ({n_4g} 4G only), {len(uniform)} cells; "
          f"density {len(macro) / ((x1 - x0 + 2 * m) * (y1 - y0 + 2 * m) / 1e6):.1f} sites/km2; nearest neighbour {np.median(nn):.0f} m")
    if hetnet is not None:
        print(f"Hotspots: {n_hot} of {people.size} cells >= P{args.pop_percentile:g} "
              f"({threshold:,.0f} people/km2)")
        print(f"Small (UMi): {len(small)} sites placed, {n_skipped} hotspot cells skipped by the spacing rules")
        if len(small):
            covered = sum(people[int((y - y0) // args.pop_cell), int((x - x0) // args.pop_cell)] for x, y in small_xy)
            print(f"             people in the cells that got a small cell: {covered / people.sum():.0%}")
        print(f"HetNet total: {len(macro) + len(small)} sites, {len(hetnet)} cells")
        print(f"saved {out_h}")
    print(f"saved {out_u}\nsaved {args.map}")
    print("\n-> record these numbers in docs/data.md and decision 0008")


if __name__ == "__main__":
    main()
