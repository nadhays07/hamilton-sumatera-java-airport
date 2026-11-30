"""Route weights and comparison. Uses the 'weight' edge attribute (km)."""
import networkx as nx


def route_weight(G: nx.Graph, route: tuple, closed: bool = False) -> float:
    """Total weight of a route; closed=True adds the edge back to the start."""
    seq = list(route) + ([route[0]] if closed else [])
    return sum(G[a][b]["weight"] for a, b in zip(seq, seq[1:]))


def rank_routes(G: nx.Graph, routes: list, closed: bool = False) -> list:
    """[(weight, route), ...] sorted from lightest to heaviest."""
    return sorted((route_weight(G, r, closed), r) for r in routes)
