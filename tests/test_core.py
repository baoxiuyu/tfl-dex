"""Unit tests for the zero-dependency core (run with ``pytest -q``)."""
from __future__ import annotations

import math
from pathlib import Path

import pytest

from tfl_dex import loader
from tfl_dex.efficiency import adjacency, dijkstra, global_efficiency
from tfl_dex.graph import UnionFind, connectivity
from tfl_dex.impact import analyse, rank
from tfl_dex.report import write_csv, write_html


# ---------------------------------------------------------------- graph basics

def test_union_find_merges_components():
    uf = UnionFind()
    for n in (1, 2, 3, 4):
        uf.add(n)
    uf.union(1, 2)
    uf.union(2, 3)
    assert uf.find(1) == uf.find(3)
    assert uf.find(1) != uf.find(4)


def test_connectivity_counts_components_and_pairs():
    edges = [loader.Edge(1, 1, 2, 1), loader.Edge(1, 2, 3, 1), loader.Edge(1, 4, 5, 1)]
    stats = connectivity([1, 2, 3, 4, 5], edges)
    assert stats["n_nodes"] == 5
    assert stats["n_edges"] == 3
    assert stats["n_components"] == 2
    assert stats["largest_component"] == 3
    assert stats["connected_pairs"] == 3 + 1  # C(3,2) + C(2,2)
    assert stats["isolated_nodes"] == 0


def test_isolated_nodes_are_counted():
    stats = connectivity([1, 2, 3], [loader.Edge(1, 1, 2, 1)])
    assert stats["isolated_nodes"] == 1


# ------------------------------------------------------------ edge collapsing

def test_collapse_merges_parallel_links():
    edges = [loader.Edge(1, 5, 7, 2), loader.Edge(1, 7, 5, 3), loader.Edge(2, 5, 7, 1)]
    collapsed = loader.collapse_edges(edges)
    assert collapsed == {(5, 7): 6}
    assert len(collapsed) == 1


def test_collapse_as_edges_round_trip():
    collapsed = loader.collapse_edges([loader.Edge(1, 1, 2, 4)])
    pairs = loader.collapse_as_edges(collapsed)
    assert [(p.a, p.b, p.weight) for p in pairs] == [(1, 2, 4)]


# --------------------------------------------------------------- efficiency

def test_global_efficiency_on_a_path():
    # 1 - 2 - 3 with unit weights -> distances 1,1,2
    collapsed = {(1, 2): 1, (2, 3): 1}
    adj = adjacency(collapsed)
    assert dijkstra(adj, 1) == {1: 0.0, 2: 1.0, 3: 2.0}
    # ordered pairs: 1/d = 1,1,0.5,1,1,0.5 -> 5 / (3*2)
    assert global_efficiency(adj, [1, 2, 3]) == pytest.approx(5 / 6)


def test_global_efficiency_uses_inverse_weight_and_full_denominator():
    # weight 4 means distance cost 0.25 -> a single reachable ordered pair
    adj = adjacency({(1, 2): 4})
    assert global_efficiency(adj, [1, 2]) == pytest.approx((4.0 + 4.0) / (2 * 1))


def test_disconnected_pairs_contribute_zero():
    adj = adjacency({(1, 2): 1})
    # node 3 is unreachable: only the 1<->2 ordered pairs contribute
    assert global_efficiency(adj, [1, 2, 3]) == pytest.approx(2 / (3 * 2))


# --------------------------------------------------------------- integration

@pytest.fixture()
def tiny_dataset(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    disr = data / "Disruptions"
    disr.mkdir(parents=True)

    (data / "london_transport_nodes.txt").write_text(
        "nodeID nodeLabel nodeLat nodeLong\n1 a 0 0\n2 b 0 0\n3 c 0 0\n", encoding="utf-8")
    (data / "london_transport_layers.txt").write_text(
        "layerID layerLabel\n1 Tube\n", encoding="utf-8")
    (data / "london_transport_multiplex.edges").write_text(
        "1 1 2 1\n1 2 3 1\n", encoding="utf-8")
    (data / "london_transport_disruptions_summary.txt").write_text(
        "#DISRUP_ID LAYER STATION_A STATION_B FREQUENCY% DAMAGED_NODES%\n"
        "DISR1 tube b c 50.0 33.333\n", encoding="utf-8")
    (disr / "london_transport_multiplex_DISR1.edges").write_text("1 1 2 1\n", encoding="utf-8")
    return data


def test_analyse_reports_efficiency_loss(tiny_dataset: Path):
    base, impacts, layers = analyse(tiny_dataset)
    assert base["n_nodes"] == 3
    assert base["n_edges"] == 2
    assert base["efficiency"] == pytest.approx(5 / 6)
    assert layers == {1: "Tube"}

    (hit,) = impacts
    assert hit.disr_id == "DISR1"
    assert hit.edges_removed == 1
    assert hit.station_a == "b" and hit.station_b == "c"
    assert hit.efficiency == pytest.approx(2 / 6)
    assert hit.loss_pct == pytest.approx(60.0)
    assert hit.layer_removed == {1: 1}


def test_rank_orders_by_loss(tiny_dataset: Path):
    _, impacts, _ = analyse(tiny_dataset)
    assert rank(impacts, "loss_pct", 1)[0].disr_id == "DISR1"


def test_reports_are_written(tiny_dataset: Path, tmp_path: Path):
    base, impacts, layers = analyse(tiny_dataset)
    csv_path = Path(write_csv(impacts, tmp_path / "impact.csv", layer_ids=[1]))
    text = csv_path.read_text(encoding="utf-8")
    assert "loss_pct" in text.splitlines()[0]
    assert "edges_removed_layer1" in text.splitlines()[0]

    html_path = Path(write_html(impacts, tmp_path / "report.html", base, layers))
    page = html_path.read_text(encoding="utf-8")
    assert "<svg" in page
    assert "global efficiency" in page.lower()
    assert "DISR1" in page


def test_missing_dataset_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        analyse(tmp_path / "nope")
