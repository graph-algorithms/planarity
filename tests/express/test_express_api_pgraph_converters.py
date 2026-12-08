import pytest

try:
    import networkx as nx

    TEST_ENV_HAS_NETWORKX = True
except ImportError:
    TEST_ENV_HAS_NETWORKX = False

import planarity
from planarity.express.planarity_functions import is_planar


# Edge list version of the Petersen.0-based.txt sample from the EAPS, 0-based
# with edges of the form (v, w) where v < w. The Petersen graph is non-planar
# because it contains a subgraph homeomorphic to K_{3,3}. Since a list is
# mutable, each test gets a fresh copy from the fixture so that test data
# cannot be contaminated by another test.
@pytest.fixture
def petersen():
    # fmt: off
    return [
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


# The Petersen graph with edges (1, 2) and (3, 4) deleted is planar.
@pytest.fixture
def petersen_minus_2(petersen):
    petersen_minus_2_edges = list(petersen)

    petersen_minus_2_edges.remove((1, 2))
    petersen_minus_2_edges.remove((3, 4))

    return petersen_minus_2_edges


def _assert_edgelist_matches(actual, expected):
    """Confirms an edge list has the same edges as expected, all 0-based with
    edges of the form (v, w) with v < w and not also (v, w) with v > w."""
    assert all(v < w for v, w in actual)
    assert sorted(actual) == sorted(expected)


def _assert_zerobased(vertices):
    assert sorted(vertices) == list(range(10))


def _count_edges_dictoflists(g_dl):
    return sum(len(neighbors) for neighbors in g_dl.values())


def _count_edges_dictofdicts(g_dd):
    return sum(
        len([k for k in inner if k != "drawplanar_vertex_info"])
        for inner in g_dd.values()
    )


def _count_edges_networkx_undirected(g_nx):
    """Counts the undirected edges of a networkx graph. Each of ``(u, v)`` and
    ``(v, u)`` maps to the same ``frozenset({u, v})``, so the set comprehension
    counts a doubled-up edge only once."""
    return len({frozenset((u, v)) for u, v in g_nx.edges()})


@pytest.mark.skipif(not TEST_ENV_HAS_NETWORKX, reason="NetworkX not importable")
class TestPGraphNetworkXConverters:
    def test_petersen_unembedded_returns_plain_graph(self, petersen):
        G = planarity.PGraph(petersen)
        G_nx = planarity.convert_from_pgraph(G, "networkx")
        assert isinstance(G_nx, nx.Graph)
        assert not isinstance(G_nx, nx.PlanarEmbedding)
        assert G_nx.number_of_nodes() == 10
        assert _count_edges_networkx_undirected(G_nx) == 15

        G2 = planarity.convert_to_pgraph(G_nx)
        _assert_edgelist_matches(
            planarity.convert_from_pgraph(G2, "edgelist"), petersen
        )

    def test_petersen_nonembeddable_returns_plain_graph(self, petersen):
        G = planarity.PGraph(petersen)
        G.embed_planar()
        G_nx = planarity.convert_from_pgraph(G, "networkx")
        assert isinstance(G_nx, nx.Graph)
        assert not isinstance(G_nx, nx.PlanarEmbedding)
        assert G_nx.number_of_nodes() == 10
        # The obstruction to planarity in a Petersen graph will have 12 or 13
        # edges. The obstruction found by EAPS graphLib for the Petersen graph
        # with this particular labelling has 12 edges.
        num_edges_in_obstruction_found = _count_edges_networkx_undirected(G_nx)
        assert num_edges_in_obstruction_found in (12, 13)

    def test_planar_embed_planar_returns_planar_embedding(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_planar()
        G_nx = planarity.convert_from_pgraph(G, "networkx")
        assert isinstance(G_nx, nx.PlanarEmbedding)
        assert G_nx.number_of_nodes() == 10
        # The particular 13-edge graph is planar, because the two edges removed
        # are spoke edges; there are other pairs of edges that one might remove
        # that would not remove the obstruction to planarity.
        assert _count_edges_networkx_undirected(G_nx) == 13
        # Succeeds only if the planar embedding was correctly stored in G_nx
        G_nx.check_structure()

    def test_planar_embed_drawplanar_returns_planar_embedding_with_info(
        self, petersen_minus_2
    ):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_drawplanar()
        G_nx = planarity.convert_from_pgraph(G, "networkx")
        assert isinstance(G_nx, nx.PlanarEmbedding)
        assert G_nx.number_of_nodes() == 10
        assert _count_edges_networkx_undirected(G_nx) == 13
        G_nx.check_structure()

        first_vertex = next(iter(G_nx.nodes()))
        assert "drawplanar_vertex_info" in G_nx.nodes[first_vertex]
        first_edge = next(iter(G_nx.edges()))
        assert "drawplanar_edge_info" in G_nx[first_edge[0]][first_edge[1]]

    def test_planar_embedding_roundtrip_via_to_undirected(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_planar()
        G_nx = planarity.convert_from_pgraph(G, "networkx")
        assert isinstance(G_nx, nx.PlanarEmbedding)

        G_nx2 = G_nx.to_undirected()
        assert isinstance(G_nx2, nx.Graph)

        G2 = planarity.convert_to_pgraph(G_nx2)
        assert G2.is_planar()
        _assert_edgelist_matches(
            planarity.convert_from_pgraph(G2, "edgelist"), petersen_minus_2
        )


class TestPGraphDictOfListsConverters:
    def test_petersen_unembedded(self, petersen):
        G = planarity.PGraph(petersen)
        G_dl = planarity.convert_from_pgraph(G, "dictoflists")
        assert len(G_dl) == 10
        assert _count_edges_dictoflists(G_dl) == 30  # each edge listed from both ends
        _assert_zerobased(G_dl.keys())

        G2 = planarity.convert_to_pgraph(G_dl)
        _assert_edgelist_matches(
            planarity.convert_from_pgraph(G2, "edgelist"), petersen
        )

    def test_petersen_nonembeddable(self, petersen):
        G = planarity.PGraph(petersen)
        G.embed_planar()
        G_dl = planarity.convert_from_pgraph(G, "dictoflists")
        assert len(G_dl) == 10
        assert _count_edges_dictoflists(G_dl) == 24  # each edge listed from both ends
        _assert_zerobased(G_dl.keys())
        assert not is_planar(G_dl)

    def test_planar_embed_planar(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_planar()
        G_dl = planarity.convert_from_pgraph(G, "dictoflists")
        assert len(G_dl) == 10
        assert _count_edges_dictoflists(G_dl) == 26
        _assert_zerobased(G_dl.keys())
        assert is_planar(G_dl)

    def test_planar_embed_drawplanar(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_drawplanar()
        G_dl = planarity.convert_from_pgraph(G, "dictoflists")
        assert len(G_dl) == 10
        assert _count_edges_dictoflists(G_dl) == 26
        _assert_zerobased(G_dl.keys())


class TestPGraphDictOfDictsConverters:
    def test_petersen_unembedded(self, petersen):
        G = planarity.PGraph(petersen)
        G_dd = planarity.convert_from_pgraph(G, "dictofdicts")
        assert len(G_dd) == 10
        assert _count_edges_dictofdicts(G_dd) == 30  # each edge listed from both ends
        _assert_zerobased(G_dd.keys())

        G2 = planarity.convert_to_pgraph(G_dd)
        _assert_edgelist_matches(
            planarity.convert_from_pgraph(G2, "edgelist"), petersen
        )

    def test_petersen_nonembeddable(self, petersen):
        G = planarity.PGraph(petersen)
        G.embed_planar()
        G_dd = planarity.convert_from_pgraph(G, "dictofdicts")
        assert len(G_dd) == 10
        assert _count_edges_dictofdicts(G_dd) == 24  # each edge listed from both ends
        _assert_zerobased(G_dd.keys())
        assert not is_planar(G_dd)

    def test_planar_embed_planar(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_planar()
        G_dd = planarity.convert_from_pgraph(G, "dictofdicts")
        assert len(G_dd) == 10
        assert _count_edges_dictofdicts(G_dd) == 26  # each edge listed from both ends
        _assert_zerobased(G_dd.keys())
        assert is_planar(G_dd)

    def test_planar_embed_drawplanar(self, petersen_minus_2):
        G = planarity.PGraph(petersen_minus_2)
        G.embed_drawplanar()
        G_dd = planarity.convert_from_pgraph(G, "dictofdicts")
        assert len(G_dd) == 10
        assert _count_edges_dictofdicts(G_dd) == 26  # each edge listed from both ends
        _assert_zerobased(k for k in G_dd.keys() if k != "drawplanar_vertex_info")

        first_vertex = petersen_minus_2[0][0]
        assert "drawplanar_vertex_info" in G_dd[first_vertex]
        first_neighbor = next(
            k for k in G_dd[first_vertex] if k != "drawplanar_vertex_info"
        )
        assert "drawplanar_edge_info" in G_dd[first_vertex][first_neighbor]
