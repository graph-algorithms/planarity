"""Tests for the lifetime of graphs used by the Full API's G6 iterators."""

import gc
import weakref

from planarity import TRUE, G6ReadIterator, G6WriteIterator, Graph

G6_INPUT = "D?{\n"


def _make_reader():
    """Return a reader whose graph has no other references."""
    reader = G6ReadIterator(Graph())
    reader.g6_InitReaderWithString(G6_INPUT)
    return reader


def _make_writer():
    """Return a writer whose graph has no other references."""
    graph = Graph()
    graph.gp_EnsureVertexCapacity(5)
    graph.gp_AddEdge(1, 0, 2, 0)
    writer = G6WriteIterator(graph)
    writer.g6_InitWriterWithString()
    return writer


def test_reader_keeps_its_graph_alive():
    reader = _make_reader()
    gc.collect()

    reads = 0
    while True:
        reader.g6_ReadGraph()
        if reader.g6_EndReached() == TRUE:
            break
        reads += 1

    assert reads == 1


def test_writer_keeps_its_graph_alive():
    writer = _make_writer()
    gc.collect()

    writer.g6_WriteGraph()

    assert writer.g6_FreeWriter().splitlines() == [">>graph6<<D_?"]


def test_reader_releases_its_graph():
    class TrackedGraph(Graph):
        pass

    graph = TrackedGraph()
    ref = weakref.ref(graph)
    reader = G6ReadIterator(graph)
    del graph
    gc.collect()
    assert ref() is not None

    del reader
    gc.collect()
    assert ref() is None
