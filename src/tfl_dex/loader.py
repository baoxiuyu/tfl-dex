"""Readers for the London multiplex transport dataset.

Layout (all files space separated, no quoting):

    london_transport_nodes.txt               nodeID nodeLabel nodeLat nodeLong   (header + 369 rows)
    london_transport_layers.txt              layerID layerLabel                  (header + 3 rows)
    london_transport_multiplex.edges         layerID a b weight                  (441 rows)
    london_transport_disruptions_summary.txt #DISRUP_ID LAYER STATION_A STATION_B FREQUENCY% DAMAGED_NODES%
    Disruptions/london_transport_multiplex_DISR<n>.edges   same 4 columns as the multiplex edges

The dataset is published by De Domenico et al. (2014) under ODbL / DbCL; see
data/london_multiplex/LICENSE_odbl-10.txt.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

DISR_RE = re.compile(r"DISR(\d+)", re.IGNORECASE)


@dataclass(frozen=True)
class Edge:
    layer: int
    a: int
    b: int
    weight: int


@dataclass(frozen=True)
class Summary:
    disr_id: str
    index: int
    layer: str
    station_a: str
    station_b: str
    frequency_pct: float
    reported_damaged_pct: float


def _rows(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            yield s.split()


def read_nodes(path):
    """nodeID -> station label."""
    nodes = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        next(fh, None)  # header
        for line in fh:
            p = line.split()
            if len(p) >= 2:
                nodes[int(p[0])] = p[1]
    return nodes


def read_node_coords(path):
    """nodeID -> (latitude, longitude) from the published station table."""
    coords = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        next(fh, None)  # header
        for line in fh:
            p = line.split()
            if len(p) >= 4:
                try:
                    coords[int(p[0])] = (float(p[2]), float(p[3]))
                except ValueError:
                    continue
    return coords


def read_layers(path):
    """layerID -> layer label."""
    layers = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        next(fh, None)  # header
        for line in fh:
            p = line.split(maxsplit=1)
            if len(p) == 2:
                layers[int(p[0])] = p[1].strip()
    return layers


def read_edges(path):
    edges = []
    for p in _rows(path):
        if len(p) < 4:
            continue
        edges.append(Edge(int(p[0]), int(p[1]), int(p[2]), int(p[3])))
    return edges


def list_disruptions(disr_dir):
    """[(index, path)] sorted by the DISR number in the file name."""
    out = []
    for name in os.listdir(disr_dir):
        if not name.lower().endswith(".edges"):
            continue
        m = DISR_RE.search(name)
        if m:
            out.append((int(m.group(1)), os.path.join(disr_dir, name)))
    return sorted(out)


def read_summary(path):
    rows = []
    for p in _rows(path):
        if len(p) < 6:
            continue
        m = DISR_RE.search(p[0])
        rows.append(
            Summary(
                disr_id=p[0],
                index=int(m.group(1)) if m else -1,
                layer=p[1],
                station_a=p[2],
                station_b=p[3],
                frequency_pct=float(p[4]),
                reported_damaged_pct=float(p[5]),
            )
        )
    return rows


def dataset_root(data_dir):
    """Accept either a dataset folder or a parent folder containing ``Dataset/``."""
    nested = os.path.join(data_dir, "Dataset")
    return nested if os.path.isdir(nested) else data_dir


def collapse_edges(edges):
    """Merge parallel links into one undirected station pair.

    The published edge table keeps one row per line (441 rows) while the thesis
    reports 430 links: links that connect the same unordered pair of stations are
    collapsed and their weights added, which gives exactly 430 pairs.
    """
    merged = {}
    for e in edges:
        key = (e.a, e.b) if e.a <= e.b else (e.b, e.a)
        merged[key] = merged.get(key, 0) + e.weight
    return merged


class _Pair:
    """Minimal edge object understood by :func:`tfl_dex.graph.connectivity`."""

    __slots__ = ("a", "b", "weight")

    def __init__(self, a, b, weight):
        self.a = a
        self.b = b
        self.weight = weight


def collapse_as_edges(collapsed):
    """Turn the collapsed mapping back into edge objects for connectivity."""
    return [_Pair(a, b, w) for (a, b), w in collapsed.items()]
