"""Run the whole analysis. This file only calls the other files, in order.

    python main.py                                run on nodes.csv and edges.csv
    python main.py --exclude BTJ,TKG              leave airports out for this run
    python main.py --add-route DJB-CGK:545        add a route (airports must exist)
    python main.py --subgraph-drop SRG            choose which subgraph is detailed
    python main.py --edit                         edit the network in a text menu
    python main.py --help                         all options

Case 1: the full network.
Case 2: the largest induced subgraph that has a Hamilton circuit.
"""
import os
import sys

from analysis import analyse, choose_subgraph, find_subgraph_options, size_warning
from data import DataError, load_graph
from interface import edit_network, read_options
from report import show_and_save_case, show_and_save_subgraphs


def main(argv=None) -> None:
    options = read_options(argv)                                   # interface.py
    try:
        G = edit_network(load_graph(options.nodes, options.edges), options)   # data.py
    except DataError as err:
        sys.exit(f"Data error: {err}")
    if size_warning(G):
        print(size_warning(G))

    full = analyse("CASE 1: full network", G)                      # analysis.py
    show_and_save_case(full, os.path.join(options.out, "full"))    # report.py

    subgraphs = find_subgraph_options(G)                           # analysis.py
    show_and_save_subgraphs(subgraphs, options.out)                # report.py
    if subgraphs:
        try:
            chosen = choose_subgraph(subgraphs, options.subgraph_drop)
        except ValueError as err:
            sys.exit(str(err))
        show_and_save_case(chosen.result, os.path.join(options.out, "subgraph"))
    print(f"\nFiles written to {options.out}")


if __name__ == "__main__":
    main()
