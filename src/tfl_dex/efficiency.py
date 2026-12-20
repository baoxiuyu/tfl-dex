"""Weighted global efficiency (Latora & Marchiori, 2001).

The dataset stores a *connection weight* w per link: a larger w means a cheaper
trip.  Shortest paths therefore use the inverse-weight rule from the thesis:

    distance cost of a link = 1 / w

Global efficiency over a node set V of size n is

    E = 1 / (n * (n - 1)) * sum_{i != j} 1 / d_ij

where d_ij is the shortest-path distance cost between i and j and disconnected
pairs contribute nothing.  Isolated stations stay in V (they contribute 0), which
is what makes E comparable across disruption scenarios.
"""
from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Tuple

CollapsedEdges = Dict[Tuple[int, int], float]


def adjacency(collapsed: CollapsedEdges) -> Dict[int, List[Tuple[int, float]]]:
    """Build an adjacency list with distance costs (1 / weight)."""
    adj: Dict[int, List[Tuple[int, float]]] = {}
    for (a, b), w in collapsed.items():
        if w <= 0:
            continue
        cost = 1.0 / w
        adj.setdefault(a, []).append((b, cost))
        adj.setdefault(b, []).append((a, cost))
    return adj


def dijkstra(adj, source: int) -> Dict[int, float]:
    """Shortest-path distance costs from source (standard Dijkstra, binary heap)."""
    dist: Dict[int, float] = {source: 0.0}
    heap: List[Tuple[float, int]] = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, float("inf")):
            continue
        for v, cost in adj.get(u, ()):
            nd = d + cost
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist


def global_efficiency(adj: Dict[int, List[Tuple[int, float]]], nodes: Iterable[int]) -> float:
    """E over the given node set; every ordered pair counts in the denominator.

    Uses integer-indexed adjacency lists and a dense distance array: the whole
    325-event dataset runs this inner loop ~120k times, so avoiding a dict per
    Dijkstra matters. Result is identical to the readable ``dijkstra`` above.
    """
    ordered = list(nodes)
    n = len(ordered)
    if n < 2:
        return 0.0

    index: Dict[int, int] = {}
    for node in ordered:
        index.setdefault(node, len(index))
    sources = [index[node] for node in ordered]
    for node, neighbours in adj.items():
        index.setdefault(node, len(index))
        for target, _ in neighbours:
            index.setdefault(target, len(index))

    size = len(index)
    indexed: List[List[Tuple[int, float]]] = [[] for _ in range(size)]
    for node, neighbours in adj.items():
        u = index[node]
        for target, cost in neighbours:
            indexed[u].append((index[target], cost))

    total = 0.0
    heappush = heapq.heappush
    heappop = heapq.heappop
    inf = float("inf")
    for source in sources:
        dist = [inf] * size
        dist[source] = 0.0
        heap: List[Tuple[float, int]] = [(0.0, source)]
        while heap:
            d, u = heappop(heap)
            if d != dist[u]:
                continue
            if d > 0:
                total += 1.0 / d
            for v, cost in indexed[u]:
                nd = d + cost
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd, v))
    return total / (n * (n - 1))
