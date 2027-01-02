"""Turn the task 3 ambulance trips into Simu5G runs for the task 4 traces (#43).

One run per traffic level and seed: all 30 ambulances of that seed drive in one simulation, with the background
cars of task 3 in SUMO. Only the ambulances become 5G cars (Veins moduleType "ambulance=... *=0"); the background
cars only move in SUMO. Network and radio: config Paper1732 (decision 0013), or with --isd 800 config Isd800
(decision 0016). Every layout has its own run, result and trace folders, so they never overwrite each other.

For each run it writes sim/omnetpp/colombo/generated/runs/<level>-s<seed>/ (--isd 800: runs_isd800/; git-ignored):
  colombo.net.xml, ambulances.rou.xml, background.rou.xml   SUMO files (copied from task 3)
  colombo.sumocfg   as task 3's trips.sumocfg, plus fcd-output of the ambulances (position, speed, lane every 1 s)
                    written straight into this folder (absolute path, so it survives veins_launchd's temp folder)
  launchd.xml       the files Veins sends to veins_launchd
  run.ini           [Config Trace-<level>-s<seed>] (--isd 800: Trace-isd800-<level>-s<seed>) extends the
                    layout's config: Veins mapping, one CBR downlink stream per
                    ambulance (from 2 s after departure to 1 s before arrival), sim-time-limit, seed
  ambulances.csv    car index <-> ambulance ID, departure and arrival (from task 3's tripinfo.xml)

Usage (Windows or WSL, after make_ambulance_trips.py ... --out sim/sumo/colombo/trips/<level> --run)
  python scripts/sim/make_trace_runs.py --levels offpeak peak --seeds 1 2 3
  python scripts/sim/make_trace_runs.py --isd 800 --levels offpeak --seeds 1 2 3   # 800 m layout
  python scripts/sim/make_trace_runs.py --isd 800 --levels detour --seeds 7            # trips of make_detour_trips.py
Run one (WSL, in sim/omnetpp/colombo, veins_launchd running as in the scenario README):
  opp_run -u Cmdenv -f omnetpp.ini -f generated/runs/offpeak-s1/run.ini -c Trace-offpeak-s1 --result-dir=results ...

Car index: Veins numbers new cars car[0], car[1], ... in the order they enter, and only ambulances become cars,
so car[k] is the (k+1)-th ambulance to depart (ambulances depart one every 60 s, so the order is fixed).
"""
import argparse
import csv
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import SIM_DIR  # noqa: E402

TRIPS_DIR = SIM_DIR / "sumo" / "colombo" / "trips"
NET_FILE = SIM_DIR / "sumo" / "colombo" / "colombo.net.xml"
GENERATED = SIM_DIR / "omnetpp" / "colombo" / "generated"
LEVEL_NAME = r"[A-Za-z0-9_]+"   # used in folder, config and trip names; no "-", which separates the seed
DEFAULT_ISD = 1732             # m between tower sites; other layouts: --isd
APP_START_AFTER_DEPART = 2.0   # s after car[k] appears in Simu5G (CbrSender's startTime is relative to that)
APP_STOP_BEFORE_ARRIVAL = 1.0  # s: stop sending before the car leaves the simulation
END_MARGIN = 2.0               # s after the last arrival


def layout(isd: int) -> dict:
    """Names used for one tower layout (m between sites). export_traces.py uses the same function."""
    old = isd == DEFAULT_ISD     # the first layout keeps its names without a suffix
    return {"config": "Paper1732" if old else f"Isd{isd}",             # radio config in omnetpp.ini
            "network": f"ColomboUniformIsd{isd}",
            "cells": GENERATED / f"uniform_isd{isd}_cells.csv",
            "runs": GENERATED / ("runs" if old else f"runs_isd{isd}"),
            "prefix": "Trace-" if old else f"Trace-isd{isd}-",         # run config and result folder
            "traces": "traces" if old else f"traces_isd{isd}"}         # folder in data/processed/


def wsl_path(p: Path) -> str:
    """Absolute path as seen by SUMO in WSL (D:\\x -> /mnt/d/x); unchanged on Linux."""
    p = p.resolve()
    if os.name == "nt":
        w = PureWindowsPath(p)
        return f"/mnt/{w.drive[0].lower()}/" + "/".join(w.parts[1:])
    return p.as_posix()


def ambulances(seed_dir: Path):
    """Ambulances in departure order with their arrival time (task 3's SUMO check run)."""
    routes = ET.parse(seed_dir / "ambulances.rou.xml").getroot()
    deps = sorted(((float(v.get("depart")), v.get("id")) for v in routes.iter("vehicle")))
    tripinfo = seed_dir / "tripinfo.xml"
    if not tripinfo.exists():
        sys.exit(f"{tripinfo} missing: run make_ambulance_trips.py with --run first")
    arr = {t.get("id"): float(t.get("arrival")) for t in ET.parse(tripinfo).getroot().iter("tripinfo")}
    missing = [i for _, i in deps if arr.get(i, -1) <= 0]
    if missing:
        sys.exit(f"{seed_dir}: ambulances without arrival in tripinfo.xml: {missing}")
    return [{"car": k, "id": i, "depart": d, "arrival": arr[i]} for k, (d, i) in enumerate(deps)]


def make_run(level: str, seed: int, lay: dict) -> Path:
    seed_dir = TRIPS_DIR / level / f"seed{seed}"
    if not seed_dir.exists():
        sys.exit(f"{seed_dir} missing: make_ambulance_trips.py --seeds {seed} --out {TRIPS_DIR / level} --run")
    name = f"{level}-s{seed}"
    out = lay["runs"] / name
    out.mkdir(parents=True, exist_ok=True)
    amb = ambulances(seed_dir)

    # --- SUMO -------------------------------------------------------------------------------------
    shutil.copy(NET_FILE, out / "colombo.net.xml")
    for f in ("ambulances.rou.xml", "background.rou.xml"):
        shutil.copy(seed_dir / f, out / f)
    cfg = ET.parse(seed_dir / "trips.sumocfg").getroot()
    end = cfg.find("time/end").get("value")
    sublane = cfg.find("processing/lateral-resolution")
    ids = ",".join(a["id"] for a in amb)
    (out / "colombo.sumocfg").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by scripts/sim/make_trace_runs.py from {seed_dir.relative_to(SIM_DIR.parent).as_posix()}/trips.sumocfg. Do not edit. -->
<configuration>
    <input>
        <net-file value="colombo.net.xml"/>
        <route-files value="ambulances.rou.xml,background.rou.xml"/>
    </input>
    <time><begin value="0"/><end value="{end}"/><step-length value="1"/></time>
    <random_number><seed value="{seed}"/></random_number>
    <processing>{'' if sublane is None else f'<lateral-resolution value="{sublane.get("value")}"/>'}</processing>
    <output><fcd-output value="{wsl_path(out / 'fcd.xml')}"/></output>
    <fcd_device><device.fcd.explicit value="{ids}"/><device.fcd.period value="1"/></fcd_device>
    <report><no-step-log value="true"/><no-warnings value="true"/></report>
</configuration>
""", encoding="utf-8")
    (out / "launchd.xml").write_text("""<?xml version="1.0"?>
<!-- Files that Veins sends to veins_launchd (generated by scripts/sim/make_trace_runs.py). -->
<launch>
    <copy file="colombo.net.xml"/>
    <copy file="ambulances.rou.xml"/>
    <copy file="background.rou.xml"/>
    <copy file="colombo.sumocfg" type="config"/>
</launch>
""", encoding="utf-8")

    # --- Simu5G -----------------------------------------------------------------------------------
    limit = max(a["arrival"] for a in amb) + END_MARGIN
    ini = [f"# Generated by scripts/sim/make_trace_runs.py --levels {level} --seeds {seed}. Do not edit.",
           f"# {len(amb)} ambulances from {seed_dir.relative_to(SIM_DIR.parent).as_posix()}; network and radio: "
           f"{lay['config']}.", "",
           f"[Config {lay['prefix']}{name}]",
           f"extends = {lay['config']}",
           f'description = "Task 4 traces: {len(amb)} ambulances, traffic {level}, seed {seed}, {lay["config"]} network"',
           f"network = generated.{lay['network']}   # set here: Veins reads the SUMO files from this folder",
           'repeat = 1',
           f"seed-set = {seed}",
           f"sim-time-limit = {limit:g}s",
           '*.veinsManager.launchConfig = xmldoc("launchd.xml")',
           '*.veinsManager.moduleType = "ambulance=simu5g.nodes.NrCar *=0"   # only ambulances get 5G',
           '*.veinsManager.moduleName = "ambulance=car *=0"',
           "",
           "# one light downlink stream per ambulance, as EXP-002 (100 B every 20 ms)",
           f"*.server.numApps = {len(amb)}",
           '*.server.app[*].typename = "CbrSender"',
           "*.server.app[*].packetSize = 100B",
           "*.server.app[*].samplingTime = 0.02s",
           "*.server.app[*].destPort = 3000",
           "*.server.app[*].localPort = 3088 + ancestorIndex(0)"]
    for a in amb:
        s = f"*.server.app[{a['car']}]"
        ini += [f"# car[{a['car']}] = {a['id']}: depart {a['depart']:g} s, arrival {a['arrival']:g} s",
                f'{s}.destAddress = "car[{a["car"]}]"',
                # CbrSender waits until car[k] exists, then counts startTime from that moment
                # (relative), while finishTime is compared with the absolute simulation time.
                f"{s}.startTime = {APP_START_AFTER_DEPART:g}s",
                f"{s}.finishTime = {a['arrival'] - APP_STOP_BEFORE_ARRIVAL:g}s"]
    (out / "run.ini").write_text("\n".join(ini) + "\n", encoding="utf-8")

    with open(out / "ambulances.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["car", "id", "depart", "arrival"])
        w.writeheader()
        w.writerows(amb)
    print(f"[ok] {name}: {len(amb)} ambulances, sim-time-limit {limit:g} s -> {out}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--levels", nargs="+", default=["offpeak", "peak"], help="traffic levels (folders under trips/)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--isd", type=int, default=DEFAULT_ISD, help="tower layout: m between sites (1732 or 800)")
    args = ap.parse_args()
    lay = layout(args.isd)
    if not lay["cells"].exists():
        sys.exit(f"{lay['cells']} missing: run make_simu5g_cells.py for this layout first (docs/data.md section 5)")
    if not NET_FILE.exists():
        sys.exit(f"{NET_FILE} missing: run scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1")
    for level in args.levels:
        if not re.fullmatch(LEVEL_NAME, level):
            sys.exit(f"level name must be letters, digits or _ only: {level}")
        for seed in args.seeds:
            make_run(level, seed, lay)


if __name__ == "__main__":
    main()
