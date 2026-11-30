"""Run the mathematics on one graph and hand back the results as one object.

This file has no formulas of its own. It calls hamilton.py (search and conditions)
and routes.py (weights), and packs what they return so the rest of the program does
not need to know how it was computed.
"""
from dataclasses import dataclass

import networkx as nx

from hamilton import (HamiltonRoutes, StructuralAnalysis, analyse_structure,
                      find_hamilton_routes, largest_circuit_subgraphs)
from routes import rank_routes

# Exhaustive search grows very fast with the number of airports.
MAX_COMFORTABLE_AIRPORTS = 15


@dataclass
class CaseResult:
    label: str
    graph: nx.Graph
    structure: StructuralAnalysis
    paths: list        # [(total_km, route), ...] lightest first
    circuits: list     # same, with the closing edge included

    @property
    def best(self):
        """(route, is_circuit) for the lightest circuit, else the lightest path, else None."""
        if self.circuits:
            return self.circuits[0][1], True
        if self.paths:
            return self.paths[0][1], False
        return None


def analyse(label: str, G: nx.Graph, routes: HamiltonRoutes = None) -> CaseResult:
    """Conditions + exhaustive search + ranking for one graph."""
    if routes is None:
        routes = find_hamilton_routes(G)
    return CaseResult(label, G, analyse_structure(G),
                      rank_routes(G, routes.paths),
                      rank_routes(G, routes.circuits, closed=True))


@dataclass
class SubgraphOption:
    removed: tuple       # airports taken out of the full graph
    result: CaseResult   # the complete analysis of what is left


def find_subgraph_options(G: nx.Graph) -> list:
    """The largest induced subgraphs of G that have a Hamilton circuit."""
    _, hits = largest_circuit_subgraphs(G)
    everything = set(G)
    options = []
    for hit in hits:
        removed = tuple(sorted(everything - set(hit.nodes)))
        label = (f"CASE 2: subgraph without {','.join(removed)}" if removed
                 else "CASE 2: the whole network (it already has a circuit)")
        options.append(SubgraphOption(removed, analyse(label, G.subgraph(hit.nodes).copy(), hit.routes)))
    return options


def choose_subgraph(options: list, drop=()) -> SubgraphOption:
    """The option that removes exactly the airports in `drop`; by default, the one
    with the most circuits."""
    if not drop:
        return max(options, key=lambda o: len(o.result.circuits))
    wanted = tuple(sorted(c.strip().upper() for c in drop))
    for option in options:
        if option.removed == wanted:
            return option
    available = "; ".join(",".join(o.removed) or "(nothing)" for o in options)
    raise ValueError(f"no maximal subgraph is obtained by removing exactly {list(wanted)}. "
                     f"Available: {available}")


def size_warning(G: nx.Graph):
    """A warning text when the graph is large enough for the search to be slow."""
    if G.number_of_nodes() > MAX_COMFORTABLE_AIRPORTS:
        return (f"WARNING: {G.number_of_nodes()} airports. The exhaustive search grows very fast "
                f"above about {MAX_COMFORTABLE_AIRPORTS}; expect a long run.")
    return None
