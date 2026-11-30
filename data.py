"""Files <-> graph, and the edits you can make to a graph.

nodes.csv : code, name
edges.csv : u, v, distance_km      one row per pair of airports with a direct flight

The distance is the weight of the edge. It is read from the file, not computed.

Every edit function returns a NEW graph and leaves the one you passed in untouched,
so you can always go back to the original. Bad input raises DataError.
"""
import csv

import networkx as nx
import pandas as pd


class DataError(Exception):
    """Raised when the input files are inconsistent."""


def _require_columns(df: pd.DataFrame, needed: list, filename: str) -> None:
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise DataError(f"{filename}: missing column(s) {missing}")


def load_graph(nodes_path: str, edges_path: str) -> nx.Graph:
    """Graph with airport codes as nodes and distances (km) as edge 'weight'."""
    nodes = pd.read_csv(nodes_path, dtype=str, keep_default_na=False)
    edges = pd.read_csv(edges_path, dtype=str, keep_default_na=False)
    _require_columns(nodes, ["code"], nodes_path)
    _require_columns(edges, ["u", "v", "distance_km"], edges_path)

    G = nx.Graph()
    for row in nodes.itertuples(index=False):
        code = row.code.strip()
        if code in G:
            raise DataError(f"{nodes_path}: duplicate airport code {code}")
        G.add_node(code, name=getattr(row, "name", code))

    for row in edges.itertuples(index=False):
        u, v = row.u.strip(), row.v.strip()
        if u not in G or v not in G:
            raise DataError(f"{edges_path}: unknown airport code in {u}-{v}")
        if u == v:
            raise DataError(f"{edges_path}: self-loop {u}-{v}")
        if G.has_edge(u, v):
            raise DataError(f"{edges_path}: duplicate edge {u}-{v}")
        try:
            distance = float(row.distance_km)
        except ValueError:
            raise DataError(f"{edges_path}: distance for {u}-{v} is not a number: '{row.distance_km}'")
        if distance <= 0:
            raise DataError(f"{edges_path}: distance for {u}-{v} must be positive")
        G.add_edge(u, v, weight=distance)
    return G


# ------------------------------------------------------------------ edits
def _clean(code: str) -> str:
    return str(code).strip().upper()


def _require_airport(G: nx.Graph, code: str) -> None:
    if code not in G:
        raise DataError(f"unknown airport code {code}")


def remove_airports(G: nx.Graph, codes) -> nx.Graph:
    """Graph without these airports. Their routes disappear with them."""
    codes = [_clean(c) for c in codes]
    for code in codes:
        _require_airport(G, code)
    H = G.copy()
    H.remove_nodes_from(codes)
    return H


def add_airport(G: nx.Graph, code: str, name: str = "") -> nx.Graph:
    """Graph with one more airport and no routes yet."""
    code = _clean(code)
    if not code:
        raise DataError("airport code is empty")
    if code in G:
        raise DataError(f"airport {code} already exists")
    H = G.copy()
    H.add_node(code, name=name.strip() or code)
    return H


def add_route(G: nx.Graph, u: str, v: str, distance_km: float) -> nx.Graph:
    """Graph with one more route (a direct flight) between two existing airports."""
    u, v = _clean(u), _clean(v)
    _require_airport(G, u)
    _require_airport(G, v)
    if u == v:
        raise DataError(f"a route needs two different airports ({u}-{v})")
    if G.has_edge(u, v):
        raise DataError(f"route {u}-{v} already exists")
    try:
        distance = float(distance_km)
    except (TypeError, ValueError):
        raise DataError(f"distance for {u}-{v} is not a number: '{distance_km}'")
    if distance <= 0:
        raise DataError(f"distance for {u}-{v} must be positive")
    H = G.copy()
    H.add_edge(u, v, weight=distance)
    return H


def remove_route(G: nx.Graph, u: str, v: str) -> nx.Graph:
    """Graph without one route. Both airports stay."""
    u, v = _clean(u), _clean(v)
    if not G.has_edge(u, v):
        raise DataError(f"there is no route {u}-{v}")
    H = G.copy()
    H.remove_edge(u, v)
    return H


def save_graph(G: nx.Graph, nodes_path: str, edges_path: str) -> None:
    """Write the graph back to the two CSV files, so an edited network can be reused."""
    with open(nodes_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "name"])
        for code in sorted(G):
            w.writerow([code, G.nodes[code].get("name", code)])
    with open(edges_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["u", "v", "distance_km"])
        for u, v, d in sorted(G.edges(data=True), key=lambda e: tuple(sorted(e[:2]))):
            a, b = sorted((u, v))
            w.writerow([a, b, f"{d['weight']:g}"])
