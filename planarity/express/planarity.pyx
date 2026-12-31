#!python
# cython: embedsignature=True

"""Wrapper for Boyer's (c) planarity algorithms."""
from libc.stdlib cimport free

import typing
import warnings

from planarity.express cimport cplanarity

cdef class PGraph:
    """Wraps a C-layer graph data structure instance and retains node label data from
    the caller.

    .. Note::
        This Cython class is marked as ``final``, and therefore cannot be
        subclassed.

    Attributes:
        theGraph: The C-layer graph data structure instance wrapped by the
            :py:class:`~planarity.express.planarity.PGraph`.
        nodemap (dict[typing.Any, int]): the mapping of original labels to the
            internal vertex indexes.
        reverse_nodemap (dict[int, typing.Any]): The mapping of internal vertex
            indexes to their original labels.
        _embedding_workflow_status (int): Indicates the status of the embedding
            workflow; the value is not meaningful until after an embedding
            workflow method such as one of the following has been called:

            - :py:meth:`~planarity.express.planarity.PGraph.is_planar`
            - :py:meth:`~planarity.express.planarity.PGraph.embed_planar`
            - :py:meth:`~planarity.express.planarity.PGraph.embed_drawplanar`

            Note that these are called by several of the other member methods.

            After the embedding workflow has commenced, may take on the values
            ``cplanarity.OK``, ``cplanarity.NONEMBEDDABLE``, or
            ``cplanarity.NOTOK``.
    """
    cdef cplanarity.graphP theGraph
    cdef dict nodemap
    cdef dict reverse_nodemap
    cdef int _embedding_workflow_status

    def __cinit__(self):
        """Allocate C-layer graph datastructure."""
        self.theGraph = cplanarity.gp_New()
        if self.theGraph == NULL:
            raise MemoryError(
                "planarity: Failed to allocate C-layer graph datastructure."
            )

    def __init__(self, graph: (
                                None
                                | networkx.Graph
                                | dict[typing.Any, collections.abc.Iterable[typing.Any]]
                                | list[list[typing.Any] | tuple[typing.Any, typing.Any]]
                            ) = None):
        """Initialize :py:class:`~planarity.express.planarity.PGraph` from an input
        graph.

        Args:
            graph: Input graph to use to populate the C-layer graph data
                structure instance. If ``None`` supplied, the C-layer graph
                datastructure allocated by ``__cinit__()``, as well as the
                :py:attr:`~planarity.express.planarity.PGraph.nodemap` and
                :py:attr:`~planarity.express.planarity.PGraph.reverse_nodemap`,
                must be populated by a call to
                :py:meth:`~planarity.express.planarity.PGraph.read`.

        Raises:
            ValueError: if the given graph is already a
                :py:class:`~planarity.express.planarity.PGraph`.
            RuntimeError: if the graph couldn't be converted to a
                :py:class:`~planarity.express.planarity.PGraph`.
            RuntimeError: if an error was encountered by the C-layer functions
                ``gp_EnsureVertexCapacity()`` or ``gp_DynamicAddEdge()``.
        """
        cdef int status

        # NOTE: To distinguish between an OK result for the embedding operation
        # and not having yet performed the embedding operation, you must call
        # gp_GetEmbedFlags(); if the flags are nonzero, then the embedding
        # operation has previously been performed, and you must discern what
        # should be done based on the workflow status.
        self._embedding_workflow_status = cplanarity.OK

        if graph is None:
            self.nodemap = dict()
            self.reverse_nodemap = dict()
            return

        if isinstance(graph, PGraph):
            raise ValueError(
                "Initializing a PGraph with a PGraph is not supported at this "
                "time."
            )

        # Guess input type
        if hasattr(graph, 'nodes'):
            # NetworkX graph
            nodes = list(graph.nodes())
            edges = list(graph.edges())
        elif hasattr(graph, 'keys'):
            # Adjacency dict of dicts|sets|lists
            nodes = graph.keys()
            edges = []
            seen = set()
            for node, adj in graph.items():
                nbrs = [n for n in adj if n not in seen]
                num_nbrs = len(nbrs)
                edges.extend(zip([node] * num_nbrs, nbrs))
                seen.add(node)
        else:
            # Edge list (list of lists|tuples)
            try:
                nodes = {node for sublist in graph for node in sublist}
            except Exception as type_inference_error:
                raise RuntimeError(
                    "planarity: Unable to initialize PGraph with unknown input "
                    "type."
                ) from type_inference_error

            try:
                nodes = sorted(nodes)
            except TypeError:
                # If the node label type doesn't implement __lt__(), then we are
                # unable to sort the nodes, and therefore can't guarantee
                # consistent label node ordering across sessions.
                pass

            edges = graph

        n = len(nodes)

        if n == 0:
            self.nodemap = dict()
            self.reverse_nodemap = dict()
            return

        status = cplanarity.gp_EnsureVertexCapacity(self.theGraph, n)
        if status != cplanarity.OK:
            raise RuntimeError(
                "planarity: Failed to initialize datastructures to represent "
                f"a graph of order {n}"
            )

        vertex_lower_bound = cplanarity.gp_LowerBoundVertices(self.theGraph)
        vertex_upper_bound = cplanarity.gp_UpperBoundVertices(self.theGraph)
        self.nodemap = dict(
            zip(
                nodes,
                range(
                    vertex_lower_bound,
                    vertex_upper_bound
                )
            )
        )
        self.reverse_nodemap = dict(
            zip(
                range(
                    vertex_lower_bound,
                    vertex_upper_bound
                ),
                nodes
            )
        )

        # add the edges and check return
        seen = set()
        for u, v in edges:
            if (u, v) not in seen and (v, u) not in seen:
                status = (
                    cplanarity.gp_DynamicAddEdge(
                        self.theGraph,
                        self.nodemap[u],
                        0,
                        self.nodemap[v],
                        0
                    )
                )

                if status != cplanarity.OK:
                    raise RuntimeError(
                        f"planarity: Failed to add edge ({u}, {v})."
                    )

                seen.add((u, v))
            else:
                # TODO: Might need to update this in the future with multigraphs
                warnings.warn(f"planarity: Ignoring parallel edge {u}-{v}")

    def __str__(self):
        repr_str = "PGraph "
        order = 0
        if not self.is_graph_initialized():
            repr_str += "is not initialized; "
            edges = []
            mapping = {}
        else:
            order = len(self.nodes())
            edges = self.edges()
            mapping = self.mapping()

        return repr_str + f"has {order=} and {edges=} with {mapping=}"

    def __dealloc__(self):
        if self.theGraph != NULL:
            cplanarity.gp_Free(&self.theGraph)

    def is_graph_initialized(self) -> bool:
        """Determines if graph has been initialized by polling ``gp_GetN()``.

        Returns:
            ``True`` if the graph has been initialized, either upon
            :py:class:`~planarity.express.planarity.PGraph`'s initialization, or
            after :py:meth:`~planarity.express.planarity.PGraph.read`. If the
            pointer to the underlying C-layer graph datastructure is ``NULL``,
            or if ``cplanarity.gp_GetN()`` returns 0, returns ``False``.
        """
        if self.theGraph == NULL or cplanarity.gp_GetN(self.theGraph) == 0:
            return False

        return True

    def embed_planar(self) -> None:
        """Performs the ``PLANAR`` embed operation, if not yet performed.

        .. note::
            If a user has a graph in any format we support (such as a
            :external+networkx:py:class:`networkx.Graph`), then the user can call
            :py:func:`~planarity.express.planarity_functions.convert_to_pgraph`,
            then invoke this function to perform the embedding operation, and
            then get the results by calling
            :py:func:`~planarity.express.planarity_functions.convert_from_pgraph`.

            If the graph is not planar, then the converted graph would contain
            only a minimal non-planar subgraph. If the graph is planar, and the
            user's desired conversion format supports the preservation of
            adjacency list order, then the converted graph would include the
            rotation scheme that expresses the combinatorial planar embedding.

        Raises:
            RuntimeError: If C-layer graph datastructure is uninitialized.
            RuntimeError: if an error was encountered by C-layer methods such
                as ``gp_Embed()``.
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if any embedding operation other than PLANAR has been
                performed on the graph.
        """
        cdef int status
        cdef int embedFlags

        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to perform embedding operation on an "
                "uninitialized graph."
            )

        embedFlags = cplanarity.gp_GetEmbedFlags(self.theGraph)
        if (
                embedFlags == cplanarity.EMBEDFLAGS_PLANAR and
                (
                    self._embedding_workflow_status in
                    (
                        cplanarity.OK, cplanarity.NONEMBEDDABLE
                    )
                )
        ):
            return

        if embedFlags != 0:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: An incompatible embedding operation has already "
                "been performed on this graph."
            )

        status = cplanarity.gp_ExtendWith_Planarity(self.theGraph)
        if status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Failed to extend graph with planarity structures."
            )

        status = cplanarity.gp_Embed(
            self.theGraph, cplanarity.EMBEDFLAGS_PLANAR
        )

        self._embedding_workflow_status = status

        if status != cplanarity.OK and status != cplanarity.NONEMBEDDABLE:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError("planarity: Embedding operation failed.")

        status = cplanarity.gp_SortVertices(self.theGraph)
        if status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Encountered error when restoring vertex indexes "
                "using gp_SortVertices()."
            )

    def embed_drawplanar(self) -> None:
        """Performs the ``DRAWPLANAR`` embed operation, if not yet performed.

        .. note::
            If a user has a graph in any format we support (such as a
            :external+networkx:py:class:`networkx.Graph`), first determine
            whether the graph is planar by calling
            :py:func:`~planarity.express.planarity_functions.is_planar`.

            Given a planar graph, a user can first call
            :py:func:`~planarity.express.planarity_functions.convert_to_pgraph`,
            and then invoke this method to produce the planar embedding and
            planar drawing, i.e., the vertex and edge positions and ranges
            of a visibility representation. The user may then get these results
            by calling
            :py:func:`~planarity.express.planarity_functions.convert_from_pgraph`
            to convert to a format that supports storing the planar embedding
            and planar drawing information.

        Raises:
            RuntimeError: If C-layer graph datastructure is uninitialized.
            RuntimeError: if an error was encountered by C-layer methods such
                as ``gp_Embed()``.
            RuntimeError: if the given graph is non-planar
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if any embedding operation other than ``DRAWPLANAR``
                has been performed on the graph.
        """
        cdef int status
        cdef int embedFlags

        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to perform embedding operation on an "
                "uninitialized graph."
            )

        embedFlags = cplanarity.gp_GetEmbedFlags(self.theGraph)
        if embedFlags == cplanarity.EMBEDFLAGS_DRAWPLANAR:
            if self._embedding_workflow_status == cplanarity.OK:
                return

            if self._embedding_workflow_status == cplanarity.NONEMBEDDABLE:
                self._embedding_workflow_status = cplanarity.NOTOK
                raise RuntimeError(
                    "planarity: Graph is non-planar."
                )

        if embedFlags != 0:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: An incompatible embedding operation has already "
                "been performed on this graph."
            )

        status = cplanarity.gp_ExtendWith_DrawPlanar(self.theGraph)
        if status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Failed to extend graph with drawplanar structures."
            )

        status = cplanarity.gp_Embed(
            self.theGraph, cplanarity.EMBEDFLAGS_DRAWPLANAR
        )

        self._embedding_workflow_status = status

        if status == cplanarity.NONEMBEDDABLE:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError("planarity: Graph is non-planar.")

        if status != cplanarity.OK:
            raise RuntimeError(
                "planarity: Encountered error on gp_Embed() operation for "
                "DrawPlanar"
            )

        status = cplanarity.gp_SortVertices(self.theGraph)
        if status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Encountered error when restoring vertex indexes "
                "using gp_SortVertices()."
            )

    def is_planar(self) -> bool:
        """Tests whether or not the graph is planar.

        Invokes the C-layer ``gp_Embed()`` with the ``EMBEDFLAGS_PLANAR`` flag.

        Returns:
            ``True`` if the graph is planar, or ``False`` if not.

        Raises:
            RuntimeError: If C-layer graph datastructure is uninitialized.
            RuntimeError: if an error was encountered by C-layer methods such
                as ``gp_Embed()``.
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if any embedding operation was performed other than
                the one indicated by ``EMBEDFLAGS_PLANAR``.
        """
        self.embed_planar()
        if self._embedding_workflow_status == cplanarity.OK:
            return True

        if  self._embedding_workflow_status == cplanarity.NONEMBEDDABLE:
            return False

    def kuratowski_edges(
        self,
    ) -> list[
        tuple[typing.Any, typing.Any]
    ] | list[tuple[typing.Any, typing.Any, dict[str, int]]]:
        """Returns a list of the edges in a minimal non-planar subgraph of the graph.

        Returns:
            A list of the edges in a minimal non-planar subgraph of the graph,
            if it is non-planar, or an empty list if it is planar.

        Raises:
            RuntimeError: If C-layer graph datastructure is uninitialized.
            RuntimeError: if an error was encountered by C-layer methods such
                as ``gp_Embed()``.
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if any embedding operation was performed other than
                the one indicated by ``EMBEDFLAGS_PLANAR``.
        """
        if self.is_planar():
            return []
        elif self._embedding_workflow_status == cplanarity.NONEMBEDDABLE:
            return self.edges(include_drawplanar_edge_info=False)

    def nodes(
        self, include_drawplanar_vertex_info=False
    ) -> list[typing.Any] | list[tuple[typing.Any, dict[str, int]]]:
        """Returns the graph's nodes (with original labels) and optional ``DrawPlanar``
        positional data.

        Args:
            include_drawplanar_vertex_info (bool): indicates whether or not to
                include the ``DrawPlanar`` vertex positional info. Defaults to
                ``False``.

        Returns:
            Either a list of the graph's nodes with their original labels, or a
            list of tuples where the first element is the original label and the
            second element is a dictionary providing the values for
            ``vertex_position``, ``vertex_start``, and ``vertex_end`` from the
            ``DrawPlanar`` context.

        Raises:
            RuntimeError: If C-layer graph datastructure is uninitialized.
        """
        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to fetch nodes of an uninitialized graph."
            )

        vertex_lower_bound = cplanarity.gp_LowerBoundVertices(self.theGraph)
        vertex_upper_bound = cplanarity.gp_UpperBoundVertices(self.theGraph)
        r = self.reverse_nodemap
        nodes=[]

        # NOTE: This range() intentionally excludes the vertex_upper_bound
        for v in range(vertex_lower_bound, vertex_upper_bound):
            if include_drawplanar_vertex_info:
                drawplanar_vertex_info = {}

                vertex_position = (
                    cplanarity.gp_DrawPlanar_GetVertexPosition(
                        self.theGraph, v
                    )
                )
                vertex_start = (
                    cplanarity.gp_DrawPlanar_GetVertexStart(
                        self.theGraph, v
                    )
                )
                vertex_end = (
                    cplanarity.gp_DrawPlanar_GetVertexEnd(
                        self.theGraph, v
                    )
                )

                # NOTE: The DrawPlanar context data gives geometric positioning;
                # a value of -1 indicates an error state, and therefore the
                # drawplanar_vertex_info should not be included (i.e., the
                # final tuple member will be an empty dict)
                if (
                    vertex_position > -1 and
                    vertex_start > -1 and
                    vertex_end > -1
                ):
                    drawplanar_vertex_info.update(
                        vertex_position=vertex_position,
                        vertex_start=vertex_start,
                        vertex_end=vertex_end,
                    )

                nodes.append((r[v], drawplanar_vertex_info))
            else:
                nodes.append((r[v]))

        return nodes

    def edges(
        self, include_drawplanar_edge_info=False
    ) -> list[
        tuple[typing.Any, typing.Any]
    ] | list[tuple[typing.Any, typing.Any, dict[str, int]]]:
        """Returns the graph's edges (with original node labels) and optional
        ``DrawPlanar`` positional data.

        Args:
            include_drawplanar_edge_info (bool): indicates whether or not to
                include the ``DrawPlanar`` edge positional info. Defaults to
                ``False``.

        Returns:
            Either a list of tuples representing the graph's edges with their
            original node labels, or a list of tuples with the first element
            being the initial vertex, the second element being its neighbor, and
            the final element being a dictionary providing the values for
            ``edge_position``, ``edge_start``, and ``edge_end`` from the
            ``DrawPlanar`` context.

        Raises:
            RuntimeError: if C-layer graph datastructure is uninitialized.
        """
        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to fetch edges of an uninitialized graph."
            )

        edges = []
        r = self.reverse_nodemap
        vertex_lower_bound = cplanarity.gp_LowerBoundVertices(self.theGraph)
        vertex_upper_bound = cplanarity.gp_UpperBoundVertices(self.theGraph)

        # NOTE: This range() intentionally excludes the vertex_upper_bound
        for v in range(vertex_lower_bound, vertex_upper_bound):
            e = cplanarity.gp_GetFirstEdge(self.theGraph, v)
            while cplanarity.gp_IsEdge(self.theGraph, e):
                nbr = cplanarity.gp_GetNeighbor(self.theGraph, e)
                # If nbr is not NIL, then e must be in-use; we also test nbr > v
                # to ensure we are not doubling-up and including information
                # from each half-edge.
                if nbr != cplanarity.NIL and nbr > v:
                    if include_drawplanar_edge_info:
                        drawplanar_edge_info = {}

                        edge_position = (
                            cplanarity.gp_DrawPlanar_GetEdgePosition(
                                self.theGraph, e
                            )
                        )
                        edge_start = (
                            cplanarity.gp_DrawPlanar_GetEdgeStart(
                                self.theGraph, e
                            )
                        )
                        edge_end = (
                            cplanarity.gp_DrawPlanar_GetEdgeEnd(
                                self.theGraph, e
                            )
                        )

                        # NOTE: The DrawPlanar context data gives geometric
                        # positioning; a value of -1 indicates an error state,
                        # and therefore the drawplanar_edge_info should not be
                        # included (i.e., the final tuple member will be an
                        # empty dict)
                        if (
                            edge_position > -1 and
                            edge_start > -1 and
                            edge_end > -1
                        ):
                            drawplanar_edge_info.update(
                                edge_position=edge_position,
                                edge_start=edge_start,
                                edge_end=edge_end,
                            )

                        edges.append((r[v], r[nbr], drawplanar_edge_info))
                    else:
                        edges.append((r[v], r[nbr]))

                e = cplanarity.gp_GetNextEdge(self.theGraph, e)

        return edges

    def embedding_workflow_status(self) -> int:
        """Returns the status of the PGraph's embedding workflow.

        Returns:
            The status of the embedding workflow - ``cplanarity.OK`` if the
            most recent embedding operation succeeded, or
            ``cplanarity.NONEMBEDDABLE`` if the graph was found to be
            non-planar by an embedding operation. The value is not meaningful
            until after an embedding operation has been performed; use
            :py:meth:`~planarity.express.planarity.PGraph.embed_flags` to
            determine which embedding operation, if any, has been performed.
        """
        return self._embedding_workflow_status

    def embed_flags(self) -> int:
        """Returns the embedFlags of the underlying C-layer graph.

        Returns:
            The embedFlags of the C-layer ``graphP`` - nonzero once an embedding
            operation has been performed, e.g. ``EMBEDFLAGS_PLANAR`` after
            :py:meth:`~planarity.express.planarity.PGraph.embed_planar` or
            ``EMBEDFLAGS_DRAWPLANAR`` after
            :py:meth:`~planarity.express.planarity.PGraph.embed_drawplanar`.

        Raises:
            RuntimeError: if C-layer graph datastructure is uninitialized.
        """
        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to fetch embed flags of an uninitialized "
                "graph."
            )

        return cplanarity.gp_GetEmbedFlags(self.theGraph)

    def adjacency_lists(self) -> dict[typing.Any, list[typing.Any]]:
        """Returns the graph's adjacency lists (with original node labels).

        The adjacency list of each vertex is given in the graph's stored
        adjacency order; after a successful
        :py:meth:`~planarity.express.planarity.PGraph.embed_planar` or
        :py:meth:`~planarity.express.planarity.PGraph.embed_drawplanar`,
        that order is the circular order of the combinatorial planar
        embedding.

        Returns:
            A dictionary mapping each vertex, by original label, to the list
            of its neighbors, by original label, in stored adjacency order.
            Each undirected edge appears in the lists of both its endpoints.

        Raises:
            RuntimeError: if C-layer graph datastructure is uninitialized.
        """
        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to fetch adjacency lists of an "
                "uninitialized graph."
            )

        adjacency = {}
        r = self.reverse_nodemap
        vertex_lower_bound = cplanarity.gp_LowerBoundVertices(self.theGraph)
        vertex_upper_bound = cplanarity.gp_UpperBoundVertices(self.theGraph)

        # NOTE: This range() intentionally excludes the vertex_upper_bound
        for v in range(vertex_lower_bound, vertex_upper_bound):
            neighbors = []
            e = cplanarity.gp_GetFirstEdge(self.theGraph, v)
            while cplanarity.gp_IsEdge(self.theGraph, e):
                nbr = cplanarity.gp_GetNeighbor(self.theGraph, e)
                if nbr != cplanarity.NIL:
                    neighbors.append(r[nbr])
                e = cplanarity.gp_GetNextEdge(self.theGraph, e)
            adjacency[r[v]] = neighbors

        return adjacency

    def ascii(self, str outfileName=None) -> str | None:
        """[DEPRECATED] Produces an ASCII rendition of the graph, if it is planar.

        .. version-deprecated:: 1.1.0
            This method will be removed in the next major version release,
            2.0.0. Use :py:meth:`~planarity.express.planarity.PGraph.draw` with
           ``output_type='text/plain'`` and ``label_type='index'`` instead.
            Refer to :external+python:ref:`warning-suppress` to
            suppress the :external+python:py:func:`warnings.warn` function.

        Calls :py:meth:`~planarity.express.planarity.PGraph.draw` with
        ``output_type='text/plain'`` and ``label_type='index'``.

        Args:
            outfileName (str): Optional file or stream name to which to write
                text.

        Returns:
            The ASCII string produced by ``gp_DrawPlanar_RenderToString()`` when
            no ``outfileName`` is given, or ``None`` after calling
            ``gp_DrawPlanar_RenderToFile()``.

        Raises:
            ValueError: if ``outfileName`` contains a null byte.
            RuntimeError: if C-layer graph datastructure is uninitialized.
            RuntimeError: if a C-layer method such as ``gp_Embed()`` or
                rendering to string or to file fails.
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if an incompatible embedding operation, i.e.,
                 anything other than ``EMBEDFLAGS_DRAWPLANAR``, was performed.
            RuntimeError: if the graph is non-planar.
        """
        warnings.warn(
            "PGraph's ascii() method is deprecated; please call PGraph's "
            "draw() method with output_type='text/plain' and "
            "label_type='index' instead. Please refer to the Python "
            "warnings docs for how to suppress this DeprecationWarning.",
            category=DeprecationWarning
        )

        return self.draw(
            outfileName=outfileName,
            output_type='text/plain',
            label_type='index',
        )

    def draw(
        self,
        str outfileName=None,
        str output_type='image/png',
        bool labels=True,
        str label_type='default',
        **kwargs
    ) -> str | None:
        """Draws a planar graph as an image or text.

        Image output uses Matplotlib, preserving the existing drawing behavior.
        Text output uses the C renderer with numeric vertex indexes.

        Args:
            outfileName (:obj:`str`): File to which to output the rendering.
                For text, ``'stdout'`` and ``'stderr'`` select those streams.
                Without a filename, text is returned as a string; for images,
                the caller can call
                :external+matplotlib:py:func:`matplotlib.pyplot.savefig`.
            output_type (:obj:`str`): ``'image/png'`` for image rendering, or
                ``'text/plain'`` for text rendering. Default is ``'image/png'``.
            labels (bool): If ``True``, vertex labels are rendered in the image
                drawing. Otherwise, vertices are rendered unlabelled in the
                drawing. If a label's rendered width would exceed its vertex's
                own bounding rectangle, the label is truncated with a trailing
                ``...`` so it stays within that rectangle.
                The vertex's geometry itself is never resized to accommodate a
                label.
            label_type (:obj:`str`): Selects which text identifies each vertex
                when ``labels`` is ``True`` :

                - ``'default'``: Show the original labels from the input graph
                    for ``output_type='img/png'``, or the numeric vertex indexes
                    for ``output_type='text/plain'``.
                - ``'label'``: Show the original labels.
                - ``'index'``: Show the numeric vertex indexes assigned by
                    the :py:class:`~planarity.express.planarity.PGraph` (see
                    :py:meth:`~planarity.express.planarity.PGraph.mapping`).

                Defaults to ``'default'``.
                Text output always uses indexes; ``'label'`` is unsupported.
            **kwargs: Optional image-only figure-level parameters to apply to the
                current figure after it is cleared. Supported keys are:

                - ``figsize`` and ``dpi``: Control figure size and resolution.
                - ``pad_inches``: The image is saved with a tight bounding
                    box (``bbox_inches="tight"``), where ``pad_inches``
                    gives the padding, in inches, around the drawing. If not
                    given, ``pad_inches`` defaults to 0.1, while a value of
                    0.0 causes the drawing to extend to the borders of the
                    image.
                - ``facecolor``: Sets the figure background (default
                    ``'#ffffff'``).
                - ``vertex_facecolor`` and ``vertex_bordercolor`` set vertex
                    rectangle colors; omitted values use Matplotlib's patch
                    defaults.
                - ``vertex_label_facecolor`` and ``vertex_label_bordercolor``:
                    Set label rectangle colors (defaults ``'white'`` and
                    ``'black'``).
                - ``vertex_label_text.color``: Sets the color of the label text
                    (default ``'black'``). Since the name contains a dot, pass
                    it by unpacking a dictionary, for example
                    ``draw(**{'vertex_label_text.color': 'red'})``.
                - ``vertex_label_fontconfig``: Dictionary that controls the font
                    of the label text. The keys have the same names and meanings
                    as the corresponding Matplotlib ``rcParams``; omitted keys
                    use Matplotlib's defaults. Supported keys are:

                    - ``'font.family'``: ``'serif'``, ``'sans-serif'``, a font
                        name such as ``'Times New Roman'``, or a list of these.
                    - ``'font.serif'`` and ``'font.sans-serif'``: Lists of font
                        names to try, in order, when ``'font.family'`` is
                        ``'serif'`` or ``'sans-serif'``, respectively.
                    - ``'font.size'``: Point size, such as ``18``.
                    - ``'font.weight'``: Thickness, such as ``'bold'``.
                    - ``'font.style'``: ``'normal'``, ``'italic'``, or
                        ``'oblique'``.

                - ``edge_linecolor``: Set edge colors (default Matplotlib line
                    color).
                - ``transparent`` (default ``False``) makes the figure and axes
                    backgrounds transparent when saving to ``outfileName``; it
                    does not remove matching colors from vertices or labels.

                If no options are specified, Matplotlib's defaults are used to
                render the plot.

        Returns:
            The text rendition when ``output_type='text/plain'`` and no
            ``outfileName`` is given, or ``None`` otherwise.

        Raises:
            ValueError: if ``output_type`` is neither ``'image/png'`` nor
                ``'text/plain'``.
            ValueError: if the ``outfileName`` filename contains a null byte.
            ValueError: if the ``outfileName`` cannot be encoded as ``UTF-8``
                bytes.
            ValueError: if ``label_type`` is not one of ``'default'``,
                ``'label'``, or ``'index'``.
            ValueError: if text output is requested without index labels
                (i.e., if ``output_type='text/plain'`` and ``label_type`` is not
                set to ``'index'``).
            ValueError: if an unsupported keyword argument is given.
            ValueError: if ``vertex_label_fontconfig`` contains an unsupported
                key.
            RuntimeError: if C-layer graph datastructure is uninitialized.
            ImportError: if dependencies from Matplotlib fail to be imported
                for image output.
            RuntimeError: if an error was encountered by C-layer methods
                such as ``gp_Embed()``, ``gp_DrawPlanar_RenderToFile()``, or
                ``gp_DrawPlanar_RenderToString()``.
            RuntimeError: if a prior invocation of this method already failed.
            RuntimeError: if any embedding operation was performed other than
                the one indicated by ``EMBEDFLAGS_DRAWPLANAR``.
            RuntimeError: if the graph is non-planar.
            ValueError: if the ``outfileName``cannot be encoded as ``UTF-8``
                bytes.
        """
        ##########################################################
        # Validate arguments before doing any embedding or drawing
        ##########################################################
        valid_output_types = ('image/png', 'text/plain')
        if output_type not in valid_output_types:
            raise ValueError(
                f"planarity: '{output_type}' is not a supported draw() "
                f"output_type. Supported options are: {valid_output_types}."
            )

        if outfileName is not None:
            if '\0' in outfileName:
                raise ValueError(
                    "planarity: failed to draw text, as outfileName contained "
                    "a null byte."
                )
            try:
                outfileName.encode('utf-8')
            except UnicodeEncodeError as path_encode_error:
                raise ValueError(
                    "planarity: draw failed due to error encountered while "
                    f"encoding path to which to output drawing: '{outfileName}'"
                ) from path_encode_error

        valid_label_types = ('default', 'label', 'index')
        if label_type not in valid_label_types:
            raise ValueError(
                f"planarity: '{label_type}' is not a supported draw() "
                f"label_type. Supported options are: {valid_label_types}."
            )

        if output_type == 'text/plain':
            if label_type == 'default':
                label_type = 'index'
            if label_type != 'index':
                raise ValueError(
                    "planarity: text/plain output requires label_type='index'."
                )
            if kwargs:
                raise ValueError(
                    "planarity: text/plain output does not support image "
                    "drawing keyword arguments."
                )
            return self._draw_as_text(outfileName=outfileName)

        return self._draw_as_image(
            outfileName=outfileName,
            labels=labels,
            label_type=label_type,
            **kwargs
        )

    def _draw_as_text(self, str outfileName=None) -> str | None:
        # This is a non-public function, so once ascii() has been removed, copy
        # that docstring into this hash-led comment.
        cdef int status
        cdef bytes bpath
        cdef char *encodedOutputFileName
        cdef char *renditionString = NULL

        self.embed_drawplanar()

        if self._embedding_workflow_status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Unable to produce planar rendition due to error "
                "encountered in embedding workflow."
            )

        if outfileName is not None:
            try:
                bpath = outfileName.encode('utf-8')
            except UnicodeEncodeError as path_encode_error:
                raise ValueError(
                    "planarity: failed to draw graph as text due to error "
                    "encountered while encoding path to which to output "
                    f"drawing: '{outfileName}'"
                ) from path_encode_error

            encodedOutputFileName = bpath

            status = cplanarity.gp_DrawPlanar_RenderToFile(
                self.theGraph, encodedOutputFileName
            )
            if status != cplanarity.OK:
                raise RuntimeError(
                    "planarity: Call to gp_DrawPlanar_RenderToFile() failed "
                    f"for '{outfileName}'."
                )
            return None

        status = cplanarity.gp_DrawPlanar_RenderToString(
            self.theGraph, &renditionString
        )
        if status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Call to gp_DrawPlanar_RenderToString() failed."
            )

        try:
            py_bytes = renditionString[:]
        finally:
            free(renditionString)

        return py_bytes.decode('ascii')

    def _draw_as_image(
        self,
        str outfileName=None,
        bool labels=True,
        str label_type='default',
        **kwargs
    ) -> None:
        # Non-public image renderer; public options are documented by draw().

        ######################################################
        # Run the planar graph drawing algorithm
        ######################################################
        self.embed_drawplanar()
        if self._embedding_workflow_status != cplanarity.OK:
            self._embedding_workflow_status = cplanarity.NOTOK
            raise RuntimeError(
                "planarity: Unable to draw() graph due to error encountered in "
                "embedding workflow."
            )

        ###############################
        # Prepare for graphic rendering
        ###############################
        try:
            import matplotlib.pyplot as plt
            from matplotlib.patches import FancyBboxPatch
            from matplotlib.collections import PatchCollection
            from matplotlib.font_manager import FontProperties
        except ImportError as matplotlib_import_error:
            raise ImportError(
                "planarity: draw() method failed, unable to import "
                "dependencies from Matplotlib."
            ) from matplotlib_import_error

        ##################################################
        # Get the graphic rendering parameters from kwargs
        ##################################################
        valid_draw_kwargs = (
            'figsize', 'dpi', 'pad_inches', 'facecolor', 'transparent',
            'vertex_facecolor', 'vertex_bordercolor', 'vertex_label_facecolor',
            'vertex_label_bordercolor', 'vertex_label_text.color',
            'vertex_label_fontconfig', 'edge_linecolor',
        )
        valid_fontconfig_keys = (
            'font.family', 'font.serif', 'font.sans-serif', 'font.size',
            'font.weight', 'font.style',
        )

        figsize = (6.4, 4.8)
        dpi = 100
        pad_inches = 0.1

        for key, value in kwargs.items():
            if key not in valid_draw_kwargs:
                raise ValueError(
                    f"planarity: '{key}' is not a supported draw() keyword "
                    f"argument. Supported options are: {valid_draw_kwargs}."
                )
            if key == 'figsize':
                figsize = value
            elif key == 'dpi':
                dpi = value
            elif key == 'pad_inches':
                pad_inches = value

        fontconfig = kwargs.get('vertex_label_fontconfig') or {}
        for key in fontconfig:
            if key not in valid_fontconfig_keys:
                raise ValueError(
                    f"planarity: '{key}' is not a supported "
                    "vertex_label_fontconfig key. Supported keys are: "
                    f"{valid_fontconfig_keys}."
                )

        ###################################
        # Initialize the figure to be drawn
        ###################################
        plt.clf()

        fig = plt.figure(figsize=figsize, dpi=dpi, layout='constrained')
        fig.get_layout_engine().set(
            w_pad=pad_inches, h_pad=pad_inches, hspace=0, wspace=0
        )
        fig.set_facecolor(kwargs.get('facecolor', '#ffffff'))

        ##################################
        # Draw the edges as vertical lines
        ##################################
        # Use tuple unpacking for the list of tuples representing edges
        for (_, _, drawplanar_edge_info) in self.edges(
            include_drawplanar_edge_info=True
        ):
            x = drawplanar_edge_info['edge_position']
            yb = drawplanar_edge_info['edge_start']
            ye = drawplanar_edge_info['edge_end']
            plt.vlines(
                [x], [yb], [ye], colors=kwargs.get('edge_linecolor'), zorder=1,
            )

        #################################################
        # Draw the vertices (nodes) as rounded rectangles
        #################################################
        patches = []
        node_labels = {}
        vertex_bounds = {}
        # Use tuple unpacking for the list of tuples representing vertices
        for node, drawplanar_vertex_info in self.nodes(
            include_drawplanar_vertex_info=True
        ):
            y = drawplanar_vertex_info['vertex_position']
            xb = drawplanar_vertex_info['vertex_start']
            xe = drawplanar_vertex_info['vertex_end']
            x = (xe+xb)/2
            node_labels[node] = (x, y)
            patches += [FancyBboxPatch(
                (xb, y - 0.25), xe - xb, 0.5,
                boxstyle="round,pad=0.05",
            )]
            # Include the padding, which supplies the width for degree-one vertices.
            vertex_bounds[node] = patches[-1].get_extents().intervalx

        p = PatchCollection(
            patches,
            facecolors=kwargs.get('vertex_facecolor'),
            edgecolors=kwargs.get('vertex_bordercolor'),
            zorder = 2,
        )
        ax = plt.gca()
        ax.add_collection(p)
        p.set_clip_on(False)

        #####################################################################
        # Draw the vertex labels (node labels), if specified by the parameter
        #####################################################################
        if labels:
            fig = plt.gcf()
            # Force a draw so the axes' data<->pixel transform is finalized
            # before we measure any rendered text against it.
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            inv = ax.transData.inverted()

            # Expand the generic families here, rather than temporarily changing
            # Matplotlib's rcParams, because those are read again whenever the
            # figure is rendered, which the caller may do after draw() returns.
            families = fontconfig.get('font.family', plt.rcParams['font.family'])
            if isinstance(families, str):
                families = [families]
            font_names = []
            for family in families:
                names = fontconfig.get(f'font.{family}', [])
                font_names += [names] if isinstance(names, str) else names
                font_names.append(family)

            label_font = FontProperties(
                family=font_names,
                size=fontconfig.get('font.size'),
                weight=fontconfig.get('font.weight'),
                style=fontconfig.get('font.style'),
            )

            for n, (x, y) in node_labels.items():
                xb, xe = vertex_bounds[n]
                box_width = xe - xb
                if label_type == 'index':
                    full_label = str(self.nodemap[n])
                else:
                    full_label = str(n)

                text_obj = plt.text(
                    x, y, full_label,
                    horizontalalignment='center',
                    verticalalignment='center',
                    color=kwargs.get('vertex_label_text.color', 'black'),
                    fontproperties=label_font,
                    bbox = dict(
                        boxstyle='round',
                        ec=kwargs.get('vertex_label_bordercolor', 'black'),
                        fc=kwargs.get('vertex_label_facecolor', 'white'),
                    )
                )

                # Truncate with an ellipsis if the rendered label is wider
                # than the vertex's own box (Issue #91).
                bbox_data = text_obj.get_window_extent(
                    renderer=renderer
                ).transformed(inv)
                core = full_label
                target_width = box_width * 0.9
                while core and bbox_data.width > target_width:
                    core = core[:-1]
                    text_obj.set_text(core + '...' if core else '...')
                    bbox_data = text_obj.get_window_extent(
                        renderer=renderer
                    ).transformed(inv)

        ################################################################
        # Recalculate geometric limits based on vertices and edges drawn
        ################################################################
        ax.set_aspect('auto', adjustable='box')
        ax.relim()
        ax.margins(0)
        ax.autoscale_view()

        # Flip the y-axis to start drawing from the top-left corner
        plt.gca().invert_yaxis()
        plt.axis('off')

        ###########################################################
        # Output the diagram to file, if specified by the parameter
        ###########################################################
        if outfileName:
            transparent = kwargs.get('transparent', False)
            plt.savefig(
                outfileName,
                dpi=fig.dpi,
                transparent=transparent,
                facecolor='none' if transparent else fig.get_facecolor(),
            )

    def read(self, str path) -> None:
        """Populates the graph from the file at ``path``.

        Supports reading graphs from several file formats, including
        adjacency list, adjacency matrix, and graph6.

        Args:
            path (str): Path from which to read graph. Pass ``'stdin'`` to
                read from the stdin stream.
        Raises:
            RuntimeError: if the :py:class:`~planarity.express.planarity.PGraph`
                has already been populated, either during initialization or by a
                previous invocation of
                :py:meth:`~planarity.express.planarity.PGraph.read`.
            ValueError: if ``path`` contains a null byte.
            ValueError: if ``path`` cannot be encoded as ``UTF-8`` bytes.
            RuntimeError: if the C-layer ``gp_Read()`` failed.
        """
        cdef int status
        cdef int graph_flags
        cdef int is_zero_based_input
        cdef int order
        cdef bytes bpath
        cdef const char *encodedInputFileName

        if self.is_graph_initialized() or self.nodemap or self.reverse_nodemap:
            raise RuntimeError(
                "planarity: Unable to read graph into PGraph, as it has "
                "already been populated."
            )

        if '\0' in path:
            raise ValueError(
                "planarity: read() path must not contain a null byte."
            )

        try:
            bpath = path.encode('utf-8')
        except UnicodeEncodeError as path_encode_error:
            raise ValueError(
                "planarity: graph read failed due to error encountered while "
                f"encoding path to input graph: '{path}'"
            ) from path_encode_error

        encodedInputFileName = bpath

        status = cplanarity.gp_Read(self.theGraph, encodedInputFileName)
        if status != cplanarity.OK:
            raise RuntimeError(
                "planarity: C-layer call to gp_Read() failed for infile "
                f"'{path}'"
            )

        graph_flags = cplanarity.gp_GetGraphFlags(self.theGraph)
        is_zero_based_input = graph_flags & cplanarity.GRAPHFLAGS_ZEROBASEDIO
        order = cplanarity.gp_GetN(self.theGraph)
        input_index_lower_bound = 0 if is_zero_based_input else 1
        input_index_upper_bound = order + input_index_lower_bound
        input_vertex_indexes = range(
            input_index_lower_bound,
            input_index_upper_bound
        )
        graph_index_lower_bound = cplanarity.gp_LowerBoundVertices(self.theGraph)
        graph_index_upper_bound = cplanarity.gp_UpperBoundVertices(self.theGraph)
        graph_vertex_indexes = range(
            graph_index_lower_bound,
            graph_index_upper_bound
        )

        if len(input_vertex_indexes) != len(graph_vertex_indexes):
            raise RuntimeError(
                "planarity: C-layer graph representation does not match "
                "expected structure from the input file."
            )

        self.nodemap = dict(
            zip(
                input_vertex_indexes,
                graph_vertex_indexes
            )
        )
        self.reverse_nodemap = dict(
            zip(
                graph_vertex_indexes,
                input_vertex_indexes
            )
        )

    def write(
        self, str path='stdout', int writeMode=cplanarity.WRITE_ADJLIST
    ) -> None:
        """Writes the graph to ``path``.

        Supports writing in formats: ``WRITE_ADJLIST``, ``WRITE_ADJMATRIX``,
        ``WRITE_G6``, and ``WRITE_GRAPHML``.

        Args:
            path (str): Path to which to write graph. Defaults to ``stdout``
                stream.
            writeMode (int): Format to write the graph. Defaults to
                ``WRITE_ADJLIST``.
        Raises:
            RuntimeError: if C-layer graph datastructure is uninitialized.
            ValueError: if ``path`` contains a null byte.
            ValueError: if ``path`` cannot be encoded as ``UTF-8`` bytes.
            RuntimeError: if the C-layer ``gp_Write()`` failed.
        """
        cdef int status
        cdef bytes bpath
        cdef const char *encodedOutputFileName

        if not self.is_graph_initialized():
            raise RuntimeError(
                "planarity: Unable to write uninitialized graph."
            )

        if '\0' in path:
            raise ValueError(
                "planarity: write() path must not contain a null byte."
            )

        try:
            bpath = path.encode('utf-8')
        except UnicodeEncodeError as path_encode_error:
            raise ValueError(
                "planarity: graph write failed due to error encountered while "
                f"encoding path to which to output graph: '{path}'"
            ) from path_encode_error

        encodedOutputFileName = bpath

        status = cplanarity.gp_Write(
            self.theGraph, encodedOutputFileName, writeMode
        )
        if status != cplanarity.OK:
            raise RuntimeError(
                "planarity: gp_Write() failed; unable to write graph to "
                f"'{path}' with writeMode {writeMode}."
            )

    def mapping(self) -> dict[int, typing.Any]:
        """Returns the map of integer vertex labels to their original labels.

        Returns:
            A mapping between the integers assigned to the vertices, by
            :py:class:`~planarity.express.planarity.PGraph` initialization,
            and their original labels provided to
            :py:class:`~planarity.express.planarity.PGraph` initialization.

        Raises:
            RuntimeError: if C-layer graph datastructure is uninitialized.
        """
        if (
            not self.is_graph_initialized() or
            not self.nodemap or
            not self.reverse_nodemap
        ):
            raise RuntimeError(
                "planarity: uninitialized graph does not have a mapping."
            )

        return self.reverse_nodemap
