"""Functional interface to planarity."""

import typing
import warnings

import planarity
from planarity.full.graphLib import WRITE_ADJLIST

__all__ = [
    "ascii",
    "convert_from_pgraph",
    "convert_to_pgraph",
    "draw",
    "is_planar",
    "kuratowski_edges",
    "kuratowski_subgraph",
    "mapping",
    "networkx_graph",
    "pgraph_graph",
    "read",
    "write",
]


def is_planar(graph):
    """Tests whether or not the graph is planar.

    Constructs a
    :py:class:`~planarity.express.planarity.PGraph`
    and calls its :py:meth:`~planarity.express.planarity.PGraph.is_planar`
    method.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.

    Returns:
        ``True`` if the graph is planar, or ``False`` if not.

    Raises:
        ValueError: if the given graph is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if an error was encountered by C-layer methods such
            as ``gp_Embed()``.
        RuntimeError: if a prior invocation of this method already failed.
        RuntimeError: if any embedding operation was performed other than
            the one indicated by ``EMBEDFLAGS_PLANAR``.
    """
    return planarity.PGraph(graph).is_planar()


def kuratowski_edges(graph):
    """Returns a list of the edges in a minimal non-planar subgraph of the graph.

    Constructs a
    :py:class:`~planarity.express.planarity.PGraph`
    and calls its
    :py:meth:`~planarity.express.planarity.PGraph.kuratowski_edges` method.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.

    Returns:
        A list of the edges in a minimal non-planar subgraph of the graph,
        if it is non-planar, or an empty list if it is planar.

    Raises:
        ValueError: if the given graph is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if an error was encountered by C-layer methods such
            as ``gp_Embed()``.
        RuntimeError: if a prior invocation of this method already failed.
        RuntimeError: if any embedding operation was performed other than
            the one indicated by ``EMBEDFLAGS_PLANAR``.
    """
    return planarity.PGraph(graph).kuratowski_edges()


def kuratowski_subgraph(graph, output_type: str = "networkx"):
    """Returns a minimal non-planar subgraph of the graph.

    Constructs a :py:class:`~planarity.express.planarity.PGraph` using
    :py:func:`~planarity.express.planarity_functions.convert_to_pgraph` and
    calls its :py:meth:`~planarity.express.planarity.PGraph.kuratowski_edges`
    method, then converts the edge-list to the desired ``output_type`` via
    a second :py:class:`~planarity.express.planarity.PGraph` (i.e.,
    apply :py:func:`~planarity.express.planarity_functions.convert_to_pgraph`
    and :py:func:`~planarity.express.planarity_functions.convert_from_pgraph` to
    the target ``output_type``). Defaults to returning a
    :external+networkx:py:class:`networkx.Graph`.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        output_type: the target graph format; see
            :py:func:`~planarity.express.planarity_functions.convert_from_pgraph`
            for allowed types.

    Returns:
        A graph representation of the desired ``output_type`` containing a
        minimal non-planar subgraph of the input graph (might be the empty graph).

    Raises:
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if an error was encountered by C-layer methods such
            as ``gp_Embed()``.
        ImportError: On failure to import ``NetworkX`` when ``output_type`` is
            ``'networkx'``.
        ValueError: if ``output_type`` is not one of the supported graph
            representations.
        ValueError: if the ``pgraph`` holds a ``DrawPlanar`` drawing and a
            vertex label collides with one of the reserved keys
            ``'drawplanar_vertex_info'`` or ``'drawplanar_edge_info'``.
    """
    if isinstance(graph, planarity.PGraph):
        pgraph = graph
    else:
        pgraph = convert_to_pgraph(graph)

    edges = pgraph.kuratowski_edges()
    kuratowski_pgraph = convert_to_pgraph(edges)

    return convert_from_pgraph(pgraph=kuratowski_pgraph, to_type=output_type)


def ascii(graph, outfileName=None) -> str | None:
    """[DEPRECATED] Produces an ASCII rendition of the graph, if it is planar.

    .. version-deprecated:: 1.1.0
        Use :py:func:`~planarity.express.planarity_functions.draw` with
        ``output_type='text/plain'`` and ``label_type='index'`` instead.
        Refer to :external+python:ref:`warning-suppress` to suppress the
        :external+python:py:func:`warnings.warn` function.

    Calls :py:func:`~planarity.express.planarity_functions.draw` with the
    given ``outfileName``, ``output_type='text/plain'``, and
    ``label_type='index'``.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        outfileName (str): Optional file or stream name to which to write
            text.

    Returns:
        The ASCII string if no ``outfileName`` is given, or ``None`` after
        writing to file.

    Raises:
        ValueError: if the given ``graph`` is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the given ``graph`` couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        ValueError: if ``outfileName`` contains a null byte.
        RuntimeError: if a C-layer method such as ``gp_Embed()`` or rendering
            to string or to file fails.
        RuntimeError: if a prior invocation of this method already failed.
        RuntimeError: if an incompatible embedding operation, i.e.,
            anything other than ``EMBEDFLAGS_DRAWPLANAR``, was performed.
        RuntimeError: if the graph is non-planar.
    """
    warnings.warn(
        "The Express API's ascii() function is deprecated; please call draw() "
        "with output_type='text/plain' and label_type='index' instead. "
        "Please refer to the Python warnings docs for how to suppress this "
        "DeprecationWarning.",
        category=DeprecationWarning,
        stacklevel=2,
    )
    return draw(
        graph=graph,
        outfileName=outfileName,
        output_type="text/plain",
        label_type="index",
    )


def draw(
    graph,
    outfileName=None,
    output_type="image/png",
    labels=True,
    label_type="default",
    **kwargs,
) -> str | None:
    """Draws a planar graph as an image or text.

    Constructs a :py:class:`~planarity.express.planarity.PGraph` and calls its
    :py:meth:`~planarity.express.planarity.PGraph.draw` method with the
    given ``outfileName``, ``output_type``, ``labels``, and ``label_type``.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        outfileName (:obj:`str`): File to which to output the rendering.
            For text, ``'stdout'`` and ``'stderr'`` select those streams.
            Without a filename, text is returned as a string; for images,
            the caller can call
            :external+matplotlib:py:func:`matplotlib.pyplot.savefig`.
        output_type (:obj:`str`): ``'image/png'`` for image rendering, or
            ``'text/plain'`` for text rendering. Defaults to ``'image/png'``.
        labels (bool): If ``True``, vertex labels are rendered in the image.
            Otherwise, vertices are rendered unlabelled in the drawing.
        label_type (:obj:`str`): Selects which text identifies each vertex
            when ``labels`` is ``True``:

            - ``'default'``: Show the original labels from the input graph for
                ``output_type='img/png'``, or the numeric vertex indexes for
                ``output_type='text/plain'``.
            - ``'label'``: Show the original labels.
            - ``'index'``: Show the numeric vertex indexes assigned by
                the :py:class:`~planarity.express.planarity.PGraph`
                (see :py:meth:`~planarity.express.planarity.PGraph.mapping`).

            Defaults to ``'default'``.
            Text output always uses indexes; ``'label'`` is unsupported.
        **kwargs: Optional image-only figure-level parameters forwarded to
            :py:meth:`~planarity.express.planarity.PGraph.draw`. Supported keys
            are:

            - ``figsize`` and ``dpi``
            - ``pad_inches``
            - ``facecolor``
            - ``vertex_facecolor`` and ``vertex_bordercolor``
            - ``vertex_label_facecolor`` and ``vertex_label_bordercolor``
            - ``vertex_label_text.color``
            - ``vertex_label_fontconfig``
            - ``edge_linecolor``
            - ``transparent``

            Please see the :py:meth:`~planarity.express.planarity.PGraph.draw`
            documentation for more information and for default values.

    Returns:
        The text rendition when ``output_type='text/plain'`` and no
        ``outfileName`` is given, or ``None`` otherwise.

    Raises:
        ValueError: if the given ``graph`` is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the given ``graph`` couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        ValueError: if ``output_type`` is neither ``'image/png'`` nor
            ``'text/plain'``.
        ValueError: if a text filename contains a null byte.
        ValueError: if ``label_type`` is not one of ``'default'``, ``'label'``,
            or ``'index'``.
        ValueError: if text output is requested without index labels
            (i.e., if ``output_type='text/plain'`` and ``label_type`` is not
            set to ``'index'``).
        ValueError: if an unsupported keyword argument is given.
        ImportError: if dependencies from Matplotlib fail to be imported for
            image output.
        RuntimeError: if an error was encountered by C-layer methods
            such as ``gp_Embed()``.
        RuntimeError: if a prior invocation of this method already failed.
        RuntimeError: if any embedding operation was performed other than
            the one indicated by ``EMBEDFLAGS_DRAWPLANAR``.
        RuntimeError: if the graph is non-planar.
    """
    pgraph = planarity.PGraph(graph)

    try:
        return pgraph.draw(
            outfileName=outfileName,
            output_type=output_type,
            labels=labels,
            label_type=label_type,
            **kwargs,
        )
    except ImportError as import_error:
        raise ImportError(
            "Please install missing dependencies in your current environment and retry."
        ) from import_error


def read(path: str) -> planarity.PGraph:
    """Reads a graph from the file at ``path``.

    Constructs a
    :py:class:`~planarity.express.planarity.PGraph`
    populated from the contents of the file rather than from an input graph.

    Supports reading graphs from several file formats, including
    adjacency list, adjacency matrix, and graph6.

    Args:
        path (str): Path from which to read graph. Pass ``'stdin'`` to read
            from the stdin stream.

    Returns:
        A new
        :py:class:`~planarity.express.planarity.PGraph`
        populated from the file.

    Raises:
        ValueError: if ``path`` contains a null byte.
        ValueError: if ``path`` cannot be encoded as ``UTF-8`` bytes.
        RuntimeError: if the C-layer ``gp_Read()`` failed.
    """
    pg = planarity.PGraph()
    pg.read(path)
    return pg


def write(graph, path: str = "stdout", writeMode: int = WRITE_ADJLIST) -> None:
    """Writes the graph to ``path``.

    Constructs a
    :py:class:`~planarity.express.planarity.PGraph`
    and calls its
    :py:meth:`~planarity.express.planarity.PGraph.write` method with the
    specified ``path`` and ``writeMode``.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        path (str): Path to which to write graph. Defaults to ``stdout``
            stream.
        writeMode (int): Format to write the graph. Defaults to
            ``WRITE_ADJLIST``.

    Raises:
        RuntimeError: if C-layer graph datastructure is uninitialized.
        ValueError: if ``path`` contains a null byte.
        ValueError: if ``path`` cannot be encoded as ``UTF-8`` bytes.
        ValueError: if the given graph is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
        ValueError: if ``path`` contains a null byte.
        RuntimeError: if the C-layer ``gp_Write()`` failed.
    """
    planarity.PGraph(graph).write(path, writeMode)


def mapping(graph) -> dict[int, typing.Any]:
    """Returns the map of integer vertex labels to their original labels.

    Constructs a
    :py:class:`~planarity.express.planarity.PGraph`
    and calls its
    :py:meth:`~planarity.express.planarity.PGraph.mapping` method.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.

    Returns:
        A mapping between the integers assigned to the vertices, by
        :py:class:`~planarity.express.planarity.PGraph` initialization,
        and their original labels provided to
        :py:class:`~planarity.express.planarity.PGraph` initialization.

    Raises:
        ValueError: if the given graph is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
    """
    return planarity.PGraph(graph).mapping()


def convert_to_pgraph(graph):
    """Builds a :py:class:`~planarity.express.planarity.PGraph` from the graph.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`, including a
            :external+networkx:py:class:`networkx.Graph`.

    Returns:
        A :py:class:`~planarity.express.planarity.PGraph` representing the same
        graph as the input ``graph``.

    Raises:
        ValueError: if the given graph is already a
            :py:class:`~planarity.express.planarity.PGraph`.
        RuntimeError: if the graph couldn't be converted to a
            :py:class:`~planarity.express.planarity.PGraph`.
    """
    return planarity.PGraph(graph)


def _import_networkx():
    """Import NetworkX or raise an informative ImportError."""
    try:
        import networkx as nx  # pylint: disable=import-outside-toplevel
    except ImportError as networkx_import_error:
        raise ImportError(
            "NetworkX required to convert to a networkx.Graph"
        ) from networkx_import_error

    return nx


def _conversion_type_candidates():
    """Itemizes the conversion type candidates and relevant functions."""
    return {
        "networkx": {
            "default": None,
            "converter": _convert_from_pgraph_to_networkx,
        },
        "edgelist": {
            "default": list,
            "converter": lambda *args: None,
        },
        "dictofdicts": {
            "default": dict,
            "converter": _convert_pgraph_to_dictofdicts,
        },
        "dictofsets": {
            "default": dict,
            "converter": _convert_pgraph_to_dictofsets,
        },
        "dictoflists": {
            "default": dict,
            "converter": _convert_pgraph_to_dictoflists,
        },
    }


def _empty_graph(to_type):
    """For a valid ``to_type``, return an empty graph of that type."""
    empty_graphs = _conversion_type_candidates()

    if to_type == "networkx":
        nx = _import_networkx()
        empty_graphs["networkx"]["default"] = nx.Graph

    return empty_graphs[to_type]["default"]()


def _has_embedding(pgraph):
    if not isinstance(pgraph, planarity.PGraph):
        raise ValueError("Input graph is not a PGraph.")

    if not pgraph.is_graph_initialized():
        raise RuntimeError("PGraph is not initialized.")

    return pgraph.embedding_workflow_status() == planarity.OK and (
        pgraph.embed_flags()
        in (planarity.EMBEDFLAGS_PLANAR, planarity.EMBEDFLAGS_DRAWPLANAR)
    )


def convert_from_pgraph(pgraph, to_type):
    """Builds a graph representation of ``to_type`` from a
    :py:class:`~planarity.express.planarity.PGraph`.

    If the ``pgraph``'s :py:meth:`~planarity.express.planarity.PGraph.embed_planar`
    or :py:meth:`~planarity.express.planarity.PGraph.embed_drawplanar` method
    has been called and the graph is planar, the conversion preserves the
    combinatorial planar embedding: the ``'networkx'`` conversion returns a
    :external+networkx:py:class:`networkx.algorithms.planarity.PlanarEmbedding`, and the
    ``'dictoflists'``, ``'dictofsets'``, and ``'dictofdicts'`` conversions
    list each vertex's neighbors in embedding order. If
    :py:meth:`~planarity.express.planarity.PGraph.embed_drawplanar` was
    called, the ``'networkx'`` and ``'dictofdicts'`` conversions also carry
    the ``DrawPlanar`` positional data of each vertex and edge under the
    reserved keys ``'drawplanar_vertex_info'`` and
    ``'drawplanar_edge_info'``.

    Args:
        pgraph: A :py:class:`~planarity.express.planarity.PGraph` to convert.
        to_type (str): The graph representation to build. One of:

            * ``'networkx'`` - A :external+networkx:py:class:`networkx.Graph`,
                or a
                :external+networkx:py:class:`networkx.algorithms.planarity.PlanarEmbedding`
                if the ``pgraph`` holds a planar embedding; requires ``NetworkX``
                to be importable.
            * ``'edgelist'`` - A list of ``(u, v)`` edge tuples. Note that
                this representation cannot preserve isolated vertices.
            * ``'dictofdicts'`` - A dictionary mapping each vertex to a
                dictionary of its neighbors, each mapped to an empty
                ``dict``.
            * ``'dictofsets'`` - A dictionary mapping each vertex to the
                ``set`` of its neighbors.
            * ``'dictoflists'`` - A dictionary mapping each vertex to the
                ``list`` of its neighbors.

            The four representations other than ``'networkx'`` are the graph
            formats accepted by
            :py:class:`~planarity.express.planarity.PGraph` and illustrated in
            ``examples/express/graph_formats.py``. If the ``pgraph`` holds a
            planar embedding, each adjacency representation lists the
            neighbors of every vertex in embedding order; otherwise the
            neighbors are listed in the order of the PGraph's edges. Either
            way, each undirected edge appears in both directions, for
            ``'dictoflists'``, ``'dictofsets'``, and ``'dictofdicts'`` alike.

    Returns:
        The graph in the requested representation.

    Raises:
        ImportError: On failure to import ``NetworkX`` when ``to_type`` is
            ``'networkx'``.
        ValueError: if ``to_type`` is not one of the supported graph
            representations.
        ValueError: if the ``pgraph`` holds a ``DrawPlanar`` drawing and a
            vertex label collides with one of the reserved keys
            ``'drawplanar_vertex_info'`` or ``'drawplanar_edge_info'``.
    """
    if not isinstance(pgraph, planarity.PGraph):
        raise ValueError("Input graph is not a PGraph.")

    if to_type not in (valid_to_types := _conversion_type_candidates()):
        raise ValueError(
            "When converting from PGraph, the to_type must be one of "
            f"{', '.join(repr(t) for t in valid_to_types)}, "
            f"not '{to_type}'"
        )

    if not pgraph.is_graph_initialized():
        return _empty_graph(to_type)

    workflow_status = pgraph.embedding_workflow_status()
    if workflow_status not in (planarity.OK, planarity.NONEMBEDDABLE):
        raise RuntimeError("Unable to convert because PGraph is in an error state.")

    if to_type == "edgelist":
        return pgraph.edges(include_drawplanar_edge_info=False)

    return _conversion_type_candidates()[to_type]["converter"](pgraph)


def _convert_from_pgraph_to_networkx(pgraph):
    """Builds a NetworkX graph from a
    :py:class:`~planarity.express.planarity.PGraph`, preserving a planar
    embedding or ``DrawPlanar`` drawing when the ``pgraph`` holds one.

    Args:
        pgraph: A :py:class:`~planarity.express.planarity.PGraph` to convert.

    Returns:
        A :external+networkx:py:class:`networkx.algorithms.planarity.PlanarEmbedding`
        if the ``pgraph`` holds a planar embedding or drawing (with
        ``drawplanar_vertex_info`` node metadata and ``drawplanar_edge_info``
        edge metadata in the drawing case), and a
        :external+networkx:py:class:`networkx.Graph` otherwise.

    Raises:
        ImportError: On failure to import ``NetworkX``.
    """
    nx = _import_networkx()

    if not pgraph.is_graph_initialized():
        return nx.Graph()

    has_embedding = (
        pgraph.embedding_workflow_status() == planarity.OK
        and pgraph.embed_flags()
        in (planarity.EMBEDFLAGS_PLANAR, planarity.EMBEDFLAGS_DRAWPLANAR)
    )

    if not has_embedding:
        graph = nx.Graph()
        graph.add_nodes_from(pgraph.nodes())
        graph.add_edges_from(pgraph.edges())

        return graph

    has_drawing = pgraph.embed_flags() == planarity.EMBEDFLAGS_DRAWPLANAR
    adjacency = pgraph.adjacency_lists()

    embedding = nx.PlanarEmbedding()
    for node, neighbors in adjacency.items():
        reference_neighbor = None
        for neighbor in neighbors:
            if reference_neighbor is None:
                embedding.add_half_edge_first(node, neighbor)
            else:
                embedding.add_half_edge_ccw(node, neighbor, reference_neighbor)
            reference_neighbor = neighbor

    if has_drawing:
        for node, vertex_info in pgraph.nodes(include_drawplanar_vertex_info=True):
            embedding.nodes[node]["drawplanar_vertex_info"] = vertex_info
        for u, v, edge_info in pgraph.edges(include_drawplanar_edge_info=True):
            embedding[u][v]["drawplanar_edge_info"] = edge_info
            embedding[v][u]["drawplanar_edge_info"] = edge_info

    return embedding


def _convert_pgraph_to_dictofdicts(pgraph):
    if _has_embedding(pgraph):
        return _embedded_pgraph_to_dictofdicts(pgraph)

    graph = {node: {} for node in pgraph.nodes()}
    for u, v in pgraph.edges():
        graph[u][v] = {}
        graph[v][u] = {}

    return graph


def _embedded_pgraph_to_dictofdicts(pgraph):
    """Builds a dictofdicts from a :py:class:`~planarity.express.planarity.PGraph`
    that holds a planar embedding, listing each vertex's neighbors in
    embedding order and, for a ``DrawPlanar`` drawing, adding the reserved
    ``'drawplanar_vertex_info'`` and ``'drawplanar_edge_info'`` entries.

    Args:
        pgraph: A :py:class:`~planarity.express.planarity.PGraph` holding a
            planar embedding.

    Returns:
        A dictionary mapping each vertex to a dictionary of its neighbors in
        embedding order, each mapped to an empty ``dict`` (or to a ``dict``
        carrying ``'drawplanar_edge_info'`` for a drawing).

    Raises:
        ValueError: if the ``pgraph`` holds a ``DrawPlanar`` drawing and a
            vertex label collides with one of the reserved keys
            ``'drawplanar_vertex_info'`` or ``'drawplanar_edge_info'``.
    """
    has_drawing = pgraph.embed_flags() == planarity.EMBEDFLAGS_DRAWPLANAR

    adjacency = pgraph.adjacency_lists()

    vertex_infos = {}
    edge_infos = {}
    if has_drawing:
        for reserved_key in (
            "drawplanar_vertex_info",
            "drawplanar_edge_info",
        ):
            if reserved_key in adjacency:
                raise ValueError(
                    f"planarity: Unable to add {reserved_key} to the "
                    "dictofdicts conversion because a vertex already has "
                    f"that name."
                )

        vertex_infos = dict(pgraph.nodes(include_drawplanar_vertex_info=True))
        edge_infos = {}
        for u, v, edge_info in pgraph.edges(include_drawplanar_edge_info=True):
            edge_infos[(u, v)] = edge_info
            edge_infos[(v, u)] = edge_info

    graph = {}
    for node, neighbors in adjacency.items():
        inner = {}
        for neighbor in neighbors:
            edge_data = {}
            if has_drawing:
                edge_data["drawplanar_edge_info"] = edge_infos.get((node, neighbor), {})
            inner[neighbor] = edge_data

        if has_drawing:
            inner["drawplanar_vertex_info"] = vertex_infos.get(node, {})

        graph[node] = inner

    return graph


def _convert_pgraph_to_dictofsets(pgraph):
    if _has_embedding(pgraph):
        return {
            node: set(neighbors) for node, neighbors in pgraph.adjacency_lists().items()
        }

    graph = {node: set() for node in pgraph.nodes()}
    for u, v in pgraph.edges():
        graph[u].add(v)
        graph[v].add(u)

    return graph


def _convert_pgraph_to_dictoflists(pgraph):
    if _has_embedding(pgraph):
        return {
            node: list(neighbors)
            for node, neighbors in pgraph.adjacency_lists().items()
        }

    graph = {node: [] for node in pgraph.nodes()}
    for u, v in pgraph.edges():
        graph[u].append(v)
        graph[v].append(u)

    return graph


def pgraph_graph(graph):
    """[DEPRECATED] Builds a :py:class:`~planarity.express.planarity.PGraph` from the graph.

    .. version-deprecated:: 1.1.0
        Use :py:func:`~planarity.express.planarity_functions.convert_to_pgraph`
        instead.
        Refer to :external+python:ref:`warning-suppress` to suppress the
        :external+python:py:func:`warnings.warn` function.

    Args:
        graph: A graph specified in a format that may be converted to a
            :py:class:`~planarity.express.planarity.PGraph`, including a
            :external+networkx:py:class:`networkx.Graph`.

    Returns:
        A :py:class:`~planarity.express.planarity.PGraph` representing the same
        graph as the input ``graph``.
    """  # noqa: E501
    warnings.warn(
        "The Express API's pgraph_graph() function is deprecated; please call "
        "convert_to_pgraph() instead. Please refer to the Python warnings docs "
        "for how to suppress this DeprecationWarning.",
        category=DeprecationWarning,
        stacklevel=2,
    )
    return planarity.PGraph(graph)


def networkx_graph(pgraph):
    """[DEPRECATED] Builds a :external+networkx:py:class:`networkx.Graph` from a :py:class:`~planarity.express.planarity.PGraph`.

    .. version-deprecated:: 1.1.0
        Use :py:func:`~planarity.express.planarity_functions.convert_from_pgraph`
        with ``to_type='networkx'`` instead.
        Refer to :external+python:ref:`warning-suppress` to suppress the
        :external+python:py:func:`warnings.warn` function.

    Args:
        pgraph: A :py:class:`~planarity.express.planarity.PGraph` to convert to
            a A :external+networkx:py:class:`networkx.Graph`.

    Returns:
        A :external+networkx:py:class:`networkx.Graph` built from a
        :py:class:`~planarity.express.planarity.PGraph`.

    Raises:
        ImportError: On failure to import ``NetworkX``.
    """  # noqa: E501 pylint: disable=line-too-long
    warnings.warn(
        "The Express API's networkx_graph() function is deprecated; please "
        "call convert_from_pgraph() with to_type='networkx' instead. Please "
        "refer to the Python warnings docs for how to suppress this "
        "DeprecationWarning.",
        category=DeprecationWarning,
        stacklevel=2,
    )
    nx = _import_networkx()
    graph = nx.Graph()
    graph.add_nodes_from(pgraph.nodes(include_drawplanar_vertex_info=True))
    graph.add_edges_from(pgraph.edges(include_drawplanar_edge_info=True))
    return graph
