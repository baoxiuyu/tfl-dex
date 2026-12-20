"""Local browser UI for the London multiplex link-closure what-if tool.

Run ``python run.py simulate`` from the repository root, or
``python -m tfl_dex.webui``.  Everything runs locally with the Python standard
library only; no data leaves the machine.
"""
from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Iterable, Optional

from . import simulator

HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>伦敦交通网络中断模拟器 · tfl-dex</title>
<style>
:root{
  --ink:#0e1b2a; --muted:#5d6f80; --paper:#f4f1ea; --card:#ffffff; --line:#d9e1e8;
  --navy:#0b2438; --teal:#0a6f79; --teal2:#0f8c83; --amber:#c9792b; --red:#b23a3a;
  --soft:#eef5f5; --shadow:0 24px 70px rgba(12,31,48,.12);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);background:
  radial-gradient(1100px 520px at 88% -10%, #cfe4e2 0%, transparent 60%),
  radial-gradient(900px 420px at -5% 25%, #e8dcbf 0%, transparent 55%), var(--paper);
  font:15px/1.65 "Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;}
a{color:var(--teal)}
.wrap{max-width:1220px;margin:0 auto;padding:24px 22px 56px}
header.hero{background:linear-gradient(135deg,#0a2235 0%,#0d3541 58%,#0b5e62 100%);color:#eef8f6;border-radius:24px;padding:26px 32px 24px;position:relative;overflow:hidden;box-shadow:var(--shadow)}
header.hero::after{content:"";position:absolute;right:-70px;top:-90px;width:360px;height:360px;border-radius:50%;border:1px solid rgba(255,255,255,.14);box-shadow:0 0 0 44px rgba(255,255,255,.035),0 0 0 92px rgba(255,255,255,.025)}
.kicker{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#8fd3cb;font-weight:700}
h1{margin:6px 0 8px;font-size:clamp(26px,3.4vw,38px);line-height:1.16;font-weight:700;letter-spacing:-.01em}
.hero p{margin:0;max-width:720px;color:#c5d9dd;font-size:15px}
.badges{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}
.badge{font-size:12px;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.07);padding:4px 10px;border-radius:999px;color:#d7e9e9}
.hero .disclaimer{margin-top:14px;padding-top:12px;border-top:1px solid rgba(255,255,255,.15);font-size:12.5px;color:#a9c6ca;max-width:900px}
.workspace{display:grid;grid-template-columns:328px minmax(0,1fr);gap:20px;margin-top:20px;align-items:stretch}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:0 8px 28px rgba(15,35,50,.06)}
.form-card{padding:22px 22px 20px}
h2{margin:0 0 4px;font-size:19px;line-height:1.3}
.hint{color:var(--muted);font-size:12.5px;margin:0 0 14px}
label.fieldlabel{display:block;font-size:12px;font-weight:700;letter-spacing:.08em;color:#4f6476;margin:14px 0 5px;text-transform:uppercase}
.fieldhead{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:14px 0 5px}
.fieldhead .fieldlabel{margin:0}
.fieldnote{font-size:11.5px;color:var(--teal);font-weight:600;white-space:nowrap}
select{width:100%;appearance:none;border:1px solid #c8d4dc;background:#fbfdfd url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%234a6475' stroke-width='1.6' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat right 12px center;border-radius:10px;padding:11px 34px 11px 12px;font:14px/1.3 inherit;color:var(--ink);cursor:pointer}
select:focus,button:focus-visible{outline:2px solid #0b8090;outline-offset:2px}
.swap-row{display:flex;justify-content:center;margin:7px 0}
button{font:inherit;cursor:pointer;border-radius:11px;transition:transform .08s ease, background .15s ease, opacity .15s}
button:active{transform:translateY(1px)}
.ghost{border:1px solid #cfdae1;background:#f8fbfc;color:#34546a;padding:7px 12px;font-size:12.5px}
.ghost:hover{background:#edf5f7}
.primary{width:100%;border:0;background:linear-gradient(135deg,#0b6f79,#0a5b6a);color:#fff;font-weight:700;font-size:15.5px;padding:13px 16px;margin-top:16px;box-shadow:0 10px 22px rgba(10,111,121,.22)}
.primary:hover{background:linear-gradient(135deg,#0d7d85,#0b6675)}
.primary[disabled]{opacity:.6;cursor:wait}
.row-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px}
.row-actions .ghost{flex:1}
.msg{margin-top:14px;border-radius:11px;padding:10px 12px;font-size:13.5px;display:none}
.msg.err{display:block;background:#fdf0ee;border:1px solid #f0c5bd;color:#8d2f23}
.map-card{position:relative;min-width:0;padding:18px 18px 14px;display:flex;flex-direction:column;overflow:hidden}
.map-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.map-head h2{font-size:18px}
.map-sub{margin:2px 0 0;color:var(--muted);font-size:12px}
.map-tools{display:flex;align-items:center;gap:6px}
.zoom-label{font-size:11.5px;color:#526a7c;font-variant-numeric:tabular-nums;min-width:42px;text-align:right}
.map-tool{width:29px;height:29px;padding:0;border:1px solid #cfdae1;background:#f8fbfc;color:#34546a;font-size:16px;line-height:1;border-radius:8px;font-weight:700}
.map-tool:hover{background:#edf5f7}
.map-tool.reset{width:auto;padding:0 9px;font-size:12px;font-weight:600}
.map-wrap{position:relative;flex:1;min-height:320px;border-radius:14px;overflow:hidden;border:1px solid #dfe8ec;background:radial-gradient(760px 420px at 62% 36%,#edf4f5 0%,#f9fbfb 55%,#eef4f5 100%);touch-action:none}
#network-map{display:block;width:100%;height:100%;min-height:420px;cursor:grab;user-select:none}
#network-map.dragging{cursor:grabbing}
#network-map text{font-family:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;pointer-events:none}
.base-link{stroke:#b8c8d3;stroke-width:1.15;stroke-linecap:round;vector-effect:non-scaling-stroke;fill:none}
.link-hi{stroke:#0f8c83;stroke-width:2.5;stroke-linecap:round;vector-effect:non-scaling-stroke;fill:none;opacity:0;pointer-events:none}
.link-hi.on{opacity:.9}
.link-hi.a-link.on{stroke:#0f8c83;stroke-width:2.6;opacity:.8}
.link-hi.hover-link.on{stroke:#d28a34;stroke-width:2.7;opacity:.95}
.link-hi.pick.on{stroke:#c9792b;stroke-width:3.6;opacity:1}
.station{cursor:pointer}
.station .dot{fill:#fbfefe;stroke:#294b5c;stroke-width:1.35;transition:fill .12s ease,stroke-width .12s ease}
.station .hit{fill:transparent;stroke:none}
.station.nbr-a .dot{fill:#7fd0c6;stroke:#075d67;stroke-width:1.7}
.station.nbr-hover .dot{fill:#f3bf73;stroke:#8e4f0e;stroke-width:1.7}
.station.hovered .dot{fill:#0b2438;stroke:#ffffff;stroke-width:2.2}
.station.is-a .dot{fill:#0a6f79;stroke:#ffffff;stroke-width:2.6}
.station.is-b .dot{fill:#c9792b;stroke:#ffffff;stroke-width:2.6}
.station.is-a,.station.is-b{filter:drop-shadow(0 1px 2px rgba(12,31,48,.35))}
.map-label{fill:#1f3d50;font-weight:600;paint-order:stroke;stroke:#f7fbfb;stroke-width:3.4px;stroke-linejoin:round}
.map-label.lab-a{fill:#075e66;font-weight:700}
.map-label.lab-b{fill:#9a5410;font-weight:700}
.map-label.lab-hover{fill:#0b2438;font-weight:700}
.map-label.lab-nbr{fill:#0d6070;font-weight:500}
.map-foot{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:10px;color:#536b7c;font-size:11.8px}
.legend{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.legend i{display:inline-block;width:9px;height:9px;border-radius:50%;border:1px solid #1d4254;background:#fff}
.legend i.a{background:#0a6f79;border-color:#0a6f79}
.legend i.b{background:#c9792b;border-color:#c9792b}
.legend i.n{background:#c6e8e2;border-color:#0a6f79}
.map-foot .foot-hint{margin-left:auto;color:#687e8d;text-align:right}
.map-tip{position:absolute;z-index:5;max-width:285px;background:#0b2438;color:#f2f8f8;border-radius:11px;padding:10px 12px;box-shadow:0 12px 30px rgba(8,28,42,.28);font-size:12px;line-height:1.45;pointer-events:none}
.map-tip .tip-title{font-size:13.5px;font-weight:700;overflow-wrap:anywhere}
.map-tip .tip-title span{font-weight:500;color:#92c7c8;margin-left:4px}
.map-tip .tip-sub{color:#9fc0c8;font-size:11px;margin:1px 0 4px}
.map-tip ul{margin:0;padding-left:16px;max-height:136px;overflow:hidden}
.map-tip li{margin:1px 0}
.map-tip li span{color:#9fc0c8;margin-left:3px}
.map-tip .tip-foot{margin-top:6px;color:#8fb2bd;font-size:10.5px}
.result-col{min-width:0;margin-top:20px}
.empty{padding:46px 30px;text-align:center;color:var(--muted)}
.empty .big{font-size:36px;line-height:1;margin-bottom:12px;color:#7ba7ad}
.res-hero{padding:24px 26px 22px;background:linear-gradient(160deg,#ffffff 0%,#f2f8f8 100%)}
.res-top{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap}
.path{font-size:13px;color:var(--muted);margin-bottom:2px}
.pair{font-size:21px;font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere}
.pair .arrow{color:#7da3a8;padding:0 6px;font-weight:400}
.loss{font-size:40px;font-weight:800;line-height:1;font-variant-numeric:tabular-nums;color:#0b6a73;letter-spacing:-.02em}
.loss small{font-size:17px;font-weight:700;color:#3e7b82;letter-spacing:0}
.loss-label{font-size:11.5px;color:var(--muted);letter-spacing:.08em;text-transform:uppercase;font-weight:700;margin-bottom:5px;text-align:right}
.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:20px}
.m{background:#fff;border:1px solid #e0e9ed;border-radius:12px;padding:11px 13px;min-width:0}
.m .k{font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.m .v{font-size:19px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:2px;white-space:nowrap}
.m .sub{font-size:11.5px;color:var(--muted);margin-top:2px}
.insight{padding:12px 14px;border-radius:11px;background:var(--soft);border:1px solid #d4e5e4;font-size:13.5px;color:#1e4f57;margin-top:14px}
.detail-card{margin-top:16px;overflow:hidden}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:16px 20px 10px;flex-wrap:wrap}
.card-head h2{font-size:17px}
.card-head .small{font-size:12px;color:var(--muted)}
.table-scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:9px 14px;border-top:1px solid #e6edf1;text-align:left;vertical-align:top}
thead th{border-top:0;background:#f5f8fa;font-size:11.5px;color:#51677a;letter-spacing:.04em;font-weight:700}
th{font-weight:600;color:#263d4f;white-space:nowrap}
td.num{font-variant-numeric:tabular-nums;white-space:nowrap}
td.note{color:var(--muted);font-size:12.2px}
tr.changed td{font-weight:600}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:#e7f1f1;color:#20646b;margin-left:4px;font-weight:600}
.layerbox{padding:14px 20px 18px;border-top:1px solid #e6edf1;font-size:13px;color:#39515f}
.layerbox b{color:#1d3547}
.layerbox ul{margin:6px 0 0;padding-left:18px}
.layerbox li{margin:3px 0}
.notes{padding:16px 20px 20px;font-size:12.6px;color:#536a79;border-top:1px solid #e6edf1}
.notes h3{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#435d6d;margin:0 0 6px}
.notes ul{margin:0;padding-left:18px}
.notes li{margin:4px 0}
.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.actions .ghost,.actions .primary{width:auto;margin:0}
footer{color:#778a95;font-size:12px;text-align:center;margin-top:30px}
@media(max-width:860px){.workspace{grid-template-columns:1fr}.map-wrap{min-height:380px}#network-map{min-height:380px}.map-foot .foot-hint{margin-left:0;text-align:left}}
@media(max-width:820px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.loss{font-size:34px}}
@media(max-width:440px){.wrap{padding:14px 12px 40px}header.hero{padding:26px 22px}.metrics{grid-template-columns:1fr 1fr}.res-hero{padding:20px 17px}}
</style>
</head>
<body>
<div class="wrap">
<header class="hero">
  <div class="kicker">tfl-dex · what-if laboratory</div>
  <h1>伦敦交通网络中断模拟器</h1>
  <p>在地图上查看站点与直连关系，选一条现有连边，假设它中断，看看这张网络会损失多少效率。每次计算都基于论文同一套口径，在本地即时完成。</p>
  <div class="badges" id="badges"></div>
  <div class="disclaimer">⚠ 这是 2013 年历史快照上的拓扑假设检验，不是实时交通信息，也不预测真实事件。结果不包含客流、班次、票价、容量或改乘行为。</div>
</header>
<div class="workspace">
  <section class="card form-card" aria-label="模拟设置">
    <h2>设置一次中断</h2>
    <p class="hint">先选站点 A，站点 B 只会列出与 A <b>直接相连</b>的站点。也可以在地图上点选：点普通站点设为 A，点高亮邻居设为 B。站名是数据源里的原始拼写。</p>
    <label class="fieldlabel" for="sel-a">站点 A</label>
    <select id="sel-a" autocomplete="off"></select>
    <div class="swap-row"><button class="ghost" id="btn-swap" type="button" aria-label="交换两个站点">↑↓ 交换 A / B</button></div>
    <div class="fieldhead"><label class="fieldlabel" for="sel-b">站点 B</label><span class="fieldnote" id="b-note"></span></div>
    <select id="sel-b" autocomplete="off"></select>
    <button class="primary" id="btn-run" type="button">运行假设模拟</button>
    <div class="row-actions">
      <button class="ghost" id="btn-example" type="button">示例：Stepneygreen ↔ Whitechapel</button>
    </div>
    <div class="msg err" id="msg" role="alert" aria-live="polite"></div>
  </section>
  <section class="card map-card" id="map-card" aria-label="交通网络地图">
    <div class="map-head">
      <div>
        <h2>网络地图</h2>
        <p class="map-sub">站点按 2013 年数据里的经纬度绘制；悬停看站名与直连邻居，滚轮缩放、拖动平移</p>
      </div>
      <div class="map-tools" aria-label="地图缩放">
        <span class="zoom-label" id="zoom-label">100%</span>
        <button class="map-tool" id="btn-zoom-out" type="button" aria-label="缩小地图" title="缩小">−</button>
        <button class="map-tool" id="btn-zoom-in" type="button" aria-label="放大地图" title="放大">＋</button>
        <button class="map-tool reset" id="btn-zoom-reset" type="button" title="回到全图">全图</button>
      </div>
    </div>
    <div class="map-wrap">
      <svg id="network-map" viewBox="0 0 1000 610" role="img" aria-label="伦敦交通网络地图"></svg>
    </div>
    <div class="map-foot">
      <span class="legend"><i class="a"></i>站点 A</span>
      <span class="legend"><i class="b"></i>站点 B</span>
      <span class="legend"><i class="n"></i>A 的直连邻居</span>
      <span class="foot-hint">悬停 / 点选地图节点也可以操作</span>
    </div>
    <div class="map-tip" id="map-tip" hidden></div>
  </section>
</div>
<section class="result-col" id="results" aria-live="polite">
    <div class="card" id="placeholder">
      <div class="empty"><div class="big">◎</div>选好两个站点，点「运行假设模拟」<br><span style="font-size:12.5px">默认已填好一个真实存在的直接连接作为示例</span></div>
    </div>
    <div id="result" hidden>
      <div class="card res-hero">
        <div class="res-top">
          <div>
            <div class="path">假设：移除两点之间的直接连接</div>
            <div class="pair" id="pair-title"></div>
          </div>
          <div>
            <div class="loss-label">相对全网效率损失</div>
            <div class="loss"><span id="loss-val">—</span><small>%</small></div>
          </div>
        </div>
        <div class="metrics">
          <div class="m"><div class="k">基线效率 E</div><div class="v" id="m-base">—</div><div class="sub">中断前，全 369 站</div></div>
          <div class="m"><div class="k">中断后效率 E′</div><div class="v" id="m-aft">—</div><div class="sub" id="m-retain">—</div></div>
          <div class="m"><div class="k">效率变化 ΔE</div><div class="v" id="m-delta">—</div><div class="sub">E′ − E</div></div>
          <div class="m"><div class="k">连通分量</div><div class="v" id="m-comp">—</div><div class="sub" id="m-comp-sub">—</div></div>
          <div class="m"><div class="k">孤立站点</div><div class="v" id="m-iso">—</div><div class="sub" id="m-iso-sub">—</div></div>
          <div class="m"><div class="k">可达站点对</div><div class="v" id="m-pairs">—</div><div class="sub" id="m-pairs-sub">—</div></div>
        </div>
        <div class="insight" id="insight"></div>
      </div>

      <div class="card detail-card">
        <div class="card-head"><h2>基线 vs 中断后</h2><span class="small">变化列 = 中断后 − 基线</span></div>
        <div class="table-scroll">
        <table>
          <thead><tr><th>指标</th><th>基线</th><th>中断后</th><th>变化</th><th>口径 / 备注</th></tr></thead>
          <tbody id="cmp-body"></tbody>
        </table>
        </div>
        <div class="layerbox">
          <b>被移除的连接</b>
          <div id="layer-info"></div>
          <ul id="layer-list"></ul>
        </div>
        <div class="notes">
          <h3>计算口径与限制</h3>
          <ul id="notes-list"></ul>
        </div>
        <div class="actions" style="padding:0 20px 20px">
          <button class="ghost" id="btn-download" type="button">下载本次模拟报告（HTML）</button>
        </div>
      </div>
    </div>
  </section>
<footer>tfl-dex · 本地计算 · 无网络请求 · 数据快照 2013 · 指标与论文一致（加权全局效率，边权 w 表示连接强度，距离成本 1/w）</footer>
</div>
<script>
const STATIONS = __STATIONS__;
const META = __META__;
const $ = (id) => document.getElementById(id);
const labels = new Map(STATIONS.map(s => [s.id, s.label]));
const byId = new Map(STATIONS.map(s => [s.id, s]));
const fmt = (v, d = 6) => Number(v).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
const fmtInt = (v) => Number(v).toLocaleString('en-US');
let LAST = null;
let RUN_SEQ = 0;

const SVGNS = 'http://www.w3.org/2000/svg';
const MAP_W = 1000, MAP_H = 610, MAP_PAD = 36;
const MAP_MIN_ZOOM = 1, MAP_MAX_ZOOM = 9;
let zoom = 1, tx = 0, ty = 0, hoverId = null;
let dragging = false, moved = false, dragStart = null;
let nodeEls = new Map(), hiEls = [], proj = {}, mapReady = false;

function populate() {
  const selA = $('sel-a');
  const frag = document.createDocumentFragment();
  for (const s of STATIONS) {
    const opt = document.createElement('option');
    opt.value = String(s.id);
    opt.textContent = `${s.label}（#${s.id}）`;
    frag.appendChild(opt);
  }
  selA.appendChild(frag);
  const params = new URLSearchParams(location.search);
  const qa = params.get('a'), qb = params.get('b');
  const hasA = qa !== null && byId.has(Number(qa));
  const hasB = qb !== null && byId.has(Number(qb));
  const a = hasA ? Number(qa) : 348; // stepneygreen
  selA.value = String(a);
  rebuildB(hasB ? Number(qb) : (a === 348 ? 10 : null)); // whitechapel for the default example
  $('badges').innerHTML = [
    `${META.nodes} 个站点`, `${META.links} 条聚合连边`, `${META.raw_multiplex_edges} 条原始多层连边`,
    `${META.layers.length} 个层次：Tube 聚合 / Overground / DLR`, '数据快照 2013'
  ].map(t => `<span class="badge">${t}</span>`).join('');
}

function rebuildB(preferred) {
  const selA = $('sel-a'), selB = $('sel-b');
  const a = byId.get(Number(selA.value));
  const ids = a && a.neighbors ? a.neighbors.slice() : [];
  const items = ids.map(id => byId.get(id)).filter(Boolean)
    .sort((x, y) => x.label.localeCompare(y.label) || x.id - y.id);
  selB.innerHTML = '';
  for (const s of items) {
    const opt = document.createElement('option');
    opt.value = String(s.id);
    opt.textContent = `${s.label}（#${s.id}）`;
    selB.appendChild(opt);
  }
  const pref = preferred === null || preferred === undefined ? null : Number(preferred);
  if (pref !== null && ids.includes(pref)) selB.value = String(pref);
  else if (items.length) selB.value = String(items[0].id);
  $('b-note').textContent = `仅显示 ${items.length} 个直连站点`;
}

function setError(text) {
  const el = $('msg');
  if (!text) { el.style.display = 'none'; el.textContent = ''; return; }
  el.style.display = 'block'; el.textContent = text;
}

function deltaText(v, d = 6, signed = true) {
  const n = Number(v);
  const s = fmt(Math.abs(n), d);
  if (n === 0) return s;
  return (n > 0 ? (signed ? '+' : '') : '−') + s;
}

function render(r) {
  LAST = r;
  $('placeholder').hidden = true;
  $('result').hidden = false;
  const a = r.input.node_a, b = r.input.node_b;
  $('pair-title').innerHTML = `${a.label} <span class="arrow">↔</span> ${b.label} <span style="font-weight:400;color:#6d8792;font-size:13px">(#${a.id} / #${b.id})</span>`;
  $('loss-val').textContent = Number(r.loss_pct).toFixed(4);
  $('m-base').textContent = fmt(r.baseline.efficiency);
  $('m-aft').textContent = fmt(r.disrupted.efficiency);
  $('m-retain').textContent = `保留基线的 ${Number(r.efficiency_pct_of_baseline).toFixed(4)}%`;
  $('m-delta').textContent = deltaText(r.delta_efficiency, 6);
  $('m-delta').style.color = r.delta_efficiency < -1e-12 ? '#a24b2a' : 'inherit';
  const compDelta = r.disrupted.n_components - r.baseline.n_components;
  $('m-comp').textContent = `${r.baseline.n_components} → ${r.disrupted.n_components}`;
  $('m-comp-sub').textContent = compDelta === 0 ? '连通分量数不变' : `增加 ${compDelta} 个`;
  const isoDelta = r.disrupted.isolated_nodes - r.baseline.isolated_nodes;
  $('m-iso').textContent = `${r.baseline.isolated_nodes} → ${r.disrupted.isolated_nodes}`;
  $('m-iso-sub').textContent = isoDelta === 0 ? '没有新增孤立站点' : `新增 ${isoDelta} 个孤立站`;
  const pairDelta = r.disrupted.reachable_pairs - r.baseline.reachable_pairs;
  $('m-pairs').textContent = fmtInt(r.disrupted.reachable_pairs);
  $('m-pairs-sub').textContent = pairDelta === 0 ? `与基线相同（共 ${fmtInt(r.baseline.reachable_pairs)} 对）` : `比基线少 ${fmtInt(Math.abs(pairDelta))} 对`;

  // Plain-language reading of the numbers, generated from the result itself.
  let insight = '';
  if (r.loss_pct <= 5e-7) {
    insight = '效率几乎没有变化：这次断边对该指标的影响可以忽略。';
  } else if (r.disrupted.n_components > r.baseline.n_components || pairDelta < 0) {
    insight = `网络被切开了：连通分量从 ${r.baseline.n_components} 个变成 ${r.disrupted.n_components} 个，${fmtInt(Math.abs(pairDelta))} 对站点不再可达。损失同时来自“断联”和“绕路”。`;
  } else {
    insight = '网络仍然连通：没有新增孤立站点，可达站点对数量也没变；效率损失来自部分站点对的最短路径变长。';
  }
  const w = r.input.aggregated_weight_removed;
  insight += ` 这次移除的聚合边权为 ${w}（距离成本为 1/${w}）。`;
  $('insight').textContent = insight;

  const rows = [
    ['加权全局效率 E', fmt(r.baseline.efficiency), fmt(r.disrupted.efficiency), deltaText(r.delta_efficiency, 6), '核心指标；分母固定为全 N(N−1)'],
    ['相对效率损失', '—', `${Number(r.loss_pct).toFixed(4)}%`, '—', '(E − E′) / E × 100%'],
    ['连通分量数', r.baseline.n_components, r.disrupted.n_components, deltaText(compDelta, 0), '越少越连通，但不是效率指标'],
    ['最大连通分量（站）', r.baseline.largest_component, r.disrupted.largest_component, deltaText(r.disrupted.largest_component - r.baseline.largest_component, 0), '包含的站点数'],
    ['孤立站点数', r.baseline.isolated_nodes, r.disrupted.isolated_nodes, deltaText(isoDelta, 0), '度数为 0 的站点数'],
    ['可达站点对', fmtInt(r.baseline.reachable_pairs), fmtInt(r.disrupted.reachable_pairs), deltaText(pairDelta, 0), '只数“能否到达”，与效率分开看'],
    ['聚合连边数', r.baseline.n_links, r.disrupted.n_links, deltaText(r.disrupted.n_links - r.baseline.n_links, 0), '同对站点的跨层边先合并权重再计 1 条'],
  ];
  $('cmp-body').innerHTML = rows.map((row, i) => `<tr class="${i === 0 ? 'changed' : ''}"><th>${row[0]}</th><td class="num">${row[1]}</td><td class="num">${row[2]}</td><td class="num">${row[3]}</td><td class="note">${row[4]}</td></tr>`).join('');

  $('layer-info').innerHTML = `两端点间共 ${r.input.underlying_links_removed} 条原始连边，分布在下列层；聚合后权重相加为 <b>${w}</b>，整条聚合边一并移除。`;
  $('layer-list').innerHTML = r.input.by_layer.map(l => `<li>${l.layer}：${l.raw_links} 条边，权重 ${l.weight}</li>`).join('');
  $('notes-list').innerHTML = r.notes.map(n => `<li>${n}</li>`).join('');
}

async function runSimulation() {
  const seq = ++RUN_SEQ;
  const a = Number($('sel-a').value), b = Number($('sel-b').value);
  setError('');
  if (a === b) { setError('请选择两个不同的站点。'); return; }
  const stationA = byId.get(a);
  if (!stationA || !stationA.neighbors.includes(b)) {
    setError('站点 B 只能选与站点 A 直接相连的站点。');
    return;
  }
  const btn = $('btn-run');
  btn.disabled = true; btn.textContent = '计算中…';
  try {
    const res = await fetch('/api/simulate', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({a, b})});
    const data = await res.json();
    if (seq !== RUN_SEQ) return;
    if (!res.ok) { setError(data.error || `计算失败（HTTP ${res.status}）`); return; }
    render(data);
    const u = new URL(location.href);
    u.searchParams.set('a', String(a)); u.searchParams.set('b', String(b));
    history.replaceState(null, '', u);
  } catch (err) {
    if (seq !== RUN_SEQ) return;
    setError('无法连接本地计算进程。请确认终端里的 python run.py simulate 仍在运行，然后重试。');
  } finally {
    if (seq === RUN_SEQ) { btn.disabled = false; btn.textContent = '运行假设模拟'; }
  }
}

function downloadReport() {
  if (!LAST || !LAST.report_html) return;
  const a = LAST.input.node_a.label, b = LAST.input.node_b.label;
  const blob = new Blob([LAST.report_html], {type:'text/html;charset=utf-8'});
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `tfl-dex-simulation_${a}_${b}.html`;
  document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

const esc = (v) => String(v).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));

function svgNode(tag, attrs = {}) {
  const node = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

function svgPoint(svg, clientX, clientY) {
  const pt = svg.createSVGPoint();
  pt.x = clientX; pt.y = clientY;
  const ctm = svg.getScreenCTM();
  if (!ctm) return {x: MAP_W / 2, y: MAP_H / 2};
  const p = pt.matrixTransform(ctm.inverse());
  return {x: p.x, y: p.y};
}

function initMap() {
  const svg = $('network-map');
  const pts = STATIONS.filter(s => typeof s.lat === 'number' && typeof s.lon === 'number');
  const latMin = Math.min(...pts.map(s => s.lat)), latMax = Math.max(...pts.map(s => s.lat));
  const lonMin = Math.min(...pts.map(s => s.lon)), lonMax = Math.max(...pts.map(s => s.lon));
  const cosLat = Math.cos(((latMin + latMax) / 2) * Math.PI / 180);
  const dx = (lonMax - lonMin) * cosLat, dy = latMax - latMin;
  const scale = Math.min((MAP_W - 2 * MAP_PAD) / dx, (MAP_H - 2 * MAP_PAD) / dy);
  const offX = (MAP_W - dx * scale) / 2, offY = (MAP_H - dy * scale) / 2;
  for (const s of pts) proj[s.id] = {x: offX + (s.lon - lonMin) * cosLat * scale, y: offY + (latMax - s.lat) * scale};

  const root = svgNode('g', {id: 'map-root'});
  const gEdges = svgNode('g', {id: 'map-edges'});
  const gHi = svgNode('g', {id: 'map-hi'});
  const gNodes = svgNode('g', {id: 'map-nodes'});
  const gLabels = svgNode('g', {id: 'map-labels'});
  const seen = new Set();
  for (const s of STATIONS) {
    if (!proj[s.id]) continue;
    for (const nid of s.neighbors) {
      if (!proj[nid]) continue;
      const lo = Math.min(s.id, nid), hi = Math.max(s.id, nid), key = lo + '-' + hi;
      if (seen.has(key)) continue;
      seen.add(key);
      const p1 = proj[s.id], p2 = proj[nid];
      const attrs = {x1: p1.x.toFixed(2), y1: p1.y.toFixed(2), x2: p2.x.toFixed(2), y2: p2.y.toFixed(2)};
      gEdges.appendChild(svgNode('line', Object.assign({class: 'base-link'}, attrs)));
      const hiLine = svgNode('line', Object.assign({class: 'link-hi'}, attrs));
      hiLine.dataset.a = String(lo); hiLine.dataset.b = String(hi);
      gHi.appendChild(hiLine); hiEls.push(hiLine);
    }
  }
  for (const s of STATIONS) {
    if (!proj[s.id]) continue;
    const p = proj[s.id];
    const g = svgNode('g', {class: 'station'});
    g.dataset.id = String(s.id);
    g.setAttribute('transform', `translate(${p.x.toFixed(2)} ${p.y.toFixed(2)})`);
    const hit = svgNode('circle', {class: 'hit', r: 11});
    const dot = svgNode('circle', {class: 'dot', r: 4.2});
    g.append(hit, dot);
    g.addEventListener('pointerenter', (e) => { if (dragging) return; setHover(s.id); showTip(s.id, e); });
    g.addEventListener('pointermove', (e) => { if (hoverId === s.id) positionTip(e); });
    g.addEventListener('pointerleave', () => { if (dragging) return; if (hoverId === s.id) { setHover(null); hideTip(); } });
    g.addEventListener('click', () => { if (moved) return; pickFromMap(s.id); });
    gNodes.appendChild(g); nodeEls.set(s.id, g);
  }
  root.append(gEdges, gHi, gNodes, gLabels);
  svg.appendChild(root);
  mapReady = true;

  svg.addEventListener('wheel', (e) => {
    e.preventDefault();
    const pt = svgPoint(svg, e.clientX, e.clientY);
    zoomAt(Math.exp(-e.deltaY * 0.0012), pt.x, pt.y);
  }, {passive: false});
  svg.addEventListener('pointerdown', (e) => {
    if (e.button !== undefined && e.button !== 0) return;
    dragging = true; moved = false;
    dragStart = {x: e.clientX, y: e.clientY, tx, ty};
    svg.classList.add('dragging');
    setHover(null); hideTip();
    try { svg.setPointerCapture(e.pointerId); } catch (_) {}
  });
  svg.addEventListener('pointermove', (e) => {
    if (!dragging || !dragStart) return;
    const dx = e.clientX - dragStart.x, dy = e.clientY - dragStart.y;
    if (!moved && Math.abs(dx) + Math.abs(dy) > 4) moved = true;
    if (!moved) return;
    const ctm = svg.getScreenCTM();
    if (!ctm) return;
    if (zoom <= 1.001) { tx = 0; ty = 0; applyZoom(); return; }
    tx = dragStart.tx + dx / ctm.a; ty = dragStart.ty + dy / ctm.d;
    applyZoom();
  });
  const endDrag = (e) => {
    if (!dragging) return;
    dragging = false; svg.classList.remove('dragging');
    try { svg.releasePointerCapture(e.pointerId); } catch (_) {}
  };
  svg.addEventListener('pointerup', endDrag);
  svg.addEventListener('pointercancel', endDrag);
  $('btn-zoom-in').addEventListener('click', () => zoomAt(1.45, MAP_W / 2, MAP_H / 2));
  $('btn-zoom-out').addEventListener('click', () => zoomAt(1 / 1.45, MAP_W / 2, MAP_H / 2));
  $('btn-zoom-reset').addEventListener('click', () => { zoom = 1; tx = 0; ty = 0; applyZoom(); });
  applyZoom();
}

function zoomAt(factor, cx, cy) {
  const old = zoom;
  const next = Math.max(MAP_MIN_ZOOM, Math.min(MAP_MAX_ZOOM, old * factor));
  if (Math.abs(next - old) < 1e-4) return;
  const wx = (cx - tx) / old, wy = (cy - ty) / old;
  zoom = next; tx = cx - wx * zoom; ty = cy - wy * zoom;
  if (zoom <= 1.0001) { zoom = 1; tx = 0; ty = 0; }
  applyZoom();
}

function applyZoom() {
  const root = $('map-root'); if (!root) return;
  root.setAttribute('transform', `translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${zoom.toFixed(4)})`);
  $('zoom-label').textContent = Math.round(zoom * 100) + '%';
  sizeNodeDots();
  renderLabels();
}

function sizeNodeDots() {
  const inv = 1 / Math.pow(zoom, 0.58);
  for (const g of nodeEls.values()) {
    const dot = g.querySelector('.dot'), hit = g.querySelector('.hit');
    const selected = g.classList.contains('is-a') || g.classList.contains('is-b');
    const hovered = g.classList.contains('hovered');
    if (dot) dot.setAttribute('r', ((selected ? 6.4 : hovered ? 5.4 : 4.2) * inv).toFixed(2));
    if (hit) hit.setAttribute('r', (11 * inv).toFixed(2));
  }
}

function renderLabels() {
  const layer = $('map-labels'); if (!layer) return;
  layer.innerHTML = '';
  const a = Number($('sel-a').value), b = Number($('sel-b').value);
  const picked = new Map();
  const add = (id, tag = '') => {
    if (!byId.has(id)) return;
    const prev = picked.get(id);
    if (prev === undefined || (tag && tag.length > prev.length)) picked.set(id, tag);
  };
  add(a, 'A'); add(b, 'B');
  if (hoverId !== null) {
    add(hoverId, '');
    const hs = byId.get(hoverId);
    if (hs) for (const n of hs.neighbors) add(n, '');
  }
  for (const [id, tag] of picked) {
    if (!proj[id]) continue;
    const p = proj[id], s = byId.get(id);
    const isHover = hoverId === id;
    let anchor = 'start', dx = 9, dy = 5, fs = 12;
    if (tag === 'A') { anchor = 'end'; dx = -10; dy = -7; fs = 13.5; }
    else if (tag === 'B') { anchor = 'start'; dx = 10; dy = 17; fs = 13.5; }
    else if (isHover) { anchor = 'middle'; dx = 0; dy = -15; fs = 12.5; }
    const text = svgNode('text', {
      x: (p.x + dx / zoom).toFixed(2), y: (p.y + dy / zoom).toFixed(2),
      'font-size': (fs / zoom).toFixed(2), 'text-anchor': anchor,
      class: 'map-label' + (tag ? ' lab-' + tag.toLowerCase() : (isHover ? ' lab-hover' : ' lab-nbr'))
    });
    text.style.strokeWidth = (3.2 / zoom).toFixed(2) + 'px';
    text.textContent = (tag ? tag + ' · ' : '') + s.label;
    layer.appendChild(text);
  }
}

function setHover(id) {
  if (hoverId === id) return;
  hoverId = id;
  updateMapState();
}

function updateMapState() {
  if (!mapReady) return;
  const a = Number($('sel-a').value), b = Number($('sel-b').value);
  const A = byId.get(a), nbrA = new Set(A ? A.neighbors : []);
  const H = hoverId !== null ? byId.get(hoverId) : null, nbrH = new Set(H ? H.neighbors : []);
  for (const [id, g] of nodeEls) {
    g.classList.toggle('is-a', id === a);
    g.classList.toggle('is-b', id === b);
    g.classList.toggle('nbr-a', nbrA.has(id));
    g.classList.toggle('nbr-hover', hoverId !== null && nbrH.has(id));
    g.classList.toggle('hovered', id === hoverId);
  }
  const lo = Math.min(a, b), hi = Math.max(a, b);
  for (const line of hiEls) {
    const ea = Number(line.dataset.a), eb = Number(line.dataset.b);
    const pick = ea === lo && eb === hi;
    const aLink = ea === a || eb === a;
    const hoverLink = hoverId !== null && (ea === hoverId || eb === hoverId);
    line.classList.toggle('pick', pick);
    line.classList.toggle('a-link', aLink && !pick);
    line.classList.toggle('hover-link', hoverLink);
    line.classList.toggle('on', pick || aLink || hoverLink);
  }
  sizeNodeDots();
  renderLabels();
}

function showTip(id, e) {
  const s = byId.get(id), tip = $('map-tip');
  if (!s || !tip) return;
  const neighbors = s.neighbors.map(n => byId.get(n)).filter(Boolean);
  const coord = typeof s.lat === 'number' && typeof s.lon === 'number'
    ? ` · ${s.lat.toFixed(4)}°N, ${Math.abs(s.lon).toFixed(4)}°${s.lon < 0 ? 'W' : 'E'}` : '';
  tip.innerHTML =
    `<div class="tip-title">${esc(s.label)}<span>#${s.id}</span></div>` +
    `<div class="tip-sub">直接相连 ${neighbors.length} 个站点${coord}</div>` +
    `<ul>${neighbors.map(n => `<li>${esc(n.label)}<span>#${n.id}</span></li>`).join('')}</ul>` +
    `<div class="tip-foot">点击：设为 A；若它是 A 的高亮邻居则设为 B</div>`;
  tip.hidden = false;
  positionTip(e);
}

function positionTip(e) {
  const tip = $('map-tip'), card = $('map-card');
  if (!tip || tip.hidden || !card) return;
  const rect = card.getBoundingClientRect();
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  let x = e.clientX - rect.left + 16, y = e.clientY - rect.top + 16;
  if (x + tw > rect.width - 10) x = e.clientX - rect.left - tw - 14;
  if (y + th > rect.height - 10) y = e.clientY - rect.top - th - 14;
  tip.style.left = Math.max(10, Math.min(x, rect.width - tw - 10)) + 'px';
  tip.style.top = Math.max(10, Math.min(y, rect.height - th - 10)) + 'px';
}

function hideTip() { const tip = $('map-tip'); if (tip) tip.hidden = true; }

function pickFromMap(id) {
  const selA = $('sel-a'), selB = $('sel-b');
  const a = Number(selA.value), b = Number(selB.value);
  if (id === a) return;
  const sa = byId.get(a);
  if (sa && sa.neighbors.includes(id)) {
    if (id === b) return;
    selB.value = String(id);
    updateMapState();
    runSimulation();
  } else {
    selA.value = String(id);
    rebuildB(null);
    updateMapState();
    runSimulation();
  }
}

function init() {
  populate();
  initMap();
  updateMapState();
  $('sel-a').addEventListener('change', () => { rebuildB($('sel-b').value); updateMapState(); runSimulation(); });
  $('sel-b').addEventListener('change', () => { updateMapState(); runSimulation(); });
  $('btn-swap').addEventListener('click', () => {
    const a = $('sel-a').value, b = $('sel-b').value;
    $('sel-a').value = b;
    rebuildB(a);
    updateMapState();
    runSimulation();
  });
  $('btn-example').addEventListener('click', () => { $('sel-a').value = '348'; rebuildB(10); updateMapState(); runSimulation(); });
  $('btn-run').addEventListener('click', runSimulation);
  $('btn-download').addEventListener('click', downloadReport);
  runSimulation();
}
document.addEventListener('DOMContentLoaded', init);
</script>
</body>
</html>
"""


def _safe_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render_page() -> bytes:
    page = HTML.replace("__STATIONS__", _safe_json(simulator.station_options()))
    page = page.replace("__META__", _safe_json(simulator.data_meta()))
    return page.encode("utf-8")


def make_server(port: int = 8765, host: str = "127.0.0.1", port_scan: int = 20) -> ThreadingHTTPServer:
    """Create a local HTTP server; tries the next ports if ``port`` is busy."""
    state: dict = {"page": None}
    page_cache: list[bytes] = []

    class Handler(BaseHTTPRequestHandler):
        server_version = "tfl-dex-sim/1.0"

        def log_message(self, fmt, *args):  # keep the console quiet during normal use
            pass

        def _send(self, status: int, data: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def _json(self, status: int, obj: dict) -> None:
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                if not page_cache:
                    page_cache.append(render_page())
                self._send(200, page_cache[0], "text/html; charset=utf-8")
            elif path == "/api/meta":
                self._json(200, simulator.data_meta())
            elif path == "/api/stations":
                self._json(200, {"stations": simulator.station_options()})
            elif path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self._json(404, {"error": "未找到该路径。"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            if path != "/api/simulate":
                self._json(404, {"error": "未找到该路径。"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            if length <= 0 or length > 16_384:
                self._json(400, {"error": "请求内容为空或过大。"})
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError
                a, b = body.get("a"), body.get("b")
            except (ValueError, UnicodeDecodeError):
                self._json(400, {"error": "请求格式不正确。"})
                return
            try:
                result = simulator.simulate_link_closure(a, b)
            except simulator.SimulationError as exc:
                self._json(400, {"error": str(exc)})
                return
            except Exception as exc:  # pragma: no cover - defensive boundary
                self._json(500, {"error": f"计算过程出错：{exc}"})
                return
            result["report_html"] = simulator.report_html(result)
            self._json(200, result)

    ports: Iterable[int] = [port] if port == 0 else range(port, port + max(1, port_scan))
    last_exc: Optional[OSError] = None
    for p in ports:
        try:
            httpd = ThreadingHTTPServer((host, p), Handler)
            httpd.daemon_threads = True
            state["page"] = None
            return httpd
        except OSError as exc:
            last_exc = exc
            continue
    raise OSError(f"无法绑定 {host}:{port} 起的 {max(1, port_scan)} 个端口：{last_exc}")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="伦敦交通网络中断模拟器（本地网页）")
    parser.add_argument("--port", type=int, default=8765, help="首选端口，默认 8765；被占用会自动往后尝试")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认仅本机 127.0.0.1")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args(argv)
    try:
        httpd = make_server(port=args.port, host=args.host)
    except OSError as exc:
        print(f"启动失败：{exc}")
        return 1
    host, port = httpd.server_address[0], httpd.server_address[1]
    url = f"http://{host}:{port}"
    print("tfl-dex 中断模拟器已启动")
    print(f"打开： {url}")
    print("按 Ctrl+C 结束。这个窗口需要保持打开，网页才能工作。")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
