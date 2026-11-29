"""Drive one test ambulance to the National Hospital (Gate 1) in the Colombo SUMO network.

Phase 0 check (task B4): the hospital gate can be reached, and an ambulance arrives there.
The ambulance starts on the road nearest to the study-area corner that is farthest from the
gate (by route length) and drives among the normal test traffic from build_sumo_net.py.

Requires: scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1 (run first)

Outputs (git-ignored)
  results/ambulance_test/ambulance_trace.csv   one row per second: t, lat, lon, speed, edge
  results/ambulance_test/ambulance_route.png   route picture

Usage
  python scripts/sumo/test_ambulance.py [--depart 60] [--gui]
"""
import argparse
import csv
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401  (finds SUMO, sets SUMO_HOME)
from mediedge.config import REPO_ROOT, SIM_DIR  # noqa: E402

# --- Values decided in Phase 0 (see docs/data.md §1 "Hospital entrance" and decision 0003) ---
AREA = "colombo"
STUDY_BOX = {"N": 6.9364, "S": 6.9002, "E": 79.8891, "W": 79.8529}
GATE = (6.918915, 79.867364)  # Gate 1, Regent Street (lat, lon)
# SUMO has no hospital driveway (OSM service roads are dropped), so the trip ends on
# Regent Street at the gate: edge id -> position of the gate along that edge (m).
GATE_EDGES = {"390003247#0": 284.0, "-390003247#4": 35.0}


def route_to_gate(net, start_edge):
    """Shortest route from start_edge to the gate, trying both directions of Regent Street."""
    best = None
    for eid, pos in GATE_EDGES.items():
        path, _ = net.getShortestPath(start_edge, net.getEdge(eid), vClass="passenger")
        if path:
            length = sum(e.getLength() for e in path[:-1]) + pos
            if best is None or length < best[0]:
                best = (length, [e.getID() for e in path], pos)
    return best


def farthest_corner_route(net):
    choice = None
    corners = {"NW": (STUDY_BOX["N"], STUDY_BOX["W"]), "NE": (STUDY_BOX["N"], STUDY_BOX["E"]),
               "SW": (STUDY_BOX["S"], STUDY_BOX["W"]), "SE": (STUDY_BOX["S"], STUDY_BOX["E"])}
    for name, (lat, lon) in corners.items():
        x, y = net.convertLonLat2XY(lon, lat)
        for edge, _ in sorted(net.getNeighboringEdges(x, y, 800), key=lambda t: t[1]):
            if edge.allows("passenger"):
                route = route_to_gate(net, edge)
                if route:
                    print(f"  {name} corner: start {edge.getID():<20} route {route[0] / 1000:.2f} km")
                    if choice is None or route[0] > choice[1][0]:
                        choice = (name, route)
                    break
    return choice


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--depart", type=float, default=60.0, help="ambulance departure time in s (default 60)")
    ap.add_argument("--gui", action="store_true", help="watch it in sumo-gui")
    args = ap.parse_args()

    import sumolib
    import traci

    net_file = SIM_DIR / "sumo" / AREA / f"{AREA}.net.xml"
    cfg = SIM_DIR / "sumo" / AREA / f"{AREA}.sumocfg"
    if not net_file.exists():
        sys.exit(f"{net_file} missing: run scripts/sumo/build_sumo_net.py --name {AREA} --lefthand --seed 1 first")
    out_dir = REPO_ROOT / "results" / "ambulance_test"
    out_dir.mkdir(parents=True, exist_ok=True)

    net = sumolib.net.readNet(str(net_file), withInternal=False)
    print("Route from each corner of the study area to Gate 1:")
    corner, (length, edges, arrival_pos) = farthest_corner_route(net)
    print(f"-> farthest: {corner} corner, {length / 1000:.2f} km, ends on {edges[-1]} at {arrival_pos:.0f} m")

    binary = "sumo-gui" if args.gui else "sumo"
    traci.start([os.path.join(os.environ["SUMO_HOME"], "bin", binary), "-c", str(cfg),
                 "--no-step-log", "--no-warnings", "--seed", "1"])
    traci.vehicletype.copy("DEFAULT_VEHTYPE", "ambulance")
    traci.vehicletype.setVehicleClass("ambulance", "emergency")
    traci.vehicletype.setShapeClass("ambulance", "emergency")
    traci.vehicletype.setColor("ambulance", (255, 0, 0, 255))
    traci.route.add("amb_route", edges)
    traci.vehicle.add("amb1", "amb_route", typeID="ambulance", depart=str(args.depart), arrivalPos=str(arrival_pos))

    trace, arrived_at = [], None
    while traci.simulation.getMinExpectedNumber() > 0 and traci.simulation.getTime() < 1800:
        traci.simulationStep()
        t = traci.simulation.getTime()
        if "amb1" in traci.vehicle.getIDList():
            x, y = traci.vehicle.getPosition("amb1")
            lon, lat = traci.simulation.convertGeo(x, y)
            trace.append({"t": t, "lat": round(lat, 6), "lon": round(lon, 6),
                          "speed_mps": round(traci.vehicle.getSpeed("amb1"), 2),
                          "edge": traci.vehicle.getRoadID("amb1")})
        if "amb1" in traci.simulation.getArrivedIDList():
            arrived_at = t
            break
    traci.close()

    if not trace:
        sys.exit("The ambulance never entered the network")
    with open(out_dir / "ambulance_trace.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(trace[0].keys()))
        writer.writeheader()
        writer.writerows(trace)

    end = trace[-1]
    km_lon = 111.32 * math.cos(math.radians(GATE[0]))
    gate_m = 1000 * math.hypot((end["lon"] - GATE[1]) * km_lon, (end["lat"] - GATE[0]) * 110.6)
    if arrived_at is None:
        print(f"\n[!] Ambulance did NOT arrive within 1800 s (last position {gate_m:.0f} m from the gate)")
    else:
        dur = arrived_at - args.depart
        print(f"\n[ok] Arrived: travel time {dur:.0f} s ({dur / 60:.1f} min), avg {length / dur * 3.6:.1f} km/h, "
              f"top {max(r['speed_mps'] for r in trace) * 3.6:.0f} km/h, {gate_m:.0f} m from Gate 1")
    print(f"[ok] trace: {out_dir / 'ambulance_trace.csv'} ({len(trace)} rows)")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 9))
    for e in net.getEdges():
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#ccc", lw=0.5, zorder=1)
    xy = [net.convertLonLat2XY(r["lon"], r["lat"]) for r in trace]
    label = f"Ambulance route ({length / 1000:.1f} km" + (f", {(arrived_at - args.depart) / 60:.1f} min)" if arrived_at else ")")
    ax.plot([p[0] for p in xy], [p[1] for p in xy], color="red", lw=2.5, zorder=3, label=label)
    ax.plot(*xy[0], "o", color="green", ms=12, mec="black", zorder=4, label=f"Start ({corner} corner)")
    ax.plot(*net.convertLonLat2XY(GATE[1], GATE[0]), "P", color="red", ms=16, mec="black", zorder=5,
            label="Gate 1 (Regent Street)")
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower right")
    ax.set_title("Test ambulance to the National Hospital (SUMO, Colombo network)")
    fig.savefig(out_dir / "ambulance_route.png", dpi=110, bbox_inches="tight")
    print(f"[ok] picture: {out_dir / 'ambulance_route.png'}")


if __name__ == "__main__":
    main()
