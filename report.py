"""Turn results into text and CSV files. No computation of its own."""
import csv
import os

import networkx as nx

from hamilton import StructuralAnalysis
from viz import draw_route_diagram


def edge_list_text(G: nx.Graph) -> str:
    lines = ["Edges (distance, km)"]
    for u, v, d in sorted(G.edges(data=True), key=lambda e: tuple(sorted(e[:2]))):
        a, b = sorted((u, v))
        lines.append(f"  {a}-{b}  {d['weight']:.0f}")
    return "\n".join(lines)


def structure_text(a: StructuralAnalysis) -> str:
    degrees = ", ".join(f"{k}={a.degrees[k]}" for k in sorted(a.degrees))
    lines = [f"Degrees: {degrees}", f"Connected: {a.connected}", "", "Necessary conditions"]
    for label, violations in (("Hamilton circuit", a.circuit_violations),
                              ("Hamilton path", a.path_violations)):
        if violations:
            lines.append(f"  {label}: RULED OUT")
            lines += [f"    - {v.condition}: {v.detail}" for v in violations]
        else:
            lines.append(f"  {label}: no condition violated (existence not decided)")
    lines += ["", "Sufficient conditions (a False proves nothing)",
              f"  Dirac (all degrees >= n/2): {a.dirac}",
              f"  Ore, circuit (deg sum >= n for non-adjacent pairs): {a.ore_circuit}",
              f"  Ore, path (deg sum >= n-1 for non-adjacent pairs): {a.ore_path}"]
    return "\n".join(lines)


def routes_text(title: str, ranked: list, closed: bool, top: int = 10) -> str:
    if not ranked:
        return f"{title}: none found"
    lines = [f"{title}: {len(ranked)} found, lightest {min(len(ranked), top)} shown"]
    for weight, route in ranked[:top]:
        seq = route + (route[0],) if closed else route
        lines.append(f"  {weight:8.0f} km  " + " -> ".join(seq))
    lightest, heaviest = ranked[0][0], ranked[-1][0]
    lines.append(f"  lightest {lightest:.0f} km | heaviest {heaviest:.0f} km | "
                 f"difference {heaviest - lightest:.0f} km")
    return "\n".join(lines)


def write_routes_csv(path: str, ranked: list, closed: bool) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "route", "total_km"])
        for i, (weight, route) in enumerate(ranked, 1):
            seq = route + (route[0],) if closed else route
            w.writerow([i, "-".join(seq), f"{weight:.0f}"])


def write_text(path: str, text: str) -> None:
    with open(path, "w") as f:
        f.write(text + "\n")


# ------------------------------------------- whole-case output (used by main.py)
def case_text(result) -> str:
    """The full text report for one analysed graph (a CaseResult)."""
    G = result.graph
    return "\n\n".join([
        f"=== {result.label} ===\nNodes: {G.number_of_nodes()}   Edges: {G.number_of_edges()}",
        edge_list_text(G),
        structure_text(result.structure),
        "Exhaustive search (backtracking)\n"
        f"  Hamilton paths (each undirected path once): {len(result.paths)}\n"
        f"  Hamilton circuits (each once):              {len(result.circuits)}",
        routes_text("Hamilton paths", result.paths, closed=False),
        routes_text("Hamilton circuits", result.circuits, closed=True),
    ])


def show_and_save_case(result, out_dir: str) -> None:
    """Print the report, and write report.txt, paths.csv, circuits.csv and the diagram."""
    text = case_text(result)
    print(text)
    os.makedirs(out_dir, exist_ok=True)
    write_text(os.path.join(out_dir, "report.txt"), text)
    write_routes_csv(os.path.join(out_dir, "paths.csv"), result.paths, closed=False)
    write_routes_csv(os.path.join(out_dir, "circuits.csv"), result.circuits, closed=True)
    if result.best:
        route, is_circuit = result.best
        kind = "circuit" if is_circuit else "path"
        weight = (result.circuits if is_circuit else result.paths)[0][0]
        draw_route_diagram(result.graph, route, is_circuit,
                           f"{result.label}: lightest Hamilton {kind}, {weight:.0f} km",
                           os.path.join(out_dir, "route_diagram.png"))


def show_and_save_subgraphs(options: list, out_dir: str) -> None:
    """Print a one-line summary per maximal subgraph and write subgraphs.csv."""
    print("\n=== SUBGRAPH SEARCH ===")
    if not options:
        print("No induced subgraph with a Hamilton circuit (3+ airports).")
        return
    rows = []
    for o in options:
        r = o.result
        rows.append({"removed": ",".join(o.removed), "size": r.graph.number_of_nodes(),
                     "paths": len(r.paths), "circuits": len(r.circuits),
                     "lightest_circuit_km": f"{r.circuits[0][0]:.0f}",
                     "lightest_path_km": f"{r.paths[0][0]:.0f}"})
    print(f"Largest induced subgraphs with a Hamilton circuit: "
          f"{rows[0]['size']} airports, {len(rows)} found")
    for row in rows:
        print(f"  without {row['removed'] or '(nothing)':<12} paths={row['paths']:<5} "
              f"circuits={row['circuits']:<4} lightest circuit={row['lightest_circuit_km']} km")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "subgraphs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
