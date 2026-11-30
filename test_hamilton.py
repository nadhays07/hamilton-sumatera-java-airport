"""Checks for hamilton.py. Run:  python test_hamilton.py

1. The search matches brute force over all orderings on random graphs.
2. Necessary conditions never rule out a route that exists; sufficient
   conditions never promise a route that does not exist.
3. The subgraph search matches brute force.
4. (If the data files are present) regression on the 2026-11-26 airport data.
5. The edit functions, option parsing and text menu.
"""
import itertools
import os
import random

import networkx as nx

from hamilton import (analyse_structure, find_hamilton_routes,
                      largest_circuit_subgraphs)


def edge_set(route, closed=False):
    seq = list(route) + ([route[0]] if closed else [])
    return frozenset(frozenset(e) for e in zip(seq, seq[1:]))


def brute_force(G):
    nodes = sorted(G)
    paths, circuits = set(), set()
    for perm in itertools.permutations(nodes):
        if all(G.has_edge(a, b) for a, b in zip(perm, perm[1:])):
            paths.add(edge_set(perm))
            if G.has_edge(perm[-1], perm[0]):
                circuits.add(edge_set(perm, closed=True))
    return paths, circuits


def random_graph(rng, n):
    G = nx.Graph()
    G.add_nodes_from("ABCDEFGH"[:n])
    p = rng.uniform(0.2, 0.9)
    for u, v in itertools.combinations(sorted(G), 2):
        if rng.random() < p:
            G.add_edge(u, v)
    return G


def test_random_graphs(trials=400):
    rng = random.Random(1)
    with_path = with_circuit = 0
    for _ in range(trials):
        G = random_graph(rng, rng.randint(4, 7))
        paths, circuits = brute_force(G)
        found = find_hamilton_routes(G)
        assert {edge_set(p) for p in found.paths} == paths and len(found.paths) == len(paths)
        assert {edge_set(c, True) for c in found.circuits} == circuits
        assert len(found.circuits) == len(circuits)

        a = analyse_structure(G)
        if a.circuit_violations:
            assert not circuits, "necessary condition ruled out an existing circuit"
        if a.path_violations:
            assert not paths, "necessary condition ruled out an existing path"
        if a.dirac or a.ore_circuit:
            assert circuits, "sufficient condition promised a missing circuit"
        if a.ore_path:
            assert paths, "sufficient condition promised a missing path"
        with_path += bool(paths)
        with_circuit += bool(circuits)
    print(f"random graphs: {trials} ok ({with_path} had a path, {with_circuit} had a circuit)")


def test_subgraph_search(trials=60):
    rng = random.Random(2)
    for _ in range(trials):
        G = random_graph(rng, 6)
        nodes = sorted(G)
        expected = None
        for size in range(6, 2, -1):
            hits = [S for S in itertools.combinations(nodes, size)
                    if nx.is_connected(G.subgraph(S)) and brute_force(G.subgraph(S))[1]]
            if hits:
                expected = (size, set(hits))
                break
        size, results = largest_circuit_subgraphs(G)
        if expected is None:
            assert size == 0 and not results
        else:
            assert size == expected[0] and {r.nodes for r in results} == expected[1]
    print(f"subgraph search: {trials} ok")


def test_airport_data():
    here = os.path.dirname(os.path.abspath(__file__))
    nodes, edges = os.path.join(here, "nodes.csv"), os.path.join(here, "edges.csv")
    if not (os.path.exists(nodes) and os.path.exists(edges)):
        print("airport data: skipped (files not found)")
        return
    from data import load_graph
    G = load_graph(nodes, edges)
    if (G.number_of_nodes(), G.number_of_edges()) != (12, 29):
        print(f"airport data: skipped (graph is {G.number_of_nodes()} nodes / "
              f"{G.number_of_edges()} edges, not the 12 / 29 of 2026-11-26)")
        return
    assert round(sum(d["weight"] for _, _, d in G.edges(data=True))) == 25766   # total printed by Great Circle Mapper
    found = find_hamilton_routes(G)
    assert len(found.paths) == 294 and len(found.circuits) == 0
    a = analyse_structure(G)
    assert a.circuit_violations and "forced" in a.circuit_violations[0].condition
    size, hits = largest_circuit_subgraphs(G)
    counts = {tuple(sorted(set(G) - set(h.nodes))): len(h.routes.circuits) for h in hits}
    assert size == 11 and counts == {("BTJ",): 21, ("SRG",): 11, ("TKG",): 12}, counts
    print("airport data: 294 paths, 0 circuits, forced-edge proof, "
          "subgraphs without BTJ/SRG/TKG have 21/11/12 circuits: ok")


def test_bad_input():
    import tempfile
    from data import DataError, load_graph
    with tempfile.TemporaryDirectory() as d:
        nodes = os.path.join(d, "n.csv")
        edges = os.path.join(d, "e.csv")
        open(nodes, "w").write("code,name\nAAA,a\nBBB,b\nCCC,c\n")
        cases = {"u,v,distance_km\nAAA,ZZZ,10\n": "unknown code",
                 "u,v,distance_km\nAAA,BBB,abc\n": "not a number",
                 "u,v,distance_km\nAAA,BBB,-5\n": "non-positive distance",
                 "u,v,distance_km\nAAA,BBB,5\nBBB,AAA,5\n": "duplicate edge",
                 "u,v,distance_km\nAAA,AAA,5\n": "self-loop"}
        for text, label in cases.items():
            open(edges, "w").write(text)
            try:
                load_graph(nodes, edges)
            except DataError:
                continue
            raise AssertionError(f"bad input accepted: {label}")
    print("bad input: 5 cases rejected, ok")




# ------------------------------------------------ editing, options and menu
def _real_graph():
    here = os.path.dirname(os.path.abspath(__file__))
    nodes, edges = os.path.join(here, "nodes.csv"), os.path.join(here, "edges.csv")
    if not (os.path.exists(nodes) and os.path.exists(edges)):
        return None
    from data import load_graph
    G = load_graph(nodes, edges)
    return G if (G.number_of_nodes(), G.number_of_edges()) == (12, 29) else None


def _raises(function, *args):
    from data import DataError
    try:
        function(*args)
    except DataError:
        return True
    return False


def test_edit_functions():
    G = _real_graph()
    if G is None:
        print("edit functions: skipped (12 / 29 data not found)")
        return
    from data import add_airport, add_route, remove_airports, remove_route
    n, m = G.number_of_nodes(), G.number_of_edges()

    H = remove_airports(G, ["btj"])                          # lower case is accepted
    assert "BTJ" not in H and H.number_of_nodes() == n - 1
    assert H.number_of_edges() == m - 2                      # BTJ had 2 routes
    assert (G.number_of_nodes(), G.number_of_edges()) == (n, m), "original must not change"
    assert _raises(remove_airports, G, ["ZZZ"])

    H = add_airport(G, "DJB", "Sultan Thaha")
    assert "DJB" in H and H.degree("DJB") == 0
    assert _raises(add_airport, G, "KNO") and _raises(add_airport, G, "  ")

    H2 = add_route(H, "DJB", "CGK", 545)
    assert H2["DJB"]["CGK"]["weight"] == 545 and H2.number_of_edges() == m + 1
    assert _raises(add_route, G, "KNO", "CGK", 10)           # already exists
    assert _raises(add_route, H, "DJB", "ZZZ", 10)           # unknown airport
    assert _raises(add_route, H, "DJB", "DJB", 10)           # self-loop
    assert _raises(add_route, H, "DJB", "CGK", "abc")        # not a number
    assert _raises(add_route, H, "DJB", "CGK", -5)           # not positive

    H3 = remove_route(G, "KNO", "CGK")
    assert not H3.has_edge("KNO", "CGK") and H3.number_of_edges() == m - 1
    assert _raises(remove_route, G, "BTJ", "SRG")            # no such route
    print("edit functions: ok (originals never modified)")


def test_save_and_reload():
    G = _real_graph()
    if G is None:
        print("save/reload: skipped (12 / 29 data not found)")
        return
    import tempfile
    from data import load_graph, save_graph
    with tempfile.TemporaryDirectory() as d:
        nodes, edges = os.path.join(d, "n.csv"), os.path.join(d, "e.csv")
        save_graph(G, nodes, edges)
        H = load_graph(nodes, edges)
    assert set(H) == set(G)
    assert {frozenset(e) for e in H.edges} == {frozenset(e) for e in G.edges}
    assert all(H[u][v]["weight"] == G[u][v]["weight"] for u, v in G.edges)
    print("save/reload: ok")


def test_option_parsing():
    from interface import read_options
    o = read_options(["--exclude", "btj,tkg", "--exclude", "SRG",
                      "--add-airport", "djb:Sultan Thaha", "--add-route", "djb-cgk:545,djb-kno:600",
                      "--remove-route", "KNO-CGK", "--subgraph-drop", "SRG", "--edit"])
    assert o.exclude == ["BTJ", "TKG", "SRG"]
    assert o.add_airports == [("DJB", "Sultan Thaha")]
    assert o.add_routes == [("DJB", "CGK", 545.0), ("DJB", "KNO", 600.0)]
    assert o.remove_routes == [("KNO", "CGK")]
    assert o.subgraph_drop == ["SRG"] and o.edit is True
    import contextlib
    import io
    for bad in (["--add-route", "DJB-CGK"], ["--add-route", "DJBCGK:5"], ["--remove-route", "KNO"]):
        try:
            with contextlib.redirect_stderr(io.StringIO()):      # argparse prints its usage text
                read_options(bad)
        except SystemExit:
            continue
        raise AssertionError(f"bad option accepted: {bad}")
    print("option parsing: ok")


def test_menu_with_scripted_input():
    G = _real_graph()
    if G is None:
        print("menu: skipped (12 / 29 data not found)")
        return
    from interface import run_menu
    answers = iter(["9",                        # not a menu number
                    "2", "ZZZ",                 # unknown airport: refused, nothing changes
                    "2", "TKG",                 # remove an airport
                    "3", "DJB", "Sultan Thaha", # add an airport
                    "4", "DJB", "CGK", "545",   # add a route
                    "4", "DJB", "CGK", "545",   # duplicate: refused
                    "5", "BTJ", "KNO",          # remove a route
                    "7"])                       # run
    said = []
    H = run_menu(G, ask=lambda prompt: next(answers), say=said.append)
    assert "TKG" not in H and "DJB" in H and H.has_edge("DJB", "CGK") and not H.has_edge("BTJ", "KNO")
    assert any("Not done" in s for s in said), "bad input should be reported, not crash"
    assert G.number_of_nodes() == 12, "original must not change"
    print("menu with scripted input: ok")


def test_edits_reproduce_subgraph_results():
    G = _real_graph()
    if G is None:
        print("edit + analysis: skipped (12 / 29 data not found)")
        return
    from analysis import analyse, choose_subgraph, find_subgraph_options
    from data import remove_airports
    expected = {"BTJ": (1539, 21), "SRG": (909, 11), "TKG": (1029, 12)}
    for code, (paths, circuits) in expected.items():
        r = analyse("x", remove_airports(G, [code]))
        assert (len(r.paths), len(r.circuits)) == (paths, circuits), code
    options = find_subgraph_options(G)
    assert choose_subgraph(options).removed == ("BTJ",)              # most circuits
    assert choose_subgraph(options, ["srg"]).removed == ("SRG",)
    try:
        choose_subgraph(options, ["KNO"])
    except ValueError:
        pass
    else:
        raise AssertionError("an invalid subgraph choice was accepted")
    print("edit + analysis: removing BTJ / SRG / TKG gives 21 / 11 / 12 circuits, as the subgraph search")


if __name__ == "__main__":
    test_bad_input()
    test_random_graphs()
    test_subgraph_search()
    test_airport_data()
    test_edit_functions()
    test_save_and_reload()
    test_option_parsing()
    test_menu_with_scripted_input()
    test_edits_reproduce_subgraph_results()
    print("all checks passed")
