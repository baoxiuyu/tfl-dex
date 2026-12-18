"""Per-disruption impact using the thesis metric: weighted global efficiency.

The metric follows the source thesis (MTHM038, KAKWAN LAU, 2025/26):

* link weight ``w`` is a connection strength, so the distance cost of a link is
  ``1 / w`` (the "inverse weight rule", thesis section 3);
* global efficiency over the full station set of size ``n`` is

      E = 1 / (n * (n - 1)) * sum_{i != j} 1 / d_ij

  with disconnected pairs contributing 0 (Latora & Marchiori, 2001);
* a disruption's loss is ``(E_base - E_disrupted) / E_base``, computed on the
  full station set, so an isolated station still occupies a slot in ``n``.

Reachability (how many station pairs are still connected) is kept as a secondary
diagnostic: it answers a different question, and the two must never be added.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import loader
from .efficiency import adjacency, global_efficiency
from .graph import connectivity


@dataclass
class Impact:
    disr_id: str
    index: int
    layer: str
    station_a: str
    station_b: str
    frequency_pct: float
    reported_damaged_pct: float
    edges_removed: int
    edges_remaining: int
    nodes_isolated: int
    n_components: int
    largest_component: int
    efficiency: float
    loss_pct: float
    reachable_pairs: int
    layer_removed: Dict[int, int] = field(default_factory=dict)

    def as_dict(self, layer_ids: Tuple[int, ...] = ()) -> Dict[str, object]:
        row: Dict[str, object] = {
            "disr_id": self.disr_id,
            "index": self.index,
            "layer": self.layer,
            "station_a": self.station_a,
            "station_b": self.station_b,
            "frequency_pct": self.frequency_pct,
            "reported_damaged_pct": self.reported_damaged_pct,
            "edges_removed": self.edges_removed,
            "edges_remaining": self.edges_remaining,
            "nodes_isolated": self.nodes_isolated,
            "n_components": self.n_components,
            "largest_component": self.largest_component,
            "efficiency": round(self.efficiency, 6),
            "loss_pct": round(self.loss_pct, 4),
            "reachable_pairs": self.reachable_pairs,
        }
        for lid in layer_ids:
            row[f"edges_removed_layer{lid}"] = self.layer_removed.get(lid, 0)
        return row


def _layer_counts(edges) -> Dict[int, int]:
    counts: Dict[int, int] = {}
    for e in edges:
        counts[e.layer] = counts.get(e.layer, 0) + 1
    return counts


def _score_event(task) -> Impact:
    """Score one event; top-level so Windows ``spawn`` workers can pickle it."""
    (index, path, nodes, layers, base_eff, base_collapsed_count,
     base_layer_counts, meta) = task
    edges = loader.read_edges(path)
    collapsed = loader.collapse_edges(edges)
    adj = adjacency(collapsed)
    eff = global_efficiency(adj, nodes)
    conn = connectivity(nodes, loader.collapse_as_edges(collapsed))
    layer_counts = _layer_counts(edges)
    removed = {
        lid: max(0, base_layer_counts.get(lid, 0) - layer_counts.get(lid, 0))
        for lid in layers
    }
    layer, station_a, station_b, frequency_pct, reported_damaged_pct = meta
    return Impact(
        disr_id=f"DISR{index}",
        index=index,
        layer=layer,
        station_a=station_a,
        station_b=station_b,
        frequency_pct=frequency_pct,
        reported_damaged_pct=reported_damaged_pct,
        edges_removed=base_collapsed_count - len(collapsed),
        edges_remaining=len(collapsed),
        nodes_isolated=conn["isolated_nodes"],
        n_components=conn["n_components"],
        largest_component=conn["largest_component"],
        efficiency=eff,
        loss_pct=((base_eff - eff) / base_eff * 100.0) if base_eff else 0.0,
        reachable_pairs=conn["connected_pairs"],
        layer_removed=removed,
    )


def analyse(data_dir, workers: Optional[int] = None) -> Tuple[dict, List[Impact], dict]:
    """Compute the baseline and every disruption event.

    ``workers=None`` scores one event in-process (tests) and fans larger sets
    out over CPU cores; pass ``workers=1`` to force in-process execution.
    """
    root = loader.dataset_root(data_dir)
    nodes = loader.read_nodes(Path(root) / "london_transport_nodes.txt")
    layers = loader.read_layers(Path(root) / "london_transport_layers.txt")

    base_edges = loader.read_edges(Path(root) / "london_transport_multiplex.edges")
    base_collapsed = loader.collapse_edges(base_edges)
    base_adj = adjacency(base_collapsed)
    base_eff = global_efficiency(base_adj, nodes)
    base_conn = connectivity(nodes, loader.collapse_as_edges(base_collapsed))
    base_layer_counts = _layer_counts(base_edges)

    base = {
        "n_nodes": len(nodes),
        "n_edges": len(base_collapsed),
        "efficiency": base_eff,
        "n_components": base_conn["n_components"],
        "largest_component": base_conn["largest_component"],
        "reachable_pairs": base_conn["connected_pairs"],
    }

    summary = {s.index: s for s in loader.read_summary(
        Path(root) / "london_transport_disruptions_summary.txt")}

    tasks = []
    for index, path in loader.list_disruptions(Path(root) / "Disruptions"):
        meta = summary.get(index)
        meta_tuple = (
            (meta.layer if meta else ""),
            (meta.station_a if meta else ""),
            (meta.station_b if meta else ""),
            (meta.frequency_pct if meta else 0.0),
            (meta.reported_damaged_pct if meta else 0.0),
        )
        tasks.append((index, path, nodes, layers, base_eff, len(base_collapsed),
                      base_layer_counts, meta_tuple))

    if workers is None:
        # Process startup is not worth it for a handful of events (unit tests).
        workers = min(os.cpu_count() or 1, len(tasks)) if len(tasks) >= 16 else 1
    workers = max(1, min(int(workers), len(tasks) or 1))
    if workers == 1:
        impacts = [_score_event(task) for task in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            impacts = list(pool.map(_score_event, tasks))
    impacts.sort(key=lambda i: i.index)
    return base, impacts, layers


def rank(impacts: List[Impact], key: str = "loss_pct", n: int = 10) -> List[Impact]:
    return sorted(impacts, key=lambda x: getattr(x, key), reverse=True)[:n]
