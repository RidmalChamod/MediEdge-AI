"""Build a SUMO network from a downloaded OSM file and run a short test.

Requires SUMO: pip `eclipse-sumo` (in requirements.txt) or a system install with SUMO_HOME set.
Run scripts/data/download_osm.py first.

Outputs (git-ignored, regenerate any time)
  sim/sumo/<name>/<name>.net.xml
  sim/sumo/<name>/<name>.rou.xml
  sim/sumo/<name>/<name>.sumocfg

Network fixes: if sim/sumo/<name>/fixes.nod.xml exists, it is applied after the OSM import (docs/data.md section 1).

Usage
  python scripts/sumo/build_sumo_net.py --name <area-name> [--lefthand] [--seed N] [--no-run]
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_RAW, SIM_DIR  # noqa: E402


def run(cmd: list) -> None:
    print("$ " + " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="area name used with download_osm.py")
    ap.add_argument("--lefthand", action="store_true", help="left-hand traffic (set if the study area drives on the left)")
    ap.add_argument("--seed", type=int, help="random seed for test trips (optional)")
    ap.add_argument("--no-run", action="store_true", help="only build files, do not run SUMO")
    args = ap.parse_args()

    raw_osm = DATA_RAW / "osm" / f"{args.name}.osm"
    out_dir = SIM_DIR / "sumo" / args.name
    net = out_dir / f"{args.name}.net.xml"
    trips = out_dir / f"{args.name}.trips.xml"
    routes = out_dir / f"{args.name}.rou.xml"
    cfg = out_dir / f"{args.name}.sumocfg"

    sumo_home = os.environ.get("SUMO_HOME")
    if not sumo_home or not shutil.which("netconvert"):
        sys.exit("SUMO not found: install SUMO and set SUMO_HOME (see docs/setup.md section 3)")
    if not raw_osm.exists():
        sys.exit(f"{raw_osm} missing: run scripts/data/download_osm.py first")

    out_dir.mkdir(parents=True, exist_ok=True)

    netconvert = ["netconvert", "--osm-files", raw_osm, "-o", net,
                  "--geometry.remove", "--roundabouts.guess", "--ramps.guess",
                  "--junctions.join", "--tls.guess-signals", "--tls.discard-simple", "--tls.join",
                  "--keep-edges.by-vclass", "passenger",
                  "--remove-edges.isolated", "--output.street-names", "--output.original-names"]
    if args.lefthand:
        netconvert.append("--lefthand")
    run(netconvert)

    # Optional fixes (e.g. junctions that deadlock in SUMO): sim/sumo/<name>/fixes.nod.xml, see docs/data.md section 1
    fixes = out_dir / "fixes.nod.xml"
    if fixes.exists():
        raw_net = out_dir / f"{args.name}.raw.net.xml"
        net.replace(raw_net)
        fix_cmd = ["netconvert", "-s", raw_net, "-n", fixes, "-o", net]
        if args.lefthand:
            fix_cmd.append("--lefthand")
        run(fix_cmd)
        raw_net.unlink()
        print(f"[ok] applied {fixes.name}")

    random_trips = Path(sumo_home) / "tools" / "randomTrips.py"
    trips_cmd = [sys.executable, random_trips, "-n", net, "-o", trips, "-r", routes,
                 "-b", 0, "-e", 600, "-p", 6, "--validate"]
    if args.seed is not None:
        trips_cmd += ["--seed", args.seed]
    run(trips_cmd)

    seed_xml = (f'\n    <random_number><seed value="{args.seed}"/></random_number>'
                if args.seed is not None else "")
    cfg.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <input>
        <net-file value="{net.name}"/>
        <route-files value="{routes.name}"/>
    </input>
    <time><begin value="0"/><end value="900"/><step-length value="1"/></time>{seed_xml}
</configuration>
""", encoding="utf-8")
    print(f"[ok] wrote {cfg}")

    if not args.no_run:
        run(["sumo", "-c", cfg, "--no-step-log", "--duration-log.statistics"])
        print(f"\n[ok] SUMO test run finished. Open the GUI with:\n     sumo-gui -c {cfg}")


if __name__ == "__main__":
    main()
