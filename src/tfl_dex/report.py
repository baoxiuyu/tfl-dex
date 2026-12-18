"""CSV + single-file HTML output (no JavaScript, no third-party packages)."""
from __future__ import annotations

import csv
import html
from pathlib import Path
from typing import Iterable, List, Sequence

from .impact import Impact, rank

CSV_FIELDS_BASE: Sequence[str] = (
    "disr_id",
    "index",
    "layer",
    "station_a",
    "station_b",
    "frequency_pct",
    "reported_damaged_pct",
    "edges_removed",
    "edges_remaining",
    "nodes_isolated",
    "n_components",
    "largest_component",
    "efficiency",
    "loss_pct",
    "reachable_pairs",
)


def write_csv(impacts: Iterable[Impact], path, layer_ids: Sequence[int] = (),
              sort_by: str = "loss_pct") -> str:
    rows = sorted(impacts, key=lambda i: getattr(i, sort_by), reverse=True)
    fields: List[str] = list(CSV_FIELDS_BASE) + [f"edges_removed_layer{lid}" for lid in layer_ids]

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for item in rows:
            writer.writerow(item.as_dict(tuple(layer_ids)))
    return str(target)


def _bar_chart(items: Sequence[Impact], width: int = 560, bar_h: int = 20, gap: int = 7,
               label_w: int = 250) -> str:
    if not items:
        return ""
    peak = max(i.loss_pct for i in items) or 1.0
    height = len(items) * (bar_h + gap) + gap
    plot_w = max(40, width - label_w)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'role="img" aria-label="Top disruptions by efficiency loss">'
    ]
    for idx, item in enumerate(items):
        y = gap + idx * (bar_h + gap)
        bar = max(2.0, item.loss_pct / peak * plot_w)
        label = f"{item.disr_id} · {item.layer}"
        parts.append(
            f'<text x="0" y="{y + bar_h * 0.72:.1f}" font-size="12" fill="#334155">{html.escape(label)}</text>'
        )
        parts.append(
            f'<rect x="{label_w}" y="{y}" width="{bar:.1f}" height="{bar_h}" rx="3" fill="#2563eb" />'
        )
        parts.append(
            f'<text x="{label_w + bar + 6:.1f}" y="{y + bar_h * 0.72:.1f}" font-size="12" '
            f'fill="#1e293b">{item.loss_pct:.2f}%</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def write_html(impacts: List[Impact], path, base: dict, layers: dict, top_n: int = 20) -> str:
    worst = rank(impacts, "loss_pct", top_n)
    rows = sorted(impacts, key=lambda i: i.loss_pct, reverse=True)
    chart = _bar_chart(worst[:top_n])

    table = []
    for item in rows:
        table.append(
            "<tr>"
            f"<td>{html.escape(item.disr_id)}</td>"
            f"<td>{html.escape(item.layer)}</td>"
            f"<td>{html.escape(item.station_a)} &rarr; {html.escape(item.station_b)}</td>"
            f"<td class='num'>{item.frequency_pct:.2f}%</td>"
            f"<td class='num'>{item.edges_removed}</td>"
            f"<td class='num'>{item.nodes_isolated}</td>"
            f"<td class='num'>{item.largest_component}</td>"
            f"<td class='num'>{item.efficiency:.6f}</td>"
            f"<td class='num strong'>{item.loss_pct:.2f}%</td>"
            "</tr>"
        )

    layer_list = ", ".join(f"{lid} = {html.escape(str(name))}" for lid, name in sorted(layers.items()))
    top = rows[0] if rows else None
    headline = (
        f"Worst event: <strong>{html.escape(top.disr_id)}</strong> "
        f"({html.escape(top.layer)}: {html.escape(top.station_a)} &rarr; {html.escape(top.station_b)}) "
        f"removes {top.edges_removed} links and costs <strong>{top.loss_pct:.2f}%</strong> "
        f"of global efficiency."
        if top else "No disruption events found."
    )

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>tfl-dex — disruption impact</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ font: 15px/1.55 -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
         color: #0f172a; margin: 0; background: #f8fafc; }}
  main {{ max-width: 960px; margin: 0 auto; padding: 40px 24px 64px; }}
  h1 {{ font-size: 26px; margin: 0 0 6px; letter-spacing: -0.01em; }}
  .sub {{ color: #64748b; margin: 0 0 28px; }}
  .cards {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 0 0 28px; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px 16px; min-width: 132px; }}
  .card b {{ display: block; font-size: 20px; font-weight: 650; }}
  .card span {{ color: #64748b; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; }}
  .note {{ background: #fff; border: 1px solid #e2e8f0; border-left: 3px solid #2563eb;
           border-radius: 8px; padding: 14px 16px; margin: 0 0 28px; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 7px 9px; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; position: sticky; top: 0; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  td.strong {{ font-weight: 650; }}
  caption {{ text-align: left; color: #64748b; padding: 8px 0; }}
  footer {{ margin-top: 32px; color: #64748b; font-size: 12px; }}
  code {{ background: #eef2f7; padding: 1px 5px; border-radius: 4px; }}
</style>
</head>
<body>
<main>
  <h1>London multiplex network — disruption impact</h1>
  <p class="sub">Weighted global efficiency (Latora &amp; Marchiori, 2001) over the full station set.
     Distance cost of a link is <code>1 / w</code>; disconnected pairs contribute 0.</p>

  <div class="cards">
    <div class="card"><span>Stations</span><b>{base['n_nodes']}</b></div>
    <div class="card"><span>Links</span><b>{base['n_edges']}</b></div>
    <div class="card"><span>Components</span><b>{base['n_components']}</b></div>
    <div class="card"><span>Reachable pairs</span><b>{base['reachable_pairs']:,}</b></div>
    <div class="card"><span>Base efficiency</span><b>{base['efficiency']:.6f}</b></div>
    <div class="card"><span>Events</span><b>{len(rows)}</b></div>
  </div>

  <p class="note">{headline}</p>

  <h2 style="font-size:17px;margin:0 0 4px;">Top {min(top_n, len(rows))} by efficiency loss</h2>
  {chart}

  <table>
    <caption>All {len(rows)} disruptions, sorted by efficiency loss. Layers: {layer_list}.
      <em>Reachability</em> (connected station pairs) is a different question and is reported in the CSV only.</caption>
    <thead>
      <tr><th>Event</th><th>Layer</th><th>Cut link</th><th>Frequency</th><th>Links cut</th>
          <th>Stations isolated</th><th>Largest component</th><th>E (disrupted)</th><th>Loss</th></tr>
    </thead>
    <tbody>
      {''.join(table)}
    </tbody>
  </table>

  <footer>
    Data: De Domenico, Solé-Ribalta, Gómez, Arenas (2014), <em>Navigability of interconnected
    networks under random failures</em>, PNAS — London multiplex transport dataset, 325 recorded
    disruptions (ODbL for data, DbCL for contents). Code: MIT. Station names, layer labels and
    the 430-link collapse follow the source thesis by KAKWAN LAU (MTHM038, 2025/26).
  </footer>
</main>
</body>
</html>
"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    return str(target)
