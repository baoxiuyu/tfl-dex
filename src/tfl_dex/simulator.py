"""What-if simulation of closing one direct link in the 2013 London network.

This module deliberately reuses the thesis metric exactly: the full-network
weighted global efficiency on the collapsed multiplex graph.  A "link closure"
removes every raw multiplex edge between the two chosen stations, which is
equivalent to removing their single aggregated link from ``collapse_edges``.

It is a hypothesis generator for the 2013 static dataset, not a live service
and not an operational prediction.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Tuple

from . import loader
from .efficiency import adjacency, global_efficiency
from .graph import connectivity

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "data" / "london_multiplex"


class SimulationError(ValueError):
    """A user-correctable input error (unknown station, no direct link, ...)."""


@dataclass(frozen=True)
class NetworkContext:
    root: Path
    nodes: Dict[int, str]
    coords: Dict[int, Tuple[float, float]]
    layers: Dict[int, str]
    raw_edges: Tuple[loader.Edge, ...]
    base_collapsed: Dict[Tuple[int, int], int]
    base_stats: Dict[str, int]
    base_eff: float


@lru_cache(maxsize=4)
def _load(data_dir: str) -> NetworkContext:
    root = Path(loader.dataset_root(data_dir)).resolve()
    node_path = root / "london_transport_nodes.txt"
    nodes = loader.read_nodes(node_path)
    coords = loader.read_node_coords(node_path)
    layers = loader.read_layers(root / "london_transport_layers.txt")
    edges = tuple(loader.read_edges(root / "london_transport_multiplex.edges"))
    collapsed = loader.collapse_edges(edges)
    if not nodes or not collapsed:
        raise SimulationError("网络数据为空，无法模拟。")
    base_eff = global_efficiency(adjacency(collapsed), nodes)
    base_stats = connectivity(nodes, loader.collapse_as_edges(collapsed))
    if base_stats.get("connected_pairs", 0) <= 0:
        raise SimulationError("基准网络的连通对为 0，无法计算相对损失。")
    return NetworkContext(root, nodes, coords, layers, edges, collapsed, base_stats, base_eff)


def station_options() -> list[dict]:
    """All stations, sorted by label, with map coordinates and direct neighbours.

    ``neighbors`` lists only stations joined by an aggregated direct link in
    the 2013 snapshot, so the browser can restrict station B to valid choices.
    """
    ctx = _load(str(DEFAULT_DATA_DIR))
    neighbors: Dict[int, list[int]] = {nid: [] for nid in ctx.nodes}
    for a, b in ctx.base_collapsed:
        neighbors[a].append(b)
        neighbors[b].append(a)
    return [
        {
            "id": nid,
            "label": label,
            "lat": round(ctx.coords[nid][0], 6) if nid in ctx.coords else None,
            "lon": round(ctx.coords[nid][1], 6) if nid in ctx.coords else None,
            "neighbors": sorted(
                neighbors[nid], key=lambda other: (ctx.nodes[other], other)
            ),
        }
        for nid, label in sorted(ctx.nodes.items(), key=lambda kv: (kv[1], kv[0]))
    ]


def data_meta() -> dict:
    ctx = _load(str(DEFAULT_DATA_DIR))
    return {
        "name": "London multiplex transport network",
        "snapshot_year": 2013,
        "nodes": len(ctx.nodes),
        "links": len(ctx.base_collapsed),
        "raw_multiplex_edges": len(ctx.raw_edges),
        "layers": [{"id": k, "label": v} for k, v in sorted(ctx.layers.items())],
        "baseline": _stats(ctx, ctx.base_stats, ctx.base_eff),
    }


def _stats(ctx: NetworkContext, conn: dict, eff: float) -> dict:
    return {
        "efficiency": eff,
        "n_components": conn["n_components"],
        "largest_component": conn["largest_component"],
        "isolated_nodes": conn["isolated_nodes"],
        "reachable_pairs": conn["connected_pairs"],
        "n_nodes": conn["n_nodes"],
        "n_links": conn["n_edges"],
    }


def simulate_link_closure(node_a, node_b, data_dir=DEFAULT_DATA_DIR) -> dict:
    """Remove all raw links between ``node_a`` and ``node_b`` and re-score.

    Raises SimulationError with a human-readable Chinese message for bad input.
    """
    ctx = _load(str(data_dir))
    try:
        if isinstance(node_a, bool) or isinstance(node_b, bool):
            raise ValueError
        a, b = int(node_a), int(node_b)
    except (TypeError, ValueError):
        raise SimulationError("请选择两个有效的站点。")
    if a == b:
        raise SimulationError("请选择两个不同的站点：停运的是站点之间的连接。")
    for nid in (a, b):
        if nid not in ctx.nodes:
            raise SimulationError(f"站点编号 {nid} 不在当前 369 个站点中。")
    pair = (a, b) if a < b else (b, a)
    if pair not in ctx.base_collapsed:
        raise SimulationError(
            f"{ctx.nodes[a]}（#{a}）与 {ctx.nodes[b]}（#{b}）在 2013 聚合网络中没有直接连接。"
            "本模拟器只删除直接连边，不会删除路径上的多跳。"
        )

    disrupted_collapsed = dict(ctx.base_collapsed)
    merged_weight = disrupted_collapsed.pop(pair)
    disrupted_eff = global_efficiency(adjacency(disrupted_collapsed), ctx.nodes)
    disrupted_conn = connectivity(ctx.nodes, loader.collapse_as_edges(disrupted_collapsed))
    disrupted_stats = _stats(ctx, disrupted_conn, disrupted_eff)
    baseline_stats = _stats(ctx, ctx.base_stats, ctx.base_eff)
    loss_pct = (ctx.base_eff - disrupted_eff) / ctx.base_eff * 100.0

    raw_rows = [e for e in ctx.raw_edges if (min(e.a, e.b), max(e.a, e.b)) == pair]
    per_layer = []
    for lid in sorted(ctx.layers):
        rows = [e for e in raw_rows if e.layer == lid]
        if rows:
            per_layer.append({
                "layer_id": lid,
                "layer": ctx.layers[lid],
                "raw_links": len(rows),
                "weight": sum(e.weight for e in rows),
            })

    return {
        "data": {
            "name": "London multiplex transport network",
            "snapshot_year": 2013,
            "nodes": len(ctx.nodes),
            "links": len(ctx.base_collapsed),
            "raw_multiplex_edges": len(ctx.raw_edges),
        },
        "input": {
            "node_a": {"id": a, "label": ctx.nodes[a]},
            "node_b": {"id": b, "label": ctx.nodes[b]},
            "pair": [pair[0], pair[1]],
            "aggregated_weight_removed": merged_weight,
            "underlying_links_removed": len(raw_rows),
            "by_layer": per_layer,
        },
        "baseline": baseline_stats,
        "disrupted": disrupted_stats,
        "delta_efficiency": disrupted_eff - ctx.base_eff,
        "loss_pct": loss_pct,
        "efficiency_pct_of_baseline": disrupted_eff / ctx.base_eff * 100.0,
        "notes": [
            "按论文口径：先跨层合并同一对站点的连边（权重相加），再删除该聚合连边。",
            "效率为全网加权全局效率；边权 w 作为连接强度，距离成本为 1/w；不可达站点对贡献 0，分母始终是 N(N-1)。",
            "这是 2013 年静态网络上的假设检验，不是当前伦敦交通状态，也不代表任何历史 DISR 事件。",
            "贡献为 0 的无向站点对对称计入效率；连通对数是不同的指标，不能与效率混加。",
        ],
    }


def _e(v: float, digits: int = 6) -> str:
    return f"{v:.{digits}f}"


def report_html(result: dict) -> str:
    """A self-contained, print-friendly HTML report of one simulation."""
    import datetime as _dt
    import html as _html

    a = result["input"]["node_a"]
    b = result["input"]["node_b"]
    base = result["baseline"]
    dis = result["disrupted"]
    title = f"{a['label']} — {b['label']} 中断假设模拟"
    layers = "；".join(
        f"{_html.escape(l['layer'])}：{l['raw_links']} 条原始边，权重合计 {l['weight']}"
        for l in result["input"]["by_layer"]
    ) or "（无）"
    rows = [
        ("加权全局效率 E", _e(base["efficiency"]), _e(dis["efficiency"]),
         _e(result["delta_efficiency"]), "−"),
        ("相对效率损失", "—", f"{result['loss_pct']:.4f}%", "—", "（E基 − E断）/ E基 × 100%"),
        ("连通分量数", str(base["n_components"]), str(dis["n_components"]),
         str(dis["n_components"] - base["n_components"]), "越少越连通，不是效率本身"),
        ("最大连通分量", str(base["largest_component"]), str(dis["largest_component"]),
         str(dis["largest_component"] - base["largest_component"]), "站点数"),
        ("孤立站点", str(base["isolated_nodes"]), str(dis["isolated_nodes"]),
         str(dis["isolated_nodes"] - base["isolated_nodes"]), "站点数"),
        ("可达站点对", str(base["reachable_pairs"]), str(dis["reachable_pairs"]),
         str(dis["reachable_pairs"] - base["reachable_pairs"]), "不同指标，不能与效率相加"),
        ("聚合连边数", str(base["n_links"]), str(dis["n_links"]),
         str(dis["n_links"] - base["n_links"]), "先跨层合并权重"),
    ]
    trs = "\n".join(
        f"<tr><th>{_html.escape(k)}</th><td class='num'>{_html.escape(v0)}</td>"
        f"<td class='num'>{_html.escape(v1)}</td><td class='num'>{_html.escape(v2)}</td>"
        f"<td class='hint'>{_html.escape(v3)}</td></tr>"
        for k, v0, v1, v2, v3 in rows
    )
    generated = _dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    notes = "".join(f"<li>{_html.escape(n)}</li>" for n in result["notes"])
    head = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_html.escape(title)}</title>
<style>
:root{{--ink:#0f1f2c;--muted:#5b6b78;--line:#d9e2e8;--accent:#0b6e99;--bg:#f3f7fa}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 "Segoe UI","Microsoft YaHei",Arial,sans-serif}}
main{{max-width:940px;margin:28px auto;background:#fff;border:1px solid var(--line);border-radius:16px;padding:34px 40px}}
.kicker{{letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-size:12px;font-weight:700}}
h1{{font-size:28px;line-height:1.25;margin:8px 0 6px}} .sub{{color:var(--muted);margin:0 0 22px}}
.cards{{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0 24px}}
.card{{flex:1 1 150px;border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:#f8fbfd}}
.card .label{{font-size:12px;color:var(--muted);letter-spacing:.06em}} .card .value{{font-size:23px;font-weight:700;margin-top:4px}}
table{{width:100%;border-collapse:collapse;margin:14px 0 20px;font-size:14px}}
th,td{{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}} thead th{{background:#eef4f8;font-size:12px;letter-spacing:.04em}}
td.num{{font-variant-numeric:tabular-nums;white-space:nowrap}} td.hint{{color:var(--muted);font-size:12px}}
.scenario{{border-left:4px solid var(--accent);background:#f4f9fc;padding:12px 16px;border-radius:0 10px 10px 0;margin:14px 0}}
h2{{font-size:16px;margin:24px 0 8px}} li{{margin:4px 0}} .foot{{color:var(--muted);font-size:12px;border-top:1px solid var(--line);margin-top:26px;padding-top:12px}}
@media print{{body{{background:#fff}} main{{border:0;margin:0;max-width:none;padding:0}}}}
</style></head><body><main>
<div class="kicker">tfl-dex · hypothetical link-closure simulation</div>
<h1>{_html.escape(title)}</h1>
<p class="sub">伦敦多模式交通网络（2013 快照） · 假设检验，非实时状态、非历史 DISR 记录</p>
<div class="scenario"><b>模拟操作：</b>删除 <b>{_html.escape(a['label'])}（#{a['id']}）</b> 与 <b>{_html.escape(b['label'])}（#{b['id']}）</b> 之间的直接连接。<br>
影响的原始层：{layers}；聚合权重合计 {result['input']['aggregated_weight_removed']}（跨层合并后的权重相加），移除 {result['input']['underlying_links_removed']} 条原始连边。</div>
<div class="cards">
<div class="card"><div class="label">基准效率 E（全 369 站）</div><div class="value">{_e(base['efficiency'])}</div></div>
<div class="card"><div class="label">中断后效率 E′</div><div class="value">{_e(dis['efficiency'])}</div></div>
<div class="card"><div class="label">相对效率损失</div><div class="value">{result['loss_pct']:.4f}%</div></div>
<div class="card"><div class="label">效率保留比例</div><div class="value">{result['efficiency_pct_of_baseline']:.4f}%</div></div>
</div>
<h2>基线 vs 中断后</h2>
<table><thead><tr><th>指标</th><th>基线</th><th>中断后</th><th>变化（后−前）</th><th>口径备注</th></tr></thead><tbody>{trs}</tbody></table>
<h2>计算口径与边界</h2><ul>{notes}</ul>
<p class="foot">生成时间：{generated} · 数据：伦敦多模式交通网络 2013 · 工具：tfl-dex（本地计算，不上传数据）</p>
</main></body></html>"""
    return head
