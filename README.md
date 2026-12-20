# tfl-dex

**一次交通中断，到底让整个网络“难走”了多少？**

`tfl-dex` 是一个零第三方运行依赖的 Python 命令行工具：对伦敦多层交通网络的 **325 个历史中断场景**逐个打分——切断多少条连边、孤立多少站点、全网通行效率下降多少，并输出一张可以直接讨论的结果表。

![中断影响报告预览](docs/report_preview.png)

**不想安装？直接看结果：**

- [在线报告（GitHub Pages，浏览器打开即可）](https://baoxiuyu.github.io/tfl-dex/out/report.html)
- [全部 325 个事件的 CSV](out/impact.csv) · [原始 HTML 报告](out/report.html)（在 GitHub 上点 **Raw / 下载** 后用浏览器打开）
- 最省事：上面的截图就是报告实拍。

## 30 秒看懂

- **输入**：论文使用的 London multiplex transport 公开数据集——**369 个站点、441 行原始边**（把同一对站点的平行边合并后是 **430 条连边**）、**325 个记录中断**（2013 年从 TfL 采集）。
- **每个事件算什么**：切断了多少连边；孤立多少站点；加权全局效率 `E`（分母固定为全部站点 `n(n-1)`，断开而不可达的站点对贡献为 0）以及相对正常网络的损失率。
- **最醒目的结果**：DISR325 损失 **14.65%**（最高）；DISR20 损失 **11.23%**，并把网络分成 **3 个连通分量**；DISR19 的 **19.47%** 是“前 20 重要车站排名分歧率”，**不是**效率损失。全部 325 个事件的孤立站点数与数据集 `DAMAGED_NODES%` 列 **325/325 完全一致**。
- **谁用得上**：交通 / 网络分析者；想复现论文指标的人；想看一个完整小作品的数据分析读者。

## 我该怎么用？

| 你是谁 | 从这里开始 |
|---|---|
| 只想看结果 / 不懂代码 | 点上面的[在线报告](https://baoxiuyu.github.io/tfl-dex/out/report.html)或看截图；**0 安装**。 |
| 想自己点一点、玩一次“如果这条边断了” | 双击 `start-simulator.bat`，或运行 `python run.py simulate`，浏览器会打开 `http://127.0.0.1:8765/`。**同样 0 安装、不联网、只读本地数据。** |
| 想自己跑一遍 | 复制下面四行命令；需要 **Python 3.10+**，不用装任何第三方运行库。全量约 **18 秒**。 |
| 想换数据 / 改代码 | 看 `src/tfl_dex/`、`tests/` 和下面的“口径与验证”；建议先跑通原始数据再改。 |
| 想把结果放进自己的表格 / 报告 | `out/impact.csv` 一行一个事件，按 `loss_pct` 降序；直接打开或导入 Excel。 |

## 照着复制粘贴

```bash
git clone https://github.com/baoxiuyu/tfl-dex.git
cd tfl-dex
python run.py impact --data data/london_multiplex --out out
```

`run.py` 已经把 `src/` 接好并调用命令行入口，**不用 `pip install`**，也不需要联网装包（运行只需要标准库）。跑完打开 `out/report.html`（Windows：`start out\report.html`；macOS：`open out/report.html`；Linux：`xdg-open out/report.html`）。Windows 若没有 `python` 命令，把 `python` 换成 `py -3`。

不想生成网页，只想在终端里看最严重的几个事件：

```bash
python run.py top -n 10 --data data/london_multiplex
```

想在浏览器里自己点选一次中断：

```bash
python run.py simulate
```

浏览器会自动打开 `http://127.0.0.1:8765/`（端口被占用会自动往后找）。停止服务：在终端按 `Ctrl+C`。

想把 `tfl-dex` 安装成全局命令（可选）：`python -m pip install -e .`，之后可以用 `tfl-dex impact ...` 代替上面的 `python run.py ...`。

全量分析默认在事件数 ≥16 时启用多进程；在 12 核 Windows 上约 **18 秒**。要强制单进程（或观察对比）加 `--workers 1`。跑测试：`python -m pip install pytest` 然后 `python -m pytest -q`（**22 项测试，不联网**）。

## 本地中断模拟器（浏览器界面）

`python run.py simulate` 会启动一个只监听本机的网页，数据仍是仓库里的 2013 年 London multiplex 快照，计算口径与上面的 325 事件全量分析完全相同——**没有另写一套公式，也不调用任何在线服务**。

1. 站点 A 从 369 个站点里选；站点 B 的下拉框会自动收窄为**与 A 直接相连的邻居**（也可以用 `?a=348&b=10` 带参数打开）。界面会提示这两个站点之间实际存在哪些层的直接连边、合并后的权重是多少。想用地图选：点普通站点设为 A（高亮它的邻居并把 B 设为首个邻居），点 A 的高亮邻居则设为 B；交换按钮会同步交换两端。
2. 右侧是 2013 年 London multiplex 快照的**交互式网络地图**：站点固定在数据里的经纬度投影上，悬停任意站点会显示站名、编号、坐标和它的全部直接邻居，并在图上标出 A / B 及其邻居；支持滚轮或按钮缩放（45%–320%）、拖动平移和“全图”复位。
3. 点“运行假设模拟”。默认示例是 `stepneygreen (#348) ↔ whitechapel (#10)`：基线效率 0.120384 → 中断后 0.119798，相对效率损失 0.4868%，效率变化 ΔE = −0.000586，连通分量 1 → 1、孤立站点 0 → 0、可达站点对 67,896 不变。**这说明这一刀没把网络切断，但让部分站点对的最短路变长了。**
4. 页面展示基线 / 中断后的效率、连通分量、最大连通分量、孤立站点、可达站点对、聚合连边数，以及底部的口径表格；可以下载当前这次模拟的自包含 HTML 报告。
5. 只能移除**当前网络里真实存在的直接连边**；两个站点之间没有直接连边、选同一站、输入非法时，会给出明确提示，而不是编一个结果。一次只模拟这一对站点合并后的连接。
6. **模拟器是反事实沙盘，不是历史事件回放**：325 个历史中断里，只有 21 个恰好移除 1 条聚合边，10 个只改变边权、不删边，其余 294 个会移除 2–27 条聚合边（多数是多条线路/区段同时受影响）。因此“选两个直连站点断一边”只对应论文里的一类简单情形，不能用它解释所有真实中断。
7. 可选参数：`--port 8766` 改端口，`--no-browser` 不自动开浏览器，`--host 127.0.0.1` 改监听地址（不建议开到局域网）。浏览器只是本地界面，关闭终端里的进程页面就停止工作。

## 输出文件

- `out/report.html`——一个自包含网页（内联 CSS 与 SVG，无 JS、无外链）：顶部 6 个总览数字、最大损失事件摘要、Top 20 条形图、全部 325 行表格。截图见上。
- `out/impact.csv`——一行一个事件，按 `loss_pct` 排序：

| disr_id | layer | station_pair | links cut | stations isolated | components | largest | efficiency | loss_pct |
|---|---|---|---|---|---|---|---|---|
| DISR325 | northern | eastfinchley - morden | 27 | 19 | 22 | 335 | 0.102752 | 14.6468 |
| DISR281 | northern | goldersgreen - morden | 26 | 18 | 21 | 335 | 0.102815 | 14.5944 |
| DISR181 | northern | highbarnet - stockwell | 24 | 16 | 19 | 335 | 0.102866 | 14.5518 |
| DISR20 | northern | camdentown - kennington | 12 | 4 | 7 | 345 | 0.106871 | 11.2255 |
| DISR1 | metropolitan | aldgate - bakerstreet | 1 | 0 | 1 | 369 | 0.115314 | 4.2117 |

## 边界：它不做什么

- **不是实时导航，也不是预测模型**：它只对数据集里的 325 个**历史记录中断**做离线、确定性的事后计算；不会预测下一次哪里会断，也不给出行路线。
- **不是 TfL 官方产品**：数据和口径来自公开学术研究与论文方法，不代表 TfL 的运营判断；数据是 2013 年的历史快照。
- **`19.47%` 不是效率损失**：那是“排名分歧率”（前 20 重要车站排名 vs 正常网络）；数据集的 `DAMAGED_NODES%` 也是连通性统计，不是效率。三个指标不要混着讲。
- **不是大规模在线服务**：当前全量重算；325 个事件约 18 秒，更多事件需要增量模式（见“下一步”）。
- **交互版只做一次单边移除**：`python run.py simulate` 能点选（下拉或地图）两个**直接相连**的站点，移除这一对站点之间的聚合连边并重算全网效率；不能选不存在的边，不支持多站点同时失效、按历史事件回放或路线推荐。历史事件多为多边/区段级中断（325 个中只有 21 个恰好是单条聚合边移除），模拟器是对单边假设的简化沙盘。只读 2013 年静态拓扑，不是实时运营系统。
- **暂不复现论文里的固定节点效率**：这里的主指标用全站点固定分母 `n(n-1)`；固定节点版本留作后续的第二意见。

## 口径与验证

### 加权全局效率（Latora & Marchiori, 2001）

```
E = 1 / (n(n-1)) * Σ_{i≠j} 1/d_ij
```

- `d_ij` 是站点 `i` 到 `j` 的最短路径距离；连边权重 `w`（客流代理）取倒数作为距离成本 `1/w`——越繁忙的连边“越近”。
- 分母始终用**全部站点** `n(n-1)`：断开后不可达的站点对贡献 `0`，所以“切断网络”会真正拉低 `E`。
- 每个事件的损失：`(E_base - E_disrupted) / E_base * 100`。
- 孤立站点数（`nodes_isolated`）与可达站点对数是不同问题，不混用。

### 与源论文核对

| 量 | 论文 | 本工具 |
|---|---|---|
| 站点 / 连边 | 369 / 430 | 369 / 430 |
| 正常网络全局效率 | 0.1204 | **0.120384** |
| DISR20 Camden Town–Kennington 损失 | 11.23% | **11.2255%** |
| DISR1 Aldgate–Baker Street 损失 | （论文有报告） | 4.2117% |
| 逐事件孤立站点数 | 数据集 `DAMAGED_NODES%` | 325/325 完全一致 |

**441 行 → 430 条边**：边文件有 441 行，其中 11 行是同一无序站点对重复出现（不同线路层或方向）；`loader.collapse_edges()` 把它们按权重相加合并为 430。不做这一步，边数和 `E` 都对不上论文。

## 性能

每个事件删掉的连边不同，所以每个事件都要以全部 369 个站点为源各跑一遍 Dijkstra。内层用整数索引邻接表 + 密集距离数组；`analyse()` 按 CPU 核并行分派事件：**325 个事件在 12 核 Windows 上约 18 秒**（输出与单进程逐字节一致）。这是离线分析工具，不是亚秒级在线服务。

## 项目结构

```
src/tfl_dex/loader.py      读取数据 + 合并平行边（441 → 430）
src/tfl_dex/efficiency.py  加权全局效率（距离成本 1/w）
src/tfl_dex/graph.py       union-find + 连通性统计
src/tfl_dex/impact.py      逐事件影响与排名
src/tfl_dex/report.py      写 CSV 与自包含 HTML（内联 SVG）
src/tfl_dex/cli.py         info / impact / top / simulate
src/tfl_dex/simulator.py   单条聚合连边中断的精确重算与自包含报告
src/tfl_dex/webui.py       本地浏览器界面（标准库 http.server + 内联 HTML/CSS/JS）
run.py                     免安装入口：python run.py ...
tests/test_core.py         合成小数据；效率、边合并与报告测试（12 项）
tests/test_simulator.py    模拟器数据层 + 本地 HTTP API 测试（10 项）
start-simulator.bat        Windows 双击启动模拟器
data/london_multiplex/     论文公开数据与许可
out/                       已跑好的 impact.csv 与 report.html
docs/report_preview.png    报告截图（README 顶部引用）
```

## 下一步（明确还没做）

- 多连边同时中断 / 按历史事件回放的交互界面（当前交互版只模拟两个站点之间**一条聚合连边**的移除）。
- 增量模式：把新事件追加到已有 CSV，而不是每次全量重算。
- 固定节点效率（`N0 = |V0|` 仅以存活站点为分母）作为全站点版本之外的第二意见。
- 扩展到千级以上事件的缓存与更快算法。

## 数据与许可

London multiplex transport network：De Domenico et al. (2014), *Navigability of interconnected networks under random failures*, PNAS。数据按 **ODbL**（数据库）与 **DbCL**（内容）发布，需署名；许可见 `data/london_multiplex/LICENSE_odbl-10.txt` 与 `LICENSE_dbcl-10.txt`。代码为 **MIT**，见 [LICENSE](LICENSE)，作者 Ka Kwan Lau。

## English at a glance

`tfl-dex` scores every recorded disruption (325 events) on the London multiplex transport network (369 stations, 441 raw edge rows collapsed to 430 links). For each event it reports cut links, isolated stations, weighted global efficiency and relative loss. It uses only the Python 3.10+ standard library and writes a self-contained HTML report plus `out/impact.csv`; all 325 events run in about 18 seconds on a 12-core Windows machine. Interactive what-if simulator: `python run.py simulate` (or `start-simulator.bat`) opens a local browser page with an interactive geographic network map (hover for station names and neighbours; click to pick A, then a highlighted neighbour for B), a B dropdown restricted to A's directly connected neighbours, and the exact efficiency loss from removing that aggregated link. Note: this is a single-edge counterfactual, not a replay engine — most recorded disruptions (294 of 325) cut 2–27 aggregated links. Validated against the source thesis: baseline efficiency 0.120384, DISR20 loss 11.2255%, and 325/325 exact matches on isolated-station counts. 22 offline tests. MIT code; dataset ODbL/DbCL. Screenshot: `docs/report_preview.png`; online report: [baoxiuyu.github.io/tfl-dex/out/report.html](https://baoxiuyu.github.io/tfl-dex/out/report.html).
