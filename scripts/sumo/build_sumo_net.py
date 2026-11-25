"""Build the Kandy SUMO network from the raw OSM file and run a short test.

Requires SUMO installed and SUMO_HOME set. Run scripts/data/download_osm.py first.

Outputs (git-ignored, regenerate any time)
  sim/sumo/kandy/kandy.net.xml
  sim/sumo/kandy/kandy.rou.xml
  sim/sumo/kandy/kandy.sumocfg

Usage
  python scripts/sumo/build_sumo_net.py [--no-run]
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_RAW, SIM_DIR, load_params  # noqa: E402

RAW_OSM = DATA_RAW / "osm" / "kandy_drive.osm"
OUT_DIR = SIM_DIR / "sumo" / "kandy"
NET = OUT_DIR / "kandy.net.xml"
TRIPS = OUT_DIR / "kandy.trips.xml"
ROUTES = OUT_DIR / "kandy.rou.xml"
CFG = OUT_DIR / "kandy.sumocfg"


def run(cmd: list) -> None:
    print("$ " + " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-run", action="store_true", help="only build files, do not run SUMO")
    args = ap.parse_args()

    sumo_home = os.environ.get("SUMO_HOME")
    if not sumo_home or not shutil.which("netconvert"):
        sys.exit("SUMO not found: install SUMO and set SUMO_HOME (see docs/setup/03-sumo.md)")
    if not RAW_OSM.exists():
        sys.exit(f"{RAW_OSM} missing: run scripts/data/download_osm.py first")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seed = load_params()["seed"]

    run(["netconvert", "--osm-files", RAW_OSM, "-o", NET,
         "--lefthand",                               # Sri Lanka drives on the left
         "--geometry.remove", "--roundabouts.guess", "--ramps.guess",
         "--junctions.join", "--tls.guess-signals", "--tls.discard-simple", "--tls.join",
         "--keep-edges.by-vclass", "passenger",
         "--remove-edges.isolated", "--output.street-names", "--output.original-names"])

    random_trips = Path(sumo_home) / "tools" / "randomTrips.py"
    run([sys.executable, random_trips, "-n", NET, "-o", TRIPS, "-r", ROUTES,
         "-b", 0, "-e", 600, "-p", 6, "--seed", seed, "--validate"])

    CFG.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <input>
        <net-file value="{NET.name}"/>
        <route-files value="{ROUTES.name}"/>
    </input>
    <time><begin value="0"/><end value="900"/><step-length value="1"/></time>
    <random_number><seed value="{seed}"/></random_number>
</configuration>
""", encoding="utf-8")
    print(f"[ok] wrote {CFG}")

    if not args.no_run:
        run(["sumo", "-c", CFG, "--no-step-log", "--duration-log.statistics"])
        print(f"\n[ok] SUMO test run finished. Open the GUI with:\n     sumo-gui -c {CFG}")


if __name__ == "__main__":
    main()
