"""Download the Kandy drivable road network from OpenStreetMap.

One raw .osm file feeds both SUMO (netconvert) and OSMnx, so both see identical roads.

Outputs
  data/raw/osm/kandy_drive.osm            raw OSM XML (git-ignored)
  data/processed/kandy_drive.graphml      projected OSMnx graph with speeds + travel times
  data/processed/kandy_drive.png          preview image

Usage
  python scripts/data/download_osm.py [--force]
"""
import argparse
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, DATA_RAW, load_params, study_bbox  # noqa: E402

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Roads a car (ambulance) can use. Matches what SUMO keeps for passenger vehicles.
DRIVE_HIGHWAYS = (
    "motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|"
    "tertiary|tertiary_link|unclassified|residential|living_street|service|road"
)

RAW_OSM = DATA_RAW / "osm" / "kandy_drive.osm"
GRAPHML = DATA_PROCESSED / "kandy_drive.graphml"
PREVIEW = DATA_PROCESSED / "kandy_drive.png"


def download_raw(force: bool) -> None:
    if RAW_OSM.exists() and not force:
        print(f"[skip] {RAW_OSM} already exists (use --force to re-download)")
        return
    b = study_bbox()
    # Overpass bbox order: south, west, north, east
    bbox = f'{b["south"]},{b["west"]},{b["north"]},{b["east"]}'
    query = (
        f"[out:xml][timeout:180];"
        f'(way["highway"~"^({DRIVE_HIGHWAYS})$"]["access"!~"^(private|no)$"]({bbox}););'
        f"(._;>;);out body;"
    )
    print(f"[download] Overpass bbox {bbox} ...")
    resp = requests.post(
        OVERPASS_URL,
        data={"data": query},
        headers={"User-Agent": "mediedge-ai-research-script"},
        timeout=300,
    )
    resp.raise_for_status()
    RAW_OSM.parent.mkdir(parents=True, exist_ok=True)
    RAW_OSM.write_bytes(resp.content)
    print(f"[ok] saved {RAW_OSM} ({len(resp.content) / 1e6:.1f} MB)")


def build_graph() -> None:
    import osmnx as ox

    crs = load_params()["study_area"]["projected_crs"]
    print("[graph] building OSMnx graph from raw file ...")
    G = ox.graph_from_xml(RAW_OSM, simplify=True, retain_all=False)
    G = ox.add_edge_speeds(G)          # km/h, imputed from highway type where missing
    G = ox.add_edge_travel_times(G)    # seconds
    G = ox.project_graph(G, to_crs=crs)

    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, GRAPHML)

    total_km = sum(d["length"] for _, _, d in G.edges(data=True)) / 1000
    print(f"[ok] saved {GRAPHML}")
    print(f"     nodes: {G.number_of_nodes()}  edges: {G.number_of_edges()}  "
          f"total length: {total_km:.1f} km")
    print("     -> record these numbers in docs/data/01-osm-road-map.md")

    fig, _ = ox.plot_graph(G, node_size=0, edge_linewidth=0.5, show=False, close=False,
                           bgcolor="white", edge_color="#333333")
    fig.savefig(PREVIEW, dpi=200, bbox_inches="tight")
    print(f"[ok] preview {PREVIEW}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="re-download even if the raw file exists")
    args = ap.parse_args()
    download_raw(args.force)
    build_graph()


if __name__ == "__main__":
    main()
