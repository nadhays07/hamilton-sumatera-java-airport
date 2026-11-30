"""Figure: airports spaced evenly on a circle in visiting order, so a route is easy
to follow. Other edges of the graph are grey chords. Not to geographic scale."""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx


def draw_route_diagram(G: nx.Graph, route, closed=False, title="", out_path="route_diagram.png") -> None:
    n = len(route)
    pos = {v: (math.cos(2 * math.pi * i / n + math.pi / 2),
               math.sin(-2 * math.pi * i / n + math.pi / 2)) for i, v in enumerate(route)}
    fig, ax = plt.subplots(figsize=(8, 8))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#c8c8c8", width=0.9)
    seq = list(route) + ([route[0]] if closed else [])
    edges = list(zip(seq, seq[1:]))
    nx.draw_networkx_edges(G, pos, edgelist=edges, ax=ax, edge_color="#d62728", width=3)
    labels = {(a, b): f"{G[a][b]['weight']:.0f}" for a, b in edges}
    nx.draw_networkx_edge_labels(
        G, pos, edge_labels=labels, ax=ax, font_size=8, rotate=False, label_pos=0.5,
        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))
    nx.draw_networkx_nodes(G, pos, ax=ax, node_size=900, node_color="#1f77b4")
    nx.draw_networkx_labels(G, pos, ax=ax, font_color="white", font_size=9, font_weight="bold")
    for i, v in enumerate(route, 1):
        x, y = pos[v]
        ax.annotate(str(i), (x, y), xytext=(x * 28, y * 28), textcoords="offset points",
                    ha="center", va="center", fontsize=9, color="#d62728", fontweight="bold")
    ax.set_title(title + "\n(schematic, not to scale; numbers = visiting order, labels = km)")
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
