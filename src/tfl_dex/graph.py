"""Connectivity statistics for the layer-merged (multiplex) transport graph.

The multiplex is treated as one undirected graph: an edge existing on any layer
connects its two stations. That is the right model for a passenger, who does not
care which layer carried them.
"""

from __future__ import annotations


class UnionFind:
    """Disjoint set with path compression and union by rank."""

    __slots__ = ("parent", "rank")

    def __init__(self):
        self.parent = {}
        self.rank = {}

    def add(self, x):
        if x not in self.parent:
            self.parent[x] = x
            self.rank[x] = 0

    def find(self, x):
        self.add(x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:  # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def connectivity(nodes, edges):
    """Connectivity statistics of the graph induced by ``edges`` over ``nodes``.

    ``connected_pairs`` is sum over components of c*(c-1)/2 - the number of
    unordered station pairs that can still reach each other. It is the quantity
    a passenger loses when a link is cut, and it is comparable across events.
    """
    uf = UnionFind()
    degree = {}

    universe = set(nodes)
    for e in edges:
        universe.add(e.a)
        universe.add(e.b)

    for n in universe:
        uf.add(n)
        degree[n] = 0

    for e in edges:
        uf.union(e.a, e.b)
        degree[e.a] += 1
        degree[e.b] += 1

    sizes = {}
    for n in universe:
        root = uf.find(n)
        sizes[root] = sizes.get(root, 0) + 1

    comp_sizes = sorted(sizes.values(), reverse=True)
    pairs = sum(c * (c - 1) // 2 for c in comp_sizes)

    return {
        "n_nodes": len(universe),
        "n_edges": len(edges),
        "n_components": len(comp_sizes),
        "largest_component": comp_sizes[0] if comp_sizes else 0,
        "connected_pairs": pairs,
        "isolated_nodes": sum(1 for d in degree.values() if d == 0),
        "components": comp_sizes,
    }
