import pytest
import planarity


class TestKuratowskiEdges:
    @pytest.fixture
    def k5_edgelist(self):
        # fmt: off
        return [
            (0, 1), (0, 2), (0, 3), (0, 4),
            (1, 2), (1, 3), (1, 4),
            (2, 3), (2, 4),
            (3, 4),
        ]
        # fmt: on

    @pytest.fixture(params=["function", "method"])
    def kuratowski_edges(self, request):
        if request.param == "function":
            return planarity.kuratowski_edges
        return lambda graph: planarity.PGraph(graph).kuratowski_edges()

    def test_kuratowski_k5(self, kuratowski_edges, k5_edgelist):
        edges = kuratowski_edges(k5_edgelist)
        assert frozenset(frozenset(x) for x in edges) == frozenset(
            frozenset(x) for x in k5_edgelist
        )

    def test_no_kuratowski_with_k5_minus_edge(self, kuratowski_edges, k5_edgelist):
        k5_minus_edge = k5_edgelist
        k5_minus_edge.remove((0, 1))
        edges = kuratowski_edges(k5_minus_edge)
        assert frozenset(edges) == frozenset()
