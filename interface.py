"""How the user talks to the program: command-line options and an optional text menu.

No mathematics here. The actual edits are done by the functions in data.py.
"""
import argparse
import os
from dataclasses import dataclass, field

from data import (DataError, add_airport, add_route, remove_airports, remove_route,
                  save_graph)


@dataclass
class Options:
    nodes: str
    edges: str
    out: str
    exclude: list = field(default_factory=list)          # airports to remove
    add_airports: list = field(default_factory=list)     # [(code, name)]
    add_routes: list = field(default_factory=list)       # [(u, v, distance_km)]
    remove_routes: list = field(default_factory=list)    # [(u, v)]
    subgraph_drop: list = field(default_factory=list)    # airports removed for the detailed subgraph
    edit: bool = False                                   # open the text menu


# ------------------------------------------------------- command-line options
def _split(values) -> list:
    """['A,B', 'C'] -> ['A', 'B', 'C']"""
    return [part.strip() for text in values or [] for part in text.split(",") if part.strip()]


def _route(text: str):
    u, sep, v = text.partition("-")
    if not sep or not u.strip() or not v.strip():
        raise ValueError(f"'{text}' is not a route; write it like KNO-CGK")
    return u.strip().upper(), v.strip().upper()


def _route_with_distance(text: str):
    pair, sep, distance = text.partition(":")
    if not sep:
        raise ValueError(f"'{text}' needs a distance; write it like KNO-CGK:1383")
    u, v = _route(pair)
    return u, v, float(distance)


def _airport(text: str):
    code, _, name = text.partition(":")
    if not code.strip():
        raise ValueError(f"'{text}' has no airport code; write it like DJB or DJB:Sultan Thaha")
    return code.strip().upper(), name.strip()


def read_options(argv=None) -> Options:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(
        description="Hamilton paths and circuits on the airport network.",
        epilog="Edits are applied in this order: add airports, add routes, remove routes, "
               "exclude airports, then the menu (--edit).")
    ap.add_argument("--nodes", default=os.path.join(here, "nodes.csv"), help="airport list (CSV)")
    ap.add_argument("--edges", default=os.path.join(here, "edges.csv"), help="route list (CSV)")
    ap.add_argument("--out", default=os.path.join(here, "output"), help="folder for the results")
    ap.add_argument("--exclude", action="append", metavar="CODES",
                    help="remove airports (and their routes) for this run, e.g. BTJ,TKG")
    ap.add_argument("--add-airport", action="append", metavar="CODE[:NAME]",
                    help="add an airport with no routes yet, e.g. DJB:Sultan Thaha")
    ap.add_argument("--add-route", action="append", metavar="A-B:KM",
                    help="add a route with its distance in km, e.g. DJB-CGK:545")
    ap.add_argument("--remove-route", action="append", metavar="A-B",
                    help="remove a route, e.g. KNO-CGK")
    ap.add_argument("--subgraph-drop", action="append", metavar="CODES",
                    help="airports removed to form the detailed subgraph, e.g. SRG")
    ap.add_argument("--edit", action="store_true", help="open the text menu to edit the network")
    a = ap.parse_args(argv)
    try:
        return Options(
            nodes=a.nodes, edges=a.edges, out=a.out,
            exclude=[c.upper() for c in _split(a.exclude)],
            add_airports=[_airport(t) for t in a.add_airport or []],
            add_routes=[_route_with_distance(t) for t in _split(a.add_route)],
            remove_routes=[_route(t) for t in _split(a.remove_route)],
            subgraph_drop=[c.upper() for c in _split(a.subgraph_drop)],
            edit=a.edit)
    except ValueError as err:
        ap.error(str(err))


def edit_network(G, options: Options):
    """Apply the edits the user asked for and return the edited graph."""
    for code, name in options.add_airports:
        G = add_airport(G, code, name)
    for u, v, distance in options.add_routes:
        G = add_route(G, u, v, distance)
    for u, v in options.remove_routes:
        G = remove_route(G, u, v)
    if options.exclude:
        G = remove_airports(G, options.exclude)
    if options.edit:
        G = run_menu(G)
    return G


# ------------------------------------------------------------------ text menu
MENU = """
  1  show airports and routes
  2  remove an airport
  3  add an airport
  4  add a route
  5  remove a route
  6  save this network to CSV files
  7  run the analysis on this network
  0  quit without running"""


def _show(G, say) -> None:
    say(f"\n{G.number_of_nodes()} airports: " + ", ".join(sorted(G)))
    say(f"{G.number_of_edges()} routes:")
    for u, v, d in sorted(G.edges(data=True), key=lambda e: tuple(sorted(e[:2]))):
        say(f"  {min(u, v)}-{max(u, v)}  {d['weight']:g} km")


def run_menu(G, ask=input, say=print):
    """Let the user edit the network step by step. Returns the graph when they choose 7.

    `ask` and `say` default to input and print; tests pass scripted ones instead.
    """
    while True:
        say(f"\nNetwork now: {G.number_of_nodes()} airports, {G.number_of_edges()} routes")
        say(MENU)
        choice = ask("> ").strip()
        try:
            if choice == "1":
                _show(G, say)
            elif choice == "2":
                G = remove_airports(G, [ask("Airport code to remove: ")])
            elif choice == "3":
                G = add_airport(G, ask("New airport code: "), ask("Name (optional): "))
            elif choice == "4":
                G = add_route(G, ask("From airport: "), ask("To airport: "), ask("Distance in km: "))
            elif choice == "5":
                G = remove_route(G, ask("From airport: "), ask("To airport: "))
            elif choice == "6":
                prefix = ask("File name prefix (e.g. mine_): ").strip()
                save_graph(G, f"{prefix}nodes.csv", f"{prefix}edges.csv")
                say(f"Saved {prefix}nodes.csv and {prefix}edges.csv")
            elif choice == "7":
                return G
            elif choice == "0":
                raise SystemExit("Stopped without running the analysis.")
            else:
                say("Please choose one of the numbers in the menu.")
        except DataError as err:
            say(f"Not done: {err}")
