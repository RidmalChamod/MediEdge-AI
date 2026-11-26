"""Download the drivable road network for a study area from OpenStreetMap.

The study area is not built in: pass it with --bbox. One raw .osm file feeds
both SUMO (netconvert) and OSMnx, so both see identical roads.

Outputs
  data/raw/osm/<name>.osm              raw OSM XML (git-ignored)
  data/processed/<name>.graphml        projected OSMnx graph with speeds + travel times
  data/processed/<name>.png            preview image

Usage
  python scripts/data/download_osm.py --name <area-name> --bbox NORTH SOUTH EAST WEST [--force]
"""
import argparse
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, DATA_RAW  # noqa: E402

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Roads a car (ambulance) can use. Matches what SUMO keeps for passenger vehicles.
DRIVE_HIGHWAYS = (
    "motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|"
    "tertiary|tertiary_link|unclassified|residential|living_street|service|road"
)


def download_raw(raw_osm: Path, bbox: dict, force: bool) -> None:
    if raw_osm.exists() and not force:
        print(f"[skip] {raw_osm} already exists (use --force to re-download)")
        return
    # Overpass bbox order: south, west, north, east
    box = f'{bbox["south"]},{bbox["west"]},{bbox["north"]},{bbox["east"]}'
    query = (
        f"[out:xml][timeout:180];"
        f'(way["highway"~"^({DRIVE_HIGHWAYS})$"]["access"!~"^(private|no)$"]({box}););'
        f"(._;>;);out body;"
    )
    print(f"[download] Overpass bbox {box} ...")
    resp = requests.post(
        OVERPASS_URL,
        data={"data": query},
        headers={"User-Agent": "mediedge-ai-research-script"},
        timeout=300,
    )
    resp.raise_for_status()
    raw_osm.parent.mkdir(parents=True, exist_ok=True)
    raw_osm.write_bytes(resp.content)
    print(f"[ok] saved {raw_osm} ({len(resp.content) / 1e6:.1f} MB)")


def build_graph(raw_osm: Path, name: str) -> None:
    import osmnx as ox

    graphml = DATA_PROCESSED / f"{name}.graphml"
    preview = DATA_PROCESSED / f"{name}.png"

    print("[graph] building OSMnx graph from raw file ...")
    G = ox.graph_from_xml(raw_osm, simplify=True, retain_all=False)
    G = ox.add_edge_speeds(G)          # km/h, imputed from highway type where missing
    G = ox.add_edge_travel_times(G)    # seconds
    G = ox.project_graph(G)            # to the local UTM zone (metres)

    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, graphml)

    total_km = sum(d["length"] for _, _, d in G.edges(data=True)) / 1000
    print(f"[ok] saved {graphml}")
    print(f"     nodes: {G.number_of_nodes()}  edges: {G.number_of_edges()}  "
          f"total length: {total_km:.1f} km")
    print("     -> record these numbers in docs/04-data/01-osm-road-map.md")

    fig, _ = ox.plot_graph(G, node_size=0, edge_linewidth=0.5, show=False, close=False,
                           bgcolor="white", edge_color="#333333")
    fig.savefig(preview, dpi=200, bbox_inches="tight")
    print(f"[ok] preview {preview}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="short name for the area, used in file names")
    ap.add_argument("--bbox", required=True, nargs=4, type=float,
                    metavar=("NORTH", "SOUTH", "EAST", "WEST"), help="bounding box in WGS84 degrees")
    ap.add_argument("--force", action="store_true", help="re-download even if the raw file exists")
    args = ap.parse_args()

    north, south, east, west = args.bbox
    raw_osm = DATA_RAW / "osm" / f"{args.name}.osm"
    download_raw(raw_osm, {"north": north, "south": south, "east": east, "west": west}, args.force)
    build_graph(raw_osm, args.name)


if __name__ == "__main__":
    main()
