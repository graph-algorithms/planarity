import planarity

# Edge list version of the Petersen.0-based.txt sample from the EAPS, 0-based
# with edges of the form (v, w) where v < w. The Petersen graph is non-planar
# because it contains a subgraph homeomorphic to K_{3,3}.

# fmt: off
PETERSEN = [
        (0, 1), (0, 4), (0, 5),
        (1, 2), (1, 6),
        (2, 3), (2, 7),
        (3, 4), (3, 8),
        (4, 9),
        (5, 7), (5, 8),
        (6, 8), (6, 9),
        (7, 9),
    ]
# fmt: on

print("Petersen Graph edgelist:\n")
print(planarity.PGraph(PETERSEN))
print("=" * 50)

print("Printing Kuratowski subgraph of Petersen graph with default output type:\n")
petersen_kuratowski_subgraph_default = planarity.kuratowski_subgraph(PETERSEN)
print(petersen_kuratowski_subgraph_default)
print("=" * 25)

print("Printing Kuratowski subgraph of Petersen graph as networkx.Graph:\n")
petersen_kuratowski_subgraph_networkx = planarity.kuratowski_subgraph(
    PETERSEN, output_type="networkx"
)
print(f"{petersen_kuratowski_subgraph_networkx.edges()=}")
print("=" * 25)

print("Printing Kuratowski subgraph of Petersen graph as edgelist:\n")
petersen_kuratowski_subgraph_edgelist = planarity.kuratowski_subgraph(
    PETERSEN, output_type="edgelist"
)
print(petersen_kuratowski_subgraph_edgelist)
print("=" * 25)

print("Printing Kuratowski subgraph of Petersen graph as dictofdicts:\n")
petersen_kuratowski_subgraph_dictofdicts = planarity.kuratowski_subgraph(
    PETERSEN, output_type="dictofdicts"
)
print(petersen_kuratowski_subgraph_dictofdicts)
print("=" * 25)

print("Printing Kuratowski subgraph of Petersen graph as dictofsets:\n")
petersen_kuratowski_subgraph_dictofsets = planarity.kuratowski_subgraph(
    PETERSEN, output_type="dictofsets"
)
print(petersen_kuratowski_subgraph_dictofsets)
print("=" * 25)

print("Printing Kuratowski subgraph of Petersen graph as dictoflists:\n")
petersen_kuratowski_subgraph_dictoflists = planarity.kuratowski_subgraph(
    PETERSEN, output_type="dictoflists"
)
print(petersen_kuratowski_subgraph_dictoflists)
print("=" * 50 + "\n")
