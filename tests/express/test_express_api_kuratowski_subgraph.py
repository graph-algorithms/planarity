import pytest
import planarity

try:
    import networkx as nx

    TEST_ENV_HAS_NETWORKX = True
except ImportError:
    nx = None
    TEST_ENV_HAS_NETWORKX = False


class TestKuratowskiSubgraph:
    @pytest.fixture
    def assert_graphs_are_equal(self):
        """Tests equality of graph formats"""

        def _assert_graphs_are_equal(a, b):
            if nx and isinstance(a, nx.Graph) and isinstance(b, nx.Graph):
                assert nx.utils.graphs_equal(a, b)
            else:
                assert a == b

        return _assert_graphs_are_equal

    @pytest.fixture
    def petersen_edgelist(self):
        """Edge list version of the Petersen.0-based.txt sample from EAPS.

        This representation is 0-based with edges of the form (v, w) where v < w.
        The Petersen graph is non-planar because it contains a subgraph
        homeomorphic to K_{3,3}.
        """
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

    @pytest.fixture
    def petersen_kuratowski_subgraph_networkx(
        self, petersen_kuratowski_subgraph_edgelist
    ):
        """The Kuratowski subgraph of the Petersen graph as a networkx.Graph.

        Constructs a networkx.Graph from the Petersen Kuratowski subgraph
        edgelist fixture.
        """
        if TEST_ENV_HAS_NETWORKX and nx:
            return nx.Graph(petersen_kuratowski_subgraph_edgelist)

        raise RuntimeError(
            "The petersen_kuratowski_subgraph_networkx fixture must not be used "
            "unless NetworkX is available."
        )

    @pytest.fixture
    def petersen_kuratowski_subgraph_edgelist(self):
        """The Kuratowski subgraph of the Petersen graph as edgelist."""
        # fmt: off
        return [
            (1, 2), (1, 6),
            (2, 3), (2, 7),
            (3, 4), (3, 8),
            (4, 9),
            (5, 7), (5, 8),
            (6, 8), (6, 9),
            (7, 9)
        ]
        # fmt: on

    @pytest.fixture
    def petersen_kuratowski_subgraph_dictofdicts(self):
        """The Kuratowski subgraph of the Petersen graph as dictofdicts."""
        return {
            1: {2: {}, 6: {}},
            2: {1: {}, 3: {}, 7: {}},
            3: {2: {}, 4: {}, 8: {}},
            4: {3: {}, 9: {}},
            5: {7: {}, 8: {}},
            6: {1: {}, 8: {}, 9: {}},
            7: {2: {}, 5: {}, 9: {}},
            8: {3: {}, 5: {}, 6: {}},
            9: {4: {}, 6: {}, 7: {}},
        }

    @pytest.fixture
    def petersen_kuratowski_subgraph_dictofsets(self):
        """The Kuratowski subgraph of the Petersen graph as dictofsets."""
        return {
            1: {2, 6},
            2: {1, 3, 7},
            3: {8, 2, 4},
            4: {9, 3},
            5: {8, 7},
            6: {8, 1, 9},
            7: {9, 2, 5},
            8: {3, 5, 6},
            9: {4, 6, 7},
        }

    @pytest.fixture
    def petersen_kuratowski_subgraph_dictoflists(self):
        """The Kuratowski subgraph of the Petersen graph as dictoflists."""
        return {
            1: [2, 6],
            2: [1, 3, 7],
            3: [2, 4, 8],
            4: [3, 9],
            5: [7, 8],
            6: [1, 8, 9],
            7: [2, 5, 9],
            8: [3, 5, 6],
            9: [4, 6, 7],
        }

    @pytest.fixture
    def expected_petersen_kuratowski_subgraph(self, request, output_type):
        """Determines which fixture to use based on the output_type."""
        return request.getfixturevalue(f"petersen_kuratowski_subgraph_{output_type}")

    @pytest.fixture
    def petersen_minus_2_edgelist(self, petersen_edgelist):
        """Edge list version of the Petersen graph minus edges (1, 2) and (3, 4).

        The particular 13-edge graph is planar, because the two edges removed
        are spoke edges; there are other pairs of edges that one might remove
        that would not remove the obstruction to planarity.
        """
        # The Petersen graph  is planar.
        petersen_minus_2_edges = list(petersen_edgelist)

        petersen_minus_2_edges.remove((1, 2))
        petersen_minus_2_edges.remove((3, 4))

        return petersen_minus_2_edges

    @pytest.fixture
    def convert_from_pgraph_to_type_defaults(self):
        """Returns a dict mapping each to_type to the equivalent empty graph."""
        to_type_defaults = {
            "edgelist": [],
            "dictofdicts": {},
            "dictofsets": {},
            "dictoflists": {},
        }
        if nx:
            to_type_defaults["networkx"] = nx.Graph()

        return to_type_defaults

    @pytest.mark.parametrize(
        "output_type",
        [
            pytest.param(
                "networkx",
                marks=pytest.mark.skipif(
                    not TEST_ENV_HAS_NETWORKX, reason="networkx is not installed."
                ),
            ),
            "edgelist",
            "dictofdicts",
            "dictofsets",
            "dictoflists",
        ],
    )
    def test_petersen_kuratowski_subgraph(
        self,
        petersen_edgelist,
        output_type,
        assert_graphs_are_equal,
        expected_petersen_kuratowski_subgraph,
    ):
        """Ensure expected Kuratowski subgraph is produced for this Petersen graph."""
        petersen_kuratowski_subgraph = planarity.kuratowski_subgraph(
            petersen_edgelist, output_type=output_type
        )

        assert_graphs_are_equal(
            petersen_kuratowski_subgraph, expected_petersen_kuratowski_subgraph
        )

    @pytest.mark.parametrize(
        "output_type",
        [
            pytest.param(
                "networkx",
                marks=pytest.mark.skipif(
                    not TEST_ENV_HAS_NETWORKX, reason="networkx is not installed."
                ),
            ),
            "edgelist",
            "dictofdicts",
            "dictofsets",
            "dictoflists",
        ],
    )
    def test_no_kuratowski_subgraph_with_k5_minus_edge(
        self,
        petersen_minus_2_edgelist,
        convert_from_pgraph_to_type_defaults,
        output_type,
        assert_graphs_are_equal,
    ):
        """Ensure the Kuratowski subgraph of a planar graphs is empty."""
        petersen_minus_2_edges_kuratowski_subgraph = planarity.kuratowski_subgraph(
            petersen_minus_2_edgelist, output_type=output_type
        )

        assert_graphs_are_equal(
            petersen_minus_2_edges_kuratowski_subgraph,
            convert_from_pgraph_to_type_defaults.get(output_type),
        )
