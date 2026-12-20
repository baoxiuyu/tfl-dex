"""Command line entry point: ``tfl-dex info | impact | top | simulate``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import loader
from .impact import analyse, rank
from .report import write_csv, write_html


def _fmt_pct(value: float) -> str:
    return f"{value:6.2f}%"


def cmd_info(args) -> int:
    root = loader.dataset_root(args.data)
    nodes = loader.read_nodes(Path(root) / "london_transport_nodes.txt")
    layers = loader.read_layers(Path(root) / "london_transport_layers.txt")
    edges = loader.read_edges(Path(root) / "london_transport_multiplex.edges")
    collapsed = loader.collapse_edges(edges)
    disruptions = loader.list_disruptions(Path(root) / "Disruptions")

    per_layer = {}
    for e in edges:
        per_layer[e.layer] = per_layer.get(e.layer, 0) + 1

    print(f"stations  {len(nodes)}")
    print(f"layers    {len(layers)}")
    for lid in sorted(layers):
        print(f"  {lid}: {layers[lid]}  links={per_layer.get(lid, 0)}")
    print(f"links     {len(collapsed)}  (from {len(edges)} rows, parallel links merged)")
    print(f"events    {len(disruptions)}")
    return 0


def cmd_impact(args) -> int:
    base, impacts, layers = analyse(args.data, workers=args.workers)

    print(f"stations  {base['n_nodes']}")
    print(f"links     {base['n_edges']}")
    print(f"components {base['n_components']} (largest {base['largest_component']})")
    print(f"reachable pairs {base['reachable_pairs']:,}")
    print(f"global efficiency E = {base['efficiency']:.6f}")
    print(f"events    {len(impacts)}")

    worst = rank(impacts, "loss_pct", 1)[0]
    print(
        f"worst     {worst.disr_id} ({worst.layer}: {worst.station_a} -> {worst.station_b}) "
        f"loses {_fmt_pct(worst.loss_pct)} of global efficiency"
    )

    csv_path = write_csv(impacts, Path(args.out) / "impact.csv", layer_ids=sorted(layers),
                         sort_by="loss_pct")
    html_path = write_html(impacts, Path(args.out) / "report.html", base, layers,
                           top_n=args.top)
    print(f"wrote     {csv_path}")
    print(f"wrote     {html_path}")
    return 0


def cmd_top(args) -> int:
    base, impacts, layers = analyse(args.data, workers=args.workers)
    print(f"base E = {base['efficiency']:.6f} over {base['n_nodes']} stations")
    print(f"{'rank':>4}  {'event':<8} {'layer':<12} {'link':<34} {'loss':>7} {'cut':>4} {'isol':>5}")
    for i, item in enumerate(rank(impacts, args.sort, args.n), start=1):
        link = f"{item.station_a} -> {item.station_b}"[:34]
        value = getattr(item, args.sort)
        shown = _fmt_pct(value) if args.sort.endswith("_pct") else str(value)
        print(f"{i:>4}  {item.disr_id:<8} {item.layer:<12} {link:<34} {shown:>7} "
              f"{item.edges_removed:>4} {item.nodes_isolated:>5}")
    return 0


def cmd_simulate(args) -> int:
    from . import webui
    argv = ["--port", str(args.port), "--host", args.host]
    if args.no_browser:
        argv.append("--no-browser")
    return webui.main(argv)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tfl-dex",
        description="Disruption impact on the London Tube / Overground / DLR multiplex.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="describe the dataset")
    info.add_argument("--data", default="data/london_multiplex")
    info.set_defaults(func=cmd_info)

    impact = sub.add_parser("impact", help="analyse all disruptions and write reports")
    impact.add_argument("--data", default="data/london_multiplex")
    impact.add_argument("--out", default="out")
    impact.add_argument("--top", type=int, default=20, help="rows in the HTML chart")
    impact.add_argument("--workers", type=int, default=None,
                        help="parallel event workers (default: auto for >=16 events)")
    impact.set_defaults(func=cmd_impact)

    top = sub.add_parser("top", help="print the worst disruptions")
    top.add_argument("--data", default="data/london_multiplex")
    top.add_argument("-n", type=int, default=10)
    top.add_argument("--sort", default="loss_pct",
                     choices=["loss_pct", "edges_removed", "nodes_isolated",
                              "largest_component", "frequency_pct"])
    top.add_argument("--workers", type=int, default=None,
                     help="parallel event workers (default: auto for >=16 events)")
    top.set_defaults(func=cmd_top)

    simulate = sub.add_parser(
        "simulate", help="launch the local browser what-if simulator (any direct link closure)"
    )
    simulate.add_argument("--port", type=int, default=8765,
                          help="preferred port; later ports are tried if busy")
    simulate.add_argument("--host", default="127.0.0.1")
    simulate.add_argument("--no-browser", action="store_true",
                          help="print the URL without opening a browser")
    simulate.set_defaults(func=cmd_simulate)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
