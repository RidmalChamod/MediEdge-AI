"""Road graph for the decision engine: route to Gate 1, ETA and the roads ahead (task 5, #44, decision 0014).

Uses SUMO's own network (sim/sumo/colombo/colombo.net.xml) through sumolib, so road IDs are the same as in the
simulation and in the trace column `road_id`. The route is the same shortest path the trip generator used
(route_to_gate below, shared with scripts/sumo/test_ambulance.py and make_ambulance_trips.py).

    from mediedge.road_graph import RoadGraph
    g = RoadGraph()
    g.route("-386048812#4")                      # (["-386048812#4", ..., "390003247#0"], 1234.5 m)
    g.eta("-386048812#4", pos_m=40.0)            # seconds to Gate 1
    g.ahead("-386048812#4", 40.0, horizon_s=60)  # [("-386048812#4", 0.0), ("50061483#4", 6.2), ...]

Junctions: SUMO puts a car inside a junction on an internal edge (ID starting with ':', e.g. ':12345_0'; 16.6 % of
trace rows). Those are mapped to the road the car is driving into, at position 0.

Travel time: per road, length / speed. Speeds come from data/processed/road_speeds.csv (speeds ambulances drove in
the task 4 traces, made by scripts/sim/make_road_speeds.py); without that file, the speed limit capped at the
ambulance's top speed. `speeds` overrides single roads.

Towers: data/processed/road_cells.csv (scripts/sim/make_road_cells.py) gives the cell and site that usually serve
each road in the traces, so the roads ahead become the tower ahead:

    g.cell_of("-386048812#4")                                # {"cell_id": "M03-1", "site_id": "M03", ...}
    g.next_site_change("-386048812#4", 40.0, "M03")          # (49.3, "50061483#4", "M04") or None
"""
from __future__ import annotations

import csv
import xml.etree.ElementTree as ET
from functools import lru_cache

from mediedge.config import DATA_PROCESSED, SIM_DIR

NET_FILE = SIM_DIR / "sumo" / "colombo" / "colombo.net.xml"
SPEEDS_FILE = DATA_PROCESSED / "road_speeds.csv"
CELLS_FILE = DATA_PROCESSED / "road_cells.csv"

# Gate 1, Regent Street (docs/data.md §1 "Hospital entrance", decision 0003). SUMO has no hospital driveway, so a
# trip ends on Regent Street at the gate: edge id -> position of the gate along that edge (m).
GATE = (6.918915, 79.867364)  # lat, lon
GATE_EDGES = {"390003247#0": 284.0, "-390003247#4": 35.0}
AMBULANCE_MAX_SPEED = 27.78   # m/s, vType "ambulance" in make_ambulance_trips.py


def route_to_gate(net, start_edge, goal: dict | None = None):
    """Shortest route (by length, vClass passenger) from start_edge to the gate, trying both directions of Regent
    Street. Returns (length_m, [edge ids], gate_pos_m) or None. Used by the trip generator, so the decision engine
    and the simulated ambulances follow the same route. goal: another destination, {edge id: position m}, e.g. the
    second hospital of the hospital-change trips (#111)."""
    best = None
    for eid, pos in (goal or GATE_EDGES).items():
        path, _ = net.getShortestPath(start_edge, net.getEdge(eid), vClass="passenger")
        if path:
            length = sum(e.getLength() for e in path[:-1]) + pos
            if best is None or length < best[0]:
                best = (length, [e.getID() for e in path], pos)
    return best


def _internal_targets(net_file) -> dict:
    """Internal (junction) edge id -> the normal edge it leads into, from the net's internal connections."""
    nxt = {}
    for _, el in ET.iterparse(net_file, events=("end",)):
        if el.tag == "connection":
            frm = el.get("from")
            if frm.startswith(":"):
                nxt[frm] = el.get("to")
        el.clear()
    out = {}
    for frm in nxt:
        to, seen = nxt[frm], {frm}
        while to.startswith(":") and to in nxt and to not in seen:   # long junctions: internal -> internal
            seen.add(to)
            to = nxt[to]
        if not to.startswith(":"):
            out[frm] = to
    return out


class RoadGraph:
    def __init__(self, net_file=NET_FILE, speeds_file=SPEEDS_FILE, speeds: dict | None = None,
                 cells_file=CELLS_FILE, cells=None, goal: dict | None = None):
        """speeds_file=None: speed limits only. cells_file=None: no road -> cell map unless `cells` is given
        (a DataFrame or list of dicts with the road_cells.csv columns; used to fit and check). goal: destination
        {edge id: position m} instead of Gate 1 (route, eta and ahead all lead there)."""
        self.goal = goal
        import sumolib  # imported here so `import mediedge` works without SUMO installed
        self.net = sumolib.net.readNet(str(net_file), withInternal=False)
        self.internal = _internal_targets(str(net_file))
        # travel speed per road (m/s): limits first, then the measured table if present, then single overrides
        self.speeds = {e.getID(): min(e.getSpeed(), AMBULANCE_MAX_SPEED) for e in self.net.getEdges()}
        if speeds_file is not None and speeds_file.exists():
            with open(speeds_file, newline="", encoding="utf-8") as f:
                self.speeds.update({r["road_id"]: float(r["speed_mps"]) for r in csv.DictReader(f)})
        if speeds:
            self.speeds.update(speeds)
        # road -> {"cell_id", "site_id", "cell_share", "site_share", "seconds", "trips", "source"}
        self.cells = {}
        if cells_file is not None and cells_file.exists():
            with open(cells_file, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    for k in ("cell_share", "site_share"):
                        r[k] = float(r[k]) if r[k] else None     # None: road not driven, values from nearest road
                    r["seconds"], r["trips"] = int(r["seconds"]), int(r["trips"])
                    self.cells[r["road_id"]] = r
        if cells is not None:
            rows = cells.to_dict("records") if hasattr(cells, "to_dict") else cells
            self.cells.update({r["road_id"]: r for r in rows})
        self._route = lru_cache(maxsize=None)(self._route_uncached)

    # --- position -------------------------------------------------------------------------------------------
    def normal_edge(self, road_id: str, pos_m: float = 0.0) -> tuple[str, float]:
        """Map a junction (internal) edge to the road it leads into, at position 0; normal roads unchanged."""
        if road_id.startswith(":"):
            if road_id not in self.internal:
                raise KeyError(f"junction edge {road_id} has no outgoing road")
            return self.internal[road_id], 0.0
        return road_id, pos_m

    def position_from_utm(self, road_id: str, utm_x: float, utm_y: float) -> float:
        """Position along the road (m) from a trace row's UTM position (traces have no SUMO `pos` column).
        Junction edges give 0 (normal_edge() puts the car at the start of the road it drives into)."""
        if road_id.startswith(":"):
            return 0.0
        off_x, off_y = self.net.getLocationOffset()
        lane = self.net.getEdge(road_id).getLanes()[0]
        pos, _ = lane.getClosestLanePosAndDist((utm_x + off_x, utm_y + off_y))
        return pos

    # --- route and timing -----------------------------------------------------------------------------------
    def _route_uncached(self, edge_id: str):
        r = route_to_gate(self.net, self.net.getEdge(edge_id), self.goal)
        if r is None:
            raise ValueError(f"no route from {edge_id} to {'the goal' if self.goal else 'Gate 1'}")
        length, edges, gate_pos = r
        return tuple(edges), length, gate_pos

    def route(self, road_id: str) -> tuple[list[str], float]:
        """Roads from road_id (its start) to Gate 1, and the route length (m)."""
        edge, _ = self.normal_edge(road_id)
        edges, length, _ = self._route(edge)
        return list(edges), length

    def _legs(self, road_id: str, pos_m: float):
        """(edge, metres still to drive on it) along the route, from the current position to the gate."""
        edge, pos = self.normal_edge(road_id, pos_m)
        edges, _, gate_pos = self._route(edge)
        for i, e in enumerate(edges):
            start = pos if i == 0 else 0.0
            end = gate_pos if i == len(edges) - 1 else self.net.getEdge(e).getLength()
            yield e, max(end - start, 0.0)

    def eta(self, road_id: str, pos_m: float = 0.0) -> float:
        """Seconds until Gate 1 from this road and position."""
        return sum(d / self.speeds[e] for e, d in self._legs(road_id, pos_m))

    def ahead(self, road_id: str, pos_m: float = 0.0, horizon_s: float = 60.0) -> list[tuple[str, float]]:
        """Roads on the route that the ambulance reaches within horizon_s: [(road, seconds until it gets there)].
        The current road comes first with 0 s."""
        out, t = [], 0.0
        for e, d in self._legs(road_id, pos_m):
            if t > horizon_s:
                break
            out.append((e, round(t, 1)))
            t += d / self.speeds[e]
        return out

    # --- towers ---------------------------------------------------------------------------------------------
    def cell_of(self, road_id: str) -> dict:
        """Cell and site that usually serve this road (road_cells.csv row; junctions: the road they lead into)."""
        edge, _ = self.normal_edge(road_id)
        if edge not in self.cells:
            raise KeyError(f"no cell for road {edge}: road_cells.csv missing or not loaded")
        return self.cells[edge]

    def next_site_change(self, road_id: str, pos_m: float, current_site: str,
                         horizon_s: float = 120.0) -> tuple[float, str, str] | None:
        """First road ahead on the route whose usual site differs from current_site:
        (seconds until the ambulance gets there, road, new site), or None within horizon_s."""
        for e, t in self.ahead(road_id, pos_m, horizon_s):
            site = self.cell_of(e)["site_id"]
            if site != current_site:
                return t, e, site
        return None
