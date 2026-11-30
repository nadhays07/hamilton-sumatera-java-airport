"""
Conventions
-----------
* A path is reported once per undirected path: the direction whose first node
  sorts before its last node.
* A circuit is reported once, starting at its smallest node and in the
  direction whose second node sorts before its last node.
* Every Hamilton circuit gives Hamilton paths (delete any one of its edges),
  so circuits are derived from the paths found by a single search.
"""
from dataclasses import dataclass, field
from itertools import combinations

import networkx as nx

Route = tuple  # a tuple of node labels


# ------------------------------------------------------------------ search
def hamilton_paths(G: nx.Graph) -> list:
    """All Hamilton paths of G (backtracking), each undirected path once."""
    n = G.number_of_nodes()
    found = []

    def extend(path: list, used: set) -> None:
        if len(path) == n:
            if n == 1 or path[0] < path[-1]:
                found.append(tuple(path))
            return
        for nxt in sorted(G[path[-1]]):
            if nxt not in used:
                path.append(nxt)
                used.add(nxt)
                extend(path, used)
                path.pop()          # backtrack
                used.discard(nxt)

    for start in sorted(G):
        extend([start], {start})
    return found


def canonical_circuit(route: Route) -> Route:
    i = route.index(min(route))
    rotated = route[i:] + route[:i]
    if rotated[1] > rotated[-1]:
        rotated = (rotated[0],) + tuple(reversed(rotated[1:]))
    return rotated


def circuits_from_paths(G: nx.Graph, paths: list) -> list:
    if G.number_of_nodes() < 3:
        return []
    circuits = {canonical_circuit(p) for p in paths if G.has_edge(p[-1], p[0])}
    return sorted(circuits)


@dataclass
class HamiltonRoutes:
    paths: list
    circuits: list


def find_hamilton_routes(G: nx.Graph) -> HamiltonRoutes:
    paths = hamilton_paths(G)
    return HamiltonRoutes(paths, circuits_from_paths(G, paths))


# ------------------------------------------------- conditions (no search)
@dataclass
class Violation:
    condition: str
    detail: str


@dataclass
class StructuralAnalysis:
    n: int
    degrees: dict
    connected: bool
    circuit_violations: list = field(default_factory=list)   # non-empty => no circuit
    path_violations: list = field(default_factory=list)      # non-empty => no path
    dirac: bool = False
    ore_circuit: bool = False
    ore_path: bool = False


def _components_without(G: nx.Graph, removed: tuple) -> int:
    rest = set(G) - set(removed)
    return nx.number_connected_components(G.subgraph(rest))


def _forced_edge_violation(G: nx.Graph):
    """A degree-2 vertex forces both its edges into any Hamilton circuit.

    Violated if some vertex is forced to take more than two edges, or if the
    forced edges close a cycle that leaves other vertices out.
    """
    n = G.number_of_nodes()
    forced = nx.Graph()
    for v, d in G.degree():
        if d == 2:
            for u in G[v]:
                forced.add_edge(u, v)
    for v in sorted(forced):
        if forced.degree(v) > 2:
            nbrs = ", ".join(sorted(forced[v]))
            return Violation(
                "forced edges",
                f"{v} would need circuit edges to {nbrs}, forced by their degree-2 "
                f"endpoints, but a circuit uses exactly two edges at every vertex")
    for comp in nx.connected_components(forced):
        sub = forced.subgraph(comp)
        if len(comp) < n and all(d == 2 for _, d in sub.degree()):
            return Violation(
                "forced edges",
                f"forced edges close a cycle on {sorted(comp)} that omits other vertices")
    return None


def analyse_structure(G: nx.Graph) -> StructuralAnalysis:
    """Necessary and sufficient conditions, with the evidence for each violation."""
    n = G.number_of_nodes()
    deg = dict(G.degree())
    connected = n > 0 and nx.is_connected(G)
    a = StructuralAnalysis(n=n, degrees=deg, connected=connected)

    if not connected:
        v = Violation("connectivity", "the graph is not connected")
        a.circuit_violations.append(v)
        a.path_violations.append(v)

    if n >= 3:
        low = sorted(v for v, d in deg.items() if d < 2)
        if low:
            a.circuit_violations.append(Violation(
                "degree", "vertices with degree < 2: " + ", ".join(low)))
    if n > 1:
        ones = [v for v, d in deg.items() if d == 1]
        zeros = [v for v, d in deg.items() if d == 0]
        if len(ones) > 2 or zeros:
            a.path_violations.append(Violation(
                "degree", f"{len(ones)} vertices of degree 1 (at most 2 allowed), "
                          f"{len(zeros)} isolated"))

    # vertex-removal test: c(G - S) <= |S| (circuit), <= |S| + 1 (path)
    nodes = sorted(G)
    first_c = first_p = None
    for k in range(1, n):
        for S in combinations(nodes, k):
            c = _components_without(G, S)
            if first_c is None and c > k:
                first_c = (S, c)
            if first_p is None and c > k + 1:
                first_p = (S, c)
        if first_c and first_p:
            break
    if first_c:
        S, c = first_c
        a.circuit_violations.append(Violation(
            "vertex removal", f"removing S = {{{', '.join(S)}}} leaves {c} components > |S| = {len(S)}"))
    if first_p:
        S, c = first_p
        a.path_violations.append(Violation(
            "vertex removal", f"removing S = {{{', '.join(S)}}} leaves {c} components > |S|+1 = {len(S) + 1}"))

    if n >= 3:
        forced = _forced_edge_violation(G)
        if forced:
            a.circuit_violations.append(forced)

        non_adjacent = [(u, v) for u, v in combinations(nodes, 2) if not G.has_edge(u, v)]
        a.dirac = all(d >= n / 2 for d in deg.values())
        a.ore_circuit = all(deg[u] + deg[v] >= n for u, v in non_adjacent)
        a.ore_path = all(deg[u] + deg[v] >= n - 1 for u, v in non_adjacent)
    return a


# --------------------------------------------------------- subgraph search
@dataclass
class SubgraphResult:
    nodes: tuple
    routes: HamiltonRoutes


def largest_circuit_subgraphs(G: nx.Graph, min_size: int = 3):
    """Largest induced subgraphs of G that have a Hamilton circuit.

    Returns (size, [SubgraphResult, ...]); (0, []) if none has size >= min_size.
    A subgraph with a circuit automatically has Hamilton paths too.
    """
    nodes = sorted(G)
    for size in range(len(nodes), min_size - 1, -1):
        hits = []
        for subset in combinations(nodes, size):
            H = G.subgraph(subset)
            if min(d for _, d in H.degree()) < 2 or not nx.is_connected(H):
                continue                          # cheap exits before searching
            routes = find_hamilton_routes(H)
            if routes.circuits:
                hits.append(SubgraphResult(subset, routes))
        if hits:
            return size, hits
    return 0, []
