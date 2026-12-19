"""Turn a tower layout (task 1) into Simu5G gNBs for the Colombo scenario (task 2, #41).

Reads a site list from scripts/sim/tower_layout.py, keeps the sites within --radius metres of the test
ambulance route, and writes one gNB per cell (sector) into sim/omnetpp/colombo/generated/:

  <layout>.ned        network Colombo<Layout>: gNBs + UPF + router + server + Veins manager. X2 links: none by
                      default (handover without data forwarding); --x2 neighbours: a neighbour list (own-site
                      sectors + per layer the K nearest macro / small cells), but INET's IP setup gets very slow
  <layout>.ini        per-gNB settings, included by the [Config Hetnet] / [Config Uniform] sections of omnetpp.ini
  <layout>_cells.csv  gNB index <-> cell ID (macCellId, cell_id, site, type, OMNeT++ x/y/z, txAngle)
  <layout>_map.png    the selected cells and their sector directions on the route

Per cell (values from the site list = decisions 0005 / 0008):
  position   lat/lon -> SUMO x,y (net projection) -> OMNeT++ (Veins: x + margin, height - y + margin)
  height z   antenna height - 1.5 m (UE height): Simu5G measures 3D distance from z, and Veins cars are at z = 0
  sector     txDirection = ANISOTROPIC, txAngle = (azimuth - 90) mod 360
             (azimuth: clockwise from north; Simu5G: angle from +x towards +y, and OMNeT++ y points south)
  radio      UMa / UMi scenario and nodebHeight on the gNB's own channel model (needs the per-BS radio patch,
             docs/setup.md 2b); transmit power; small cells marked microCell
  antenna    gain 18 dBi for macro and small cells (Simu5G default antennGainEnB = TR 38.901; decision 0010),
             so nothing is written
  load       --bg-ues N: N Simu5G background UEs per cell (default 0 = none), at random fixed positions in the
             cell's own sector (+-60 deg of the azimuth, uniform over the area, macro 35-250 m, small cell 10-100 m
             from the site). They use the cell's resource blocks, so they load it and interfere with neighbours.
             Their traffic (how much load) is set in omnetpp.ini, not here.

Usage
  python scripts/sim/make_simu5g_cells.py --layout hetnet  [--radius 500] [--x2 none|neighbours] [--bg-ues N]
  python scripts/sim/make_simu5g_cells.py --layout uniform [--radius 500] [--bg-ues N]
  python scripts/sim/make_simu5g_cells.py --layout uniform --tag _isd1732 --macro-isd 1732 --radius 1000 --bg-ues 3
      # macro-only test set: reads towers_uniform_isd1732.csv, writes generated/uniform_isd1732.* and
      # network ColomboUniformIsd1732

Needs: sim/sumo/colombo/colombo.net.xml (scripts/sumo/build_sumo_net.py) and data/processed/towers_<layout>.csv.
"""
import argparse
import csv
import math
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _bootstrap  # noqa: E402,F401
from mediedge.config import DATA_PROCESSED, SIM_DIR  # noqa: E402

SCENARIO_DIR = SIM_DIR / "omnetpp" / "colombo"
NET_FILE = SIM_DIR / "sumo" / "colombo" / "colombo.net.xml"
ROUTE_FILE = SCENARIO_DIR / "ambulance.rou.xml"
VEINS_MARGIN = 25.0      # TraCIScenarioManager.margin default (Veins 5.4)
UE_HEIGHT = 1.5          # m, Simu5G ueHeight default = TR 38.901 UE height
SIMU5G_SCENARIO = {"UMa": "URBAN_MACROCELL", "UMi": "URBAN_MICROCELL"}
# background UEs: distance from the site (m): min = TR 38.901 Table 7.2-1 minimum BS-UE distance (UMa 35 m,
# UMi 10 m), max = half the inter-site distance (UMa 500 m, UMi 200 m); sector = +-60 deg (3 sectors per site)
BG_UE_DIST = {"macro": (35.0, 250.0), "small": (10.0, 100.0)}
BG_UE_SECTOR_HALF_DEG = 60.0


def route_points(net, step=20.0):
    """Points every ~step m along the test ambulance route (SUMO x, y)."""
    edges = ET.parse(ROUTE_FILE).find("route").get("edges").split()
    shape = [p for e in edges for p in net.getEdge(e).getShape()]
    pts = []
    for a, b in zip(shape, shape[1:]):
        n = max(1, int(math.dist(a, b) // step))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return pts + [shape[-1]]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--layout", required=True, choices=["hetnet", "uniform"])
    ap.add_argument("--radius", type=float, default=500.0, help="keep sites within this distance of the route (m)")
    ap.add_argument("--x2", choices=["none", "neighbours"], default="none",
                    help="none (default): no X2 links, handover without data forwarding (needs the X2-optional "
                         "patch); neighbours: X2 neighbour list (slow IP setup, see docs)")
    ap.add_argument("--x2-macro", type=int, default=6,
                    help="X2 neighbour list: K nearest macro cells of other sites per cell")
    ap.add_argument("--x2-small", type=int, default=4,
                    help="X2 neighbour list: K nearest small cells of other sites per cell")
    ap.add_argument("--x2-dist", type=float, default=1000.0, help="no X2 neighbour farther than this (m)")
    ap.add_argument("--bg-ues", type=int, default=0,
                    help="background UEs per cell (load; their traffic is set in omnetpp.ini). Default 0: none")
    ap.add_argument("--bg-seed", type=int, default=1, help="random seed for the background UE positions")
    ap.add_argument("--tag", default="", help="tower file suffix from tower_layout.py --tag, e.g. _isd1732")
    ap.add_argument("--macro-isd", type=float, default=500.0,
                    help="macro ISD of the layout, m: background UEs of macro cells up to ISD/2 from the site")
    args = ap.parse_args()
    BG_UE_DIST["macro"] = (BG_UE_DIST["macro"][0], args.macro_isd / 2)
    stem = f"{args.layout}{args.tag}"  # output file stem

    import sumolib

    if not NET_FILE.exists():
        sys.exit(f"{NET_FILE} missing: run scripts/sumo/build_sumo_net.py --name colombo --lefthand --seed 1")
    towers_csv = DATA_PROCESSED / f"towers_{stem}.csv"
    if not towers_csv.exists():
        sys.exit(f"{towers_csv} missing: run scripts/sim/tower_layout.py (docs/data.md section 5)")

    net = sumolib.net.readNet(str(NET_FILE), withInternal=False)
    (xmin, ymin), (xmax, ymax) = net.getBBoxXY()
    play_x, play_y = xmax - xmin + 2 * VEINS_MARGIN, ymax - ymin + 2 * VEINS_MARGIN
    route = route_points(net)

    # --- select cells ------------------------------------------------------------------------
    cells, site_xy = [], {}
    for r in csv.DictReader(open(towers_csv, encoding="utf-8")):
        sx, sy = net.convertLonLat2XY(float(r["lon"]), float(r["lat"]))
        if min(math.dist((sx, sy), p) for p in route) > args.radius:
            continue
        site_xy[r["site_id"]] = (sx, sy)
        cells.append({
            "cell_id": r["cell_id"], "site_id": r["site_id"], "type": r["type"], "scenario": r["scenario"],
            "tech": r["tech"],
            "x": sx - xmin + VEINS_MARGIN, "y": (ymax - ymin) - (sy - ymin) + VEINS_MARGIN,
            "z": float(r["height_m"]) - UE_HEIGHT, "height": float(r["height_m"]),
            "power": float(r["tx_power_dbm"]), "azimuth": float(r["azimuth_deg"]),
            "txangle": (float(r["azimuth_deg"]) - 90.0) % 360.0,
        })
    if not cells:
        sys.exit("no sites within the radius")
    if any(c["tech"] != "5G" for c in cells):
        print("[!] 4G-only cells in the layout are simulated as 5G (no LTE model yet)")

    # --- X2 links: a neighbour list per cell, like an operator's neighbour relations ----------------
    # every cell: the other sectors of its own site + per layer the K nearest cells of other sites
    # (--x2-macro macro cells, --x2-small small cells; at most --x2-dist away; ties between sectors of
    # one site go to the sector that faces this site best). Per layer, so that a macro cell in a dense
    # small-cell area still has macro neighbours (a single K let small cells fill the whole list).
    # Links are symmetric. Linking every nearby pair makes INET's IP setup far too slow.
    def facing(j, site):  # angle (deg) between cell j's azimuth and the direction from its site to 'site'
        jx, jy = site_xy[cells[j]["site_id"]]
        sx, sy = site_xy[site]
        bearing = math.degrees(math.atan2(sx - jx, sy - jy)) % 360
        return abs((cells[j]["azimuth"] - bearing + 180) % 360 - 180)

    link_set = set()
    for i, ci in enumerate(cells if args.x2 == "neighbours" else []):
        others = {"macro": [], "small": []}
        for j, cj in enumerate(cells):
            if j == i:
                continue
            if cj["site_id"] == ci["site_id"]:
                link_set.add((min(i, j), max(i, j)))
                continue
            d = math.dist(site_xy[ci["site_id"]], site_xy[cj["site_id"]])
            if d <= args.x2_dist:
                others[cj["type"]].append((d, facing(j, ci["site_id"]), j))
        for layer, k in (("macro", args.x2_macro), ("small", args.x2_small)):
            for _, _, j in sorted(others[layer])[:k]:
                link_set.add((min(i, j), max(i, j)))
    links = sorted(link_set)
    gate_count = [0] * len(cells)
    peers = [[] for _ in cells]  # per gNB, in x2 gate order: (peer index, peer's gate index)
    for i, j in links:
        gi, gj = gate_count[i], gate_count[j]
        peers[i].append((j, gj))
        peers[j].append((i, gi))
        gate_count[i] += 1
        gate_count[j] += 1

    out = SCENARIO_DIR / "generated"
    out.mkdir(exist_ok=True)
    network = f"Colombo{args.layout.capitalize()}{args.tag.title().replace('_', '')}"
    header = (f"Generated by scripts/sim/make_simu5g_cells.py --layout {args.layout} --tag '{args.tag}' "
              f"--macro-isd {args.macro_isd:g} --radius {args.radius:g} "
              f"--x2 {args.x2} --x2-macro {args.x2_macro} --x2-small {args.x2_small} --x2-dist {args.x2_dist:g} "
              f"--bg-ues {args.bg_ues} --bg-seed {args.bg_seed}: "
              f"{len(site_xy)} sites, {len(cells)} cells, {len(links)} X2 links, "
              f"{args.bg_ues * len(cells)} background UEs. "
              f"Do not edit.")

    # --- NED -----------------------------------------------------------------------------------------
    ned = [f"// {header}", "// Same structure as ../Colombo.ned (based on Simu5G nr/cars), gNBs from the tower layout.", "",
           "package generated;  // folder name below the scenario's NED root", "",
           "import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;",
           "import inet.networklayer.ipv4.RoutingTableRecorder;",
           "import inet.node.inet.Router;", "import inet.node.inet.StandardHost;", "import inet.node.ethernet.Eth10G;",
           "import simu5g.world.radio.LteChannelControl;",
           "import simu5g.common.carrierAggregation.CarrierAggregation;", "import simu5g.nodes.Upf;",
           "import simu5g.common.binder.Binder;", "import simu5g.stack.d2d.binder.D2dBinder;",
           "import simu5g.corenetwork.bearerConfigurator.BearerConfigurator;",
           "import simu5g.corenetwork.coreControl.CoreControl;", "import simu5g.nodes.gNodeB;",
           "import simu5g.nodes.NrCar;", "import org.car2x.veins.subprojects.veins_inet.VeinsInetManager;", "",
           f"network {network}", "{", "    parameters:",
           "        **.cellularNic.hasSdap = default(true);",
           "        double playgroundSizeX @unit(m);", "        double playgroundSizeY @unit(m);",
           "        double playgroundSizeZ @unit(m);",
           f'        @display("bgb={play_x:.0f},{play_y:.0f};bgg=500,0,grey95");',
           "    submodules:"]
    for k, (name, typ) in enumerate([("routingRecorder", "RoutingTableRecorder"),
                                     ("configurator", "Ipv4NetworkConfigurator"),
                                     ("veinsManager", "VeinsInetManager"), ("channelControl", "LteChannelControl"),
                                     ("binder", "Binder"), ("d2dBinder", "D2dBinder"), ("coreControl", "CoreControl"),
                                     ("bearerConfigurator", "BearerConfigurator"),
                                     ("carrierAggregation", "CarrierAggregation")]):
        ned.append(f"        {name}: {typ} {{")
        ned.append(f'            @display("p=-300,{100 + 200 * k};is=s");')
        if name == "configurator":
            # addresses as in Simu5G nr/cars demo.xml
            ned.append("            config = xml(\"<config><interface among='gnb* upf*' address='10.x.x.x' "
                       "netmask='255.255.255.0'/><interface hosts='*' address='192.168.x.x' "
                       "netmask='255.255.255.0'/></config>\");")
        ned.append("        }")
    ned += [f'        server: StandardHost {{ @display("p={play_x + 600:.0f},400;is=n;i=device/server"); }}',
            f'        router: Router {{ @display("p={play_x + 400:.0f},400;i=device/smallrouter"); }}',
            f'        upf: Upf {{ @display("p={play_x + 200:.0f},400"); }}',
            f"        gnb[{len(cells)}]: gNodeB;",
            "        car[0]: NrCar;",
            "    connections allowunconnected:",
            "        server.pppg++ <--> Eth10G <--> router.pppg++;",
            "        router.pppg++ <--> Eth10G <--> upf.dnPppg;",
            f"        for i=0..{len(cells) - 1} {{",
            "            upf.pppg++ <--> Eth10G <--> gnb[i].ppp;",
            "        }"]
    ned += [f"        gnb[{i}].x2++ <--> Eth10G <--> gnb[{j}].x2++;" for i, j in links]
    ned.append("}")
    (out / f"{stem}.ned").write_text("\n".join(ned) + "\n", encoding="utf-8")

    # --- INI -----------------------------------------------------------------------------------------
    # no "network =" line here: Veins looks for the SUMO files in the folder of the file that sets it
    ini = [f"# {header}", f"# network: generated.{network} (set in omnetpp.ini)",
           "*.gnb[*].mobility.initFromDisplayString = false",
           "*.gnb[*].cellularNic.numCarriers = 1",
           '*.gnb[*].cellularNic.channelModel[0].componentCarrierModule = "carrierAggregation.componentCarrier[0]"',
           '*.gnb[*].cellularNic.phy.txDirection = "ANISOTROPIC"',
           "*.gnb[*].x2App[*].server.localPort = 5000 + ancestorIndex(1)", ""]
    bg = "cellularNic.bgTrafficGenerator[0]"
    if args.bg_ues:
        ini += [f"# background UEs: {args.bg_ues} per cell, fixed positions in the cell's sector (traffic: omnetpp.ini)",
                f"*.gnb[*].{bg}.bgUE[*].mobility.initFromDisplayString = false",
                f"*.gnb[*].{bg}.bgUE[*].mobility.initialZ = 0m", ""]
    rng = random.Random(args.bg_seed)
    bg_pts = []
    for i, c in enumerate(cells):
        g = f"*.gnb[{i}]"
        ini.append(f"# gnb[{i}] = {c['cell_id']} ({c['type']}, {c['scenario']}, azimuth {c['azimuth']:g} deg)")
        ini += [f"{g}.macCellId = {i + 1}", f"{g}.macNodeId = {i + 1}",
                f"{g}.mobility.initialX = {c['x']:.1f}m", f"{g}.mobility.initialY = {c['y']:.1f}m",
                f"{g}.mobility.initialZ = {c['z']:.1f}m",
                f"{g}.cellularNic.phy.txAngle = {c['txangle']:g}deg",
                f"{g}.cellularNic.phy.eNodeBTxPower = {c['power']:g}dBm",
                f"{g}.cellularNic.phy.microTxPower = {c['power']:g}dBm",
                f"{g}.cellInfo.microCell = {'true' if c['type'] == 'small' else 'false'}",
                f'{g}.cellularNic.channelModel[0].scenario = "{SIMU5G_SCENARIO[c["scenario"]]}"',
                f"{g}.cellularNic.channelModel[0].nodebHeight = {c['height']:g}m"]
        ini.append(f"{g}.numX2Apps = {len(peers[i])}")
        ini += [f'{g}.x2App[{k}].client.connectAddress = "gnb[{j}]%x2ppp{gj}"' for k, (j, gj) in enumerate(peers[i])]
        if args.bg_ues:
            # uniform over the sector area: distance ~ sqrt(uniform(dmin^2, dmax^2)); angle in Simu5G's convention
            # (from +x towards +y in OMNeT++ coordinates, the same as txAngle); kept inside the playground
            dmin, dmax = BG_UE_DIST[c["type"]]
            ini.append(f"{g}.{bg}.numBgUes = {args.bg_ues}")
            for k in range(args.bg_ues):
                d = math.sqrt(rng.uniform(dmin ** 2, dmax ** 2))
                a = math.radians(c["txangle"] + rng.uniform(-BG_UE_SECTOR_HALF_DEG, BG_UE_SECTOR_HALF_DEG))
                x = min(max(c["x"] + d * math.cos(a), 1.0), play_x - 1.0)
                y = min(max(c["y"] + d * math.sin(a), 1.0), play_y - 1.0)
                ini += [f"{g}.{bg}.bgUE[{k}].mobility.initialX = {x:.1f}m",
                        f"{g}.{bg}.bgUE[{k}].mobility.initialY = {y:.1f}m"]
                bg_pts.append((x - VEINS_MARGIN + xmin, ymax - y + VEINS_MARGIN, c["type"]))  # back to SUMO x, y
        ini.append("")
    (out / f"{stem}.ini").write_text("\n".join(ini), encoding="utf-8")

    # --- mapping CSV ---------------------------------------------------------------------------------
    with open(out / f"{stem}_cells.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["gnb_index", "mac_cell_id", "cell_id", "site_id", "type", "x_m", "y_m", "z_m", "tx_angle_deg"])
        for i, c in enumerate(cells):
            w.writerow([i, i + 1, c["cell_id"], c["site_id"], c["type"], f"{c['x']:.1f}", f"{c['y']:.1f}",
                        f"{c['z']:.1f}", f"{c['txangle']:g}"])

    # --- map -----------------------------------------------------------------------------------------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 9))
    for e in net.getEdges():
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#d8d8d8", lw=0.5, zorder=1)
    ax.plot([p[0] for p in route], [p[1] for p in route], color="red", lw=2.5, zorder=3, label="Ambulance route")
    for c in cells:  # back to SUMO x,y; draw the sector direction from the azimuth
        sx, sy = site_xy[c["site_id"]]
        a = math.radians(c["azimuth"])
        col = "#1f4e9c" if c["type"] == "macro" else "#e67e22"
        ax.annotate("", xy=(sx + 120 * math.sin(a), sy + 120 * math.cos(a)), xytext=(sx, sy),
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.2), zorder=4)
    for typ, col in (("macro", "#1f4e9c"), ("small", "#e67e22")):
        pts = [(x, y) for x, y, t in bg_pts if t == typ]
        if pts:
            ax.scatter(*zip(*pts), s=4, color=col, alpha=0.5, zorder=2,
                       label=f"Background UE ({typ} cell)")
    for sid, (sx, sy) in site_xy.items():
        small = sid.startswith("S")
        ax.plot(sx, sy, "o" if small else "^", color="#e67e22" if small else "#1f4e9c", ms=7 if small else 10,
                mec="black", zorder=5)
        ax.annotate(sid, (sx, sy), xytext=(4, 4), textcoords="offset points", fontsize=7, zorder=6)
    ax.plot([], [], "^", color="#1f4e9c", mec="black", label="Macro site (UMa)")
    ax.plot([], [], "o", color="#e67e22", mec="black", label="Small-cell site (UMi)")
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower left")
    ax.set_title(f"{stem}: {len(site_xy)} sites / {len(cells)} cells within {args.radius:g} m of the route\n"
                 f"(arrows = sector azimuth)")
    fig.savefig(out / f"{stem}_map.png", dpi=100, bbox_inches="tight")

    print(f"[ok] {header}")
    print(f"[ok] wrote {out / (stem + '.ned')}, .ini, _cells.csv, _map.png")


if __name__ == "__main__":
    main()
