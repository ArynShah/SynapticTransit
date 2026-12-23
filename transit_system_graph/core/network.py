"""Data-driven transit network loader backed by NetworkX."""

from dataclasses import dataclass, field
import json
import os
from typing import Dict, List, Optional, Tuple
import networkx as nx

from config import systems_dir

Edge = Tuple[str, str]
Point = Tuple[float, float]


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert '#RRGGBB' hex string into an (R, G, B) tuple."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (120, 140, 180)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


@dataclass
class LineSpec:
    id: str
    name: str
    short: str
    color: Tuple[int, int, int]
    hex_color: str
    stations: List[str]
    edges: List[Edge] = field(default_factory=list)
    curves: Dict[Edge, Point] = field(default_factory=dict)


@dataclass
class TransitNetwork:
    id: str
    name: str
    city: str
    currency: str
    ticket_price: float
    cost_per_vehicle: float
    default_capacity: int
    base_spawn_rate: int
    graph: nx.Graph
    stations: List[str]
    pos: Dict[str, Point]
    zones: Dict[str, str]
    core_nodes: List[str]
    downtown_nodes: List[str]
    suburb_nodes: List[str]
    lines: Dict[str, LineSpec]
    line_order: List[str]
    edges: List[Edge]
    edge_to_lines: Dict[Edge, List[str]]
    station_to_lines: Dict[str, List[str]]
    interchanges: set
    bounds: Tuple[float, float, float, float]

    @property
    def all_curve_controls(self) -> Dict[Edge, Point]:
        out: Dict[Edge, Point] = {}
        for line in self.lines.values():
            out.update(line.curves)
        return out


def discover_systems() -> List[Dict[str, str]]:
    """Scan data/systems/*.json and return lightweight metadata list."""
    directory = systems_dir()
    found: List[Dict[str, str]] = []
    if not os.path.isdir(directory):
        return found
    for fname in sorted(os.listdir(directory)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(directory, fname)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            found.append({
                "id": raw.get("id", os.path.splitext(fname)[0]),
                "name": raw.get("name", fname),
                "city": raw.get("city", ""),
                "path": path,
            })
        except Exception as exc:
            print(f"[network] Failed reading {path}: {exc}")
    # Keep TTC first if present for a familiar default
    found.sort(key=lambda item: (0 if item["id"] == "ttc" else 1, item["name"]))
    return found


def load_network(path_or_id: str) -> TransitNetwork:
    """Load a TransitNetwork from a JSON file path or system id."""
    if os.path.isfile(path_or_id):
        path = path_or_id
    else:
        path = os.path.join(systems_dir(), f"{path_or_id}.json")
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    graph = nx.Graph()
    pos: Dict[str, Point] = {}
    zones: Dict[str, str] = {}
    stations: List[str] = []

    for name, meta in raw["stations"].items():
        stations.append(name)
        pos[name] = (float(meta["pos"][0]), float(meta["pos"][1]))
        zones[name] = meta.get("zone", "suburb")
        graph.add_node(name, zone=zones[name], pos=pos[name])

    core_nodes = [s for s in stations if zones[s] == "core"]
    downtown_nodes = [s for s in stations if zones[s] in ("core", "downtown")]
    suburb_nodes = [s for s in stations if zones[s] == "suburb"]
    if not core_nodes:
        core_nodes = downtown_nodes or stations
    if not downtown_nodes:
        downtown_nodes = stations
    if not suburb_nodes:
        suburb_nodes = stations

    lines: Dict[str, LineSpec] = {}
    line_order: List[str] = []
    edges_set = set()
    edge_to_lines: Dict[Edge, List[str]] = {}
    station_to_lines: Dict[str, List[str]] = {s: [] for s in stations}

    for line_raw in raw["lines"]:
        lid = line_raw["id"]
        line_stations = list(line_raw["stations"])
        curves: Dict[Edge, Point] = {}
        for c in line_raw.get("curves", []):
            key = tuple(sorted((c["from"], c["to"])))
            curves[key] = (float(c["control"][0]), float(c["control"][1]))

        line_edges: List[Edge] = []
        for s in line_stations:
            if s in station_to_lines and lid not in station_to_lines[s]:
                station_to_lines[s].append(lid)

        for i in range(len(line_stations) - 1):
            u, v = line_stations[i], line_stations[i + 1]
            edge: Edge = tuple(sorted((u, v)))
            line_edges.append(edge)
            edges_set.add(edge)
            graph.add_edge(u, v)
            edge_to_lines.setdefault(edge, [])
            if lid not in edge_to_lines[edge]:
                edge_to_lines[edge].append(lid)

        spec = LineSpec(
            id=lid,
            name=line_raw.get("name", lid),
            short=str(line_raw.get("short", lid)),
            color=hex_to_rgb(line_raw.get("color", "#38BDF8")),
            hex_color=line_raw.get("color", "#38BDF8"),
            stations=line_stations,
            edges=line_edges,
            curves=curves,
        )
        lines[lid] = spec
        line_order.append(lid)

    interchanges = {s for s, l_ids in station_to_lines.items() if len(l_ids) >= 2}
    edges = sorted(edges_set)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    bounds = (min(xs), min(ys), max(xs), max(ys))

    return TransitNetwork(
        id=raw["id"],
        name=raw["name"],
        city=raw.get("city", ""),
        currency=raw.get("currency", "$"),
        ticket_price=float(raw.get("ticket_price", 3.25)),
        cost_per_vehicle=float(raw.get("cost_per_vehicle", 100)),
        default_capacity=int(raw.get("default_capacity", 150)),
        base_spawn_rate=int(raw.get("base_spawn_rate", 45)),
        graph=graph,
        stations=stations,
        pos=pos,
        zones=zones,
        core_nodes=core_nodes,
        downtown_nodes=downtown_nodes,
        suburb_nodes=suburb_nodes,
        lines=lines,
        line_order=line_order,
        edges=edges,
        edge_to_lines=edge_to_lines,
        station_to_lines=station_to_lines,
        interchanges=interchanges,
        bounds=bounds,
    )
