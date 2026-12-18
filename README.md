# tfl-dex

Quantify what each recorded disruption actually costs the London transport
network — how many links it cuts, how many stations it strands, and how much
global efficiency the network loses.

Built on the published London multiplex dataset (369 stations, 441 link rows
across Tube / Overground / DLR, 325 recorded disruptions, collected from TfL in
2013). The metric follows the source thesis by Ka Kwan Lau (MTHM038, 2025/26).
No third-party dependencies: standard library only, Python 3.10+.

## Why

A disruption report usually says "this event affected 2.4% of stations". That
number does not tell you whether the network shrugged or cracked. This tool
answers the question a planner or a passenger actually asks: **how much harder
did it become to travel between the stations that are still there?**

## Metric

Weighted **global efficiency** (Latora & Marchiori, 2001):

```
E = 1 / (n(n-1)) * Σ_{i≠j} 1/d_ij
```

- `d_ij` is the shortest-path distance between `i` and `j`. Edge weight `w` is a
  ridership proxy, so it is inverted into a distance cost `1/w` (a busy link is
  "closer").
- The denominator is always the **full** station set `n(n-1)`, so pairs that
  become unreachable contribute `0` and drag `E` down. That is the point: a
  severing cut should hurt, not merely be excluded from the average.
- Per-event loss is `(E_base - E_disrupted) / E_base * 100`.

Station-loss (`nodes_isolated`) and reachable-pair counts are reported alongside
because they answer different questions and are never interchangeable.

## Quick start

```bash
# inventory: stations, layers, links, events
PYTHONPATH=src python -m tfl_dex.cli info --data data/london_multiplex

# score every event, write out/impact.csv and out/report.html
PYTHONPATH=src python -m tfl_dex.cli impact --data data/london_multiplex --out out

# just the worst offenders
PYTHONPATH=src python -m tfl_dex.cli top -n 10 --data data/london_multiplex
```

Install as a command instead:

```bash
pip install -e .
tfl-dex impact --data data/london_multiplex --out out
```

`impact` and `top` score events in parallel by default when there are at least
16 of them; pass `--workers 1` to force one process.

Run the tests (12, no network, tiny synthetic dataset):

```bash
pip install -e ".[dev]"
python -m pytest -q
```

## What it produces

`out/impact.csv` — one row per event, sorted by `loss_pct`:

| disr_id | layer | station_pair | links cut | stations isolated | components | largest | efficiency | loss_pct |
|---|---|---|---|---|---|---|---|---|
| DISR325 | northern | eastfinchley - morden | 27 | 19 | 22 | 335 | 0.102752 | 14.6468 |
| DISR281 | northern | goldersgreen - morden | 26 | 18 | 21 | 335 | 0.102815 | 14.5944 |
| DISR181 | northern | highbarnet - stockwell | 24 | 16 | 19 | 335 | 0.102866 | 14.5518 |
| DISR20 | northern | camdentown - kennington | 12 | 4 | 7 | 345 | 0.106871 | 11.2255 |
| DISR1 | metropolitan | aldgate - bakerstreet | 1 | 0 | 1 | 369 | 0.115314 | 4.2117 |

`out/report.html` — a single self-contained file: headline, inline-SVG bar chart
of the top 20, full table. No JS, no external assets, so it opens from disk or
attaches to an email.

## Performance

Every event removes a different set of links, so each one gets its own Dijkstra
from all 369 sources. The inner loop uses integer-indexed adjacency lists and a
dense distance array, and `analyse()` fans events out over CPU cores: **325
events complete in about 18 seconds on a 12-core Windows machine** (verified by
timing `tfl-dex impact`; output is byte-identical to the single-process run).
This is an offline analysis tool, not a sub-second service; the roadmap below
lists what would be needed for much larger logs.

## Validation against the source thesis

| quantity | thesis | this tool |
|---|---|---|
| stations / links | 369 / 430 | 369 / 430 |
| global efficiency | 0.1204 | **0.120384** |
| DISR20 Camden Town–Kennington loss | 11.23% | **11.2255%** |
| DISR1 Aldgate–Baker Street loss | (reported) | 4.2117% |
| per-event station loss | dataset `DAMAGED_NODES%` | 325/325 exact match on `nodes_isolated` |

**441 rows → 430 links.** The edge file lists 441 rows; 11 of them are the same
unordered station pair appearing twice (parallel links across layers or
directions). The thesis collapses those by summing weights, giving 430 — which
is what `loader.collapse_edges()` does. Without that collapse neither the edge
count nor `E` matches.

Two figures in the thesis are *not* efficiency and must not be conflated:

- **19.47%** is a ranking disagreement, `kendall_distance_to_usual / 2 * 100`
  between the top-20 station ranking of the normal network and the disrupted one
  (Kendall's τ distance). It says *the ranking of stations reshuffled*, not that
  efficiency fell by that much.
- The per-event `DAMAGED_NODES%` column in the dataset is a connectivity
  statistic, not an efficiency measure.

## Layout

```
src/tfl_dex/loader.py       readers + collapse of parallel links (441 → 430)
src/tfl_dex/efficiency.py   weighted global efficiency (distance cost 1/w)
src/tfl_dex/graph.py        union-find + connectivity statistics
src/tfl_dex/impact.py       per-event impact, ranking
src/tfl_dex/report.py       CSV writer + self-contained HTML with inline SVG
src/tfl_dex/cli.py          impact / top / info
tests/test_core.py          synthetic dataset, efficiency + collapse + reports
```

## Roadmap (deliberately not done yet)

- Incremental mode: append new events to an existing CSV instead of recomputing
- A small web UI so a non-technical user can pick an event and see the severed map
- Fixed-node efficiency (the thesis also reports it: `N0 = |V0|` over surviving
  stations only), as a second opinion next to the full-denominator figure
- Scaling beyond a few thousand events: the current run re-parses each event
  file and solves all-pairs efficiency from scratch

## Data

London multiplex transport network, De Domenico et al. (2014), *Navigability of
interconnected networks under random failures*, PNAS. Published under ODbL
(database) and DbCL (contents); see `data/london_multiplex/LICENSE_odbl-10.txt`
and `LICENSE_dbcl-10.txt`. Attribution required.

Code: MIT, see [LICENSE](LICENSE). Dataset: ODbL / DbCL, see
`data/london_multiplex/LICENSE_odbl-10.txt` and `LICENSE_dbcl-10.txt`.
