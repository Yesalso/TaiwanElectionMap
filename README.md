# 台湾选举得票率地图

把历届选举的官方开票资料，整理成**村里 → 乡镇市区 → 县市**三层的得票率表，再按「领先候选人／政党」填色，输出可直接引用的得票率地图；同一批资料也会做成 4K 开票看板、纯静态互动填色页与配乐影片。

项目成品多为维基百科未收录的原创内容，尤其是**村里层级**的总统票、政党票、区域立委选区与县市长地图。

<p align="center">
  <img src="Precident/2024Precident/maps/%E5%85%A8%E8%87%BA%E7%81%A32024%E5%B9%B4%E7%B8%BD%E7%B5%B1%E5%89%AF%E7%B8%BD%E7%B5%B1%E9%81%B8%E8%88%89_%E5%BE%97%E7%A5%A8%E7%8E%87%E5%9C%B0%E5%9C%96.png" width="30%" alt="2024 总统副总统选举得票率地图">
  <img src="maps/County/2024%E5%B9%B4%E7%AB%8B%E6%B3%95%E5%A7%94%E5%93%A1%E9%81%B8%E8%88%89_%E5%BE%97%E7%A5%A8%E7%8E%87%E5%9C%B0%E5%9C%96.png" width="30%" alt="2024 立法委员选举得票率地图">
  <img src="Mayors/2022NineInOne/map/2022%E7%B8%A3%E5%B8%82%E9%95%B7%E9%81%B8%E8%88%89_%E9%84%89%E9%8E%AE%E5%B8%82%E5%8D%80%E5%BE%97%E7%A5%A8%E7%8E%87.png" width="30%" alt="2022 县市长选举乡镇市区得票率地图">
</p>

## 这个项目产出什么

| 产出 | 内容 | 位置 |
|---|---|---|
| 得票率地图 | 村里／乡镇市区／县市三种解析度，含图例、比例尺与离岛附图 | `Precident/*/maps/`、`Mayors/*/map/`、`LegislationYuan/maps/`、`maps/County/` |
| 跨届比较图 | 两届得票率并列（1994vs2000、2000vs2024、2008vs2020、2012vs2016、2020vs2024 等） | `maps/County/` |
| 统计与稽核文件 | 村里领先政党统计、无资料与未匹配村里清单、县市／乡镇版稽核报告 | 各项目 `maps/`、`LegislationYuan/2012-2024/map/` |
| 4K 开票看板 | 3840×2160，按 `meta.json` 配置现画（非拼图）；2022 九合一与 2026 九合一（中文版＋英文版） | `Mayors/2022NineInOne/board/`、`Mayors/2026NineInOne/board/` |
| 配乐影片 | 看板 PNG → 交叉淡化 → 音画同源时间轴 → 4K MP4（2026 版含片头免责声明、单曲 BGM） | `Mayors/2026NineInOne/Video2026/`、`Video/` |
| 纯静态填色工作台 | 浏览器内点选区填色、政党色系 × 得票率色阶、导出 PNG／SVG／JSON | `AutoDrawMap/webfill/`（立委选区三版）、`AutoDrawMap/webfill_hainan/`（海南市县／乡镇／选区） |
| 配置驱动绘图引擎 | 一份 JSON／dataclass 配置即可出纯地图，支持空白底图、多县市合并、年代与底图预设 | `AutoDrawMap/autodrawmap/` |
| 互动预测页 | 基隆市长选举的政治光谱加权推估（单档 HTML） | `predict/index.html` |

仓库入库约 1,370 个文件、约 260 MiB（以 2026-12-25 计；原始图资、素材、建置产物与个人清理区不入库，见「仓库结构与本地工作区」）。

## 覆盖的选举

| 类别 | 年份 | 备注 |
|---|---|---|
| 总统副总统 | 1996、2000、2004、2008、2012、2016、2020、2024 | 每届 6 个区域村里图；2020、2024 另有全台图 |
| 台北县／新北市长 | 1989、1993、1997、2001、2005、2010、2014、2018、2022 | 村里／乡镇级与跨届比较 |
| 高雄市长 | 2018、2022 | 村里级；另有直辖时期史料整理 |
| 县市长（九合一） | 2022（22 县市）、2026（22 县市） | 2022：村里＋乡镇地图、22 张 4K 看板、配乐影片；2026：中英文双版 4K 看板与英文版 4K 影片（票数与地图目前为 2022 占位，开票后替换，见 `Mayors/2026NineInOne/board/README.md`） |
| 立法委员（不分区政党票） | 2008、2012、2016、2020、2024 | 全台村里／乡镇／县市三版、村里领先政党统计 |
| 立法委员（区域） | 2008（高雄市／县、台中市／县）、2024（台北、新北、基隆、桃园、新竹、苗栗、台中、云林、台南、高雄、台东等 11 县市） | 以村里 dissolve 出选区，选区界画白线；webfill 另提供 2019／2016／2008 三版互动填色 |
| 立法委员（早期） | 1948 第一届、1969–1989、1992–2004、2001 乡镇级 | 历史底图、合成看板与政党得票率地图 |
| 台湾省长 | 1994 | 全台乡镇级 |
| 台北市长 | 1994–2022（8 届） | 开票看板与配乐影片 |
| 基隆市长（预测） | 2026 | 光谱分群加权互动页 |

## 仓库结构与本地工作区

### 已入库

```
TaiwanElection/
├── AutoDrawMap/          配置驱动绘图引擎 + webfill / webfill_hainan 静态填色工作台
├── Get_data/             开票资料爬虫（1994–2022）、转换工具与爬虫经验文件
├── Precident/            总统副总统 1996–2024；每届 data/ + scripts/ + maps/
├── Mayors/               县市长：MayoralElections、Kaohsiung、hsinchucounty、
│                         2022NineInOne、2026NineInOne（中英文看板＋4K 影片）
├── LegislationYuan/      立委：1948、1992–2024、2008／2012／2016／2024 区域与不分区
├── County/               「唯一色底图换色」绘图程式、全台乡镇底图、跨届比较图
├── Script/               早期村里级绘图核心（SHP / GeoJSON 两种图资）
├── Empty_Map/            县市轮廓与村里界空白底图、智慧标注程式
├── Video/                开票看板与配乐影片引擎（src/、docs/ 入库；素材与产物不入库）
├── maps/County/          全台乡镇级成品图与跨届比较图
├── Shared/               共用色票（Color.txt）与文字渲染模组
├── study/                Python 后端学习计划、讲义与「唯一色底图换色法」课程
├── predict/              基隆市长光谱加权预测互动页
├── txt/                  各县市绘图脚本原型（.txt 内容实为 Python）
└── README.md
```

### 本机工作区（`.gitignore` 排除，不入库）

| 目录 | 大小（约） | 内容 |
|---|---:|---|
| `invalid/` | 1.1 GiB | 已隔离的备份、暂存、旧版与清理区（`hainan_process_20261222`、`mayors_board_tmp_20261224`、`hcm_process_20261206`、`png2/` 等）；含 `清理报告_20261224.md`，不入库 |
| `SHP&JSON/` | 467 MiB | 海岸线／村里界工程：`coast115_osm`（106／108／111／115 四套套用 OSM 海岸线的村里界）、`coast111_115`、`coast106_115`、`coast108_115`、`Hainan`（海南岛 327 乡镇界最终成果）、`repair`、`coastline` 等 |
| `Base_JSON/` | 389 MiB | GeoJSON 图资与 `drawcore.py` 光栅化引擎（2012 村里界、2010 前村里界、新竹海岸线试点等） |
| 原始表格与素材 | — | `YouTube` 以外的 `*.xls(x)`、`Video/assets`、`Video/dist`、`Mayors/*/board/dist`、看板与影片产物等 |

> 新 clone 只会拿到程序、文档与已入库的地图 PNG；要重跑底图相关脚本，需自行准备 `Base_JSON/`、`SHP&JSON/` 与内政部村里界历史图资。运行时生成物统一落到各自 `dist/`、`output/` 或 `invalid/`，均不入库。

## 近期进展（2026-11 ～ 2026-12）

- **2026 九合一**：`Mayors/2026NineInOne/` 在 2022 引擎骨架上扩展，产出 22 县市中文 4K 看板、22 个英文版 `boards_en`（含全国 2 张），以及 24 张照片合成版英文看板；`Video2026/make_2026_county_video.py` 将照片看板与单曲 BGM 合成 3840×2160 MP4（片头 9 秒免责声明、淡黑转场、总长 224 秒），重跑说明见 `Mayors/2026NineInOne/Video2026/重跑指导文档.md`。
- **AutoDrawMap 引擎**：`autodrawmap/` 把「读表 → 名称匹配 → 底图 dissolve → 线稿栅格化 → 洪水填充 → 自检」拆成模块，支持 `twvillage2012.json` 与 `coast115_osm` 106／108／111／115 底图预设；`webfill/` 提供立委选区 2019／2016／2008 三版填色工作台（含右上角蓝绿比例半圆饼图）。
- **海南填色与底图**：`AutoDrawMap/webfill_hainan/` 为纯静态三栏填色页，覆盖 19 个市县级、326 个乡镇（按最新手绘界线切分后 329 个可填色单元）与 66 个示范选区，支持 PNG／SVG／JSON 导出；`SHP&JSON/Hainan/out/Final/Hainan_town_new.shp` 为 327 行乡镇界最终成果。
- **海岸线与村里界修复**：`SHP&JSON/coast115_osm/` 以 OSM 海岸线对齐 106／108／111／115 四套村里界，处理飞地、尖刺、微内环、乡镇内环细缝等问题，逐项记录在 `03_报告文档/`（该目录不入库）。
- **空间整理**：2026-12-24 将 24 项、271.91 MiB 的过程文件移入 `invalid/`；2026-12-25 将 `LegislationYuan/` 内 486 张图片（191.16 MiB）移到 `invalid/png2/` 待确认删除。清理细节与后续空间回收建议见 `invalid/清理報告_20261224.md`（本机）。

## 资料流

```
官方开票页（中选会／政大选研中心存档）
        │  Get_data/scrape_*.py：SHA1 磁碟快取、平行抓取、三层交叉验算
        ▼
Excel：县市 / 乡镇市区 / 村里 三层得票数
        │  convert_*_to_rates.py：先加总票数、再算得票率（绝不平均百分比）
        ▼
统一「各里汇总」表（选举区别｜乡镇市区｜村里｜各候选人／政党得票率）
        │  geopandas 读村里界（或 AutoDrawMap 读 SHP/GeoJSON）
        ▼
名称正规化 → 精确＋模糊比对 → 线稿三层（1px 村里界、3px 乡镇界、5px 县市界／海岸线）
        │  洪水填充（以黑线为堤坝，颜色不跨越任何一条线）＋图例＋标题
        ▼
得票率地图 PNG
        │  AutoDrawMap/webfill：浏览器内填色、导出 PNG/SVG/JSON
        │  Video/src/tools：meta.json＋xlsx＋素材 → 前端 Canvas 现画
        ▼
4K 开票看板 PNG（3840×2160）→ make_video.py（xfade 与 acrossfade 共用转场中点）→ 配乐 MP4
```

## 快速开始

### 1. 环境

Python 3.11 以上（实测 3.13），主要依赖：

```powershell
python -m pip install pandas openpyxl xlrd numpy pillow `
  geopandas shapely matplotlib rasterio scikit-image opencv-python scipy `
  requests beautifulsoup4 opencc-python-reimplemented fonttools imageio-ffmpeg
```

看板渲染需要 Node.js 22+ 与 Microsoft Edge（`render_boards.mjs` 走 Node 内建 WebSocket 直接驱动 Edge CDP，**零 npm 依赖**）。影片合成用 `imageio-ffmpeg` 内附的静态 ffmpeg，不需另装。Windows 主控台建议先设：

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

### 2. 外部图资

以下资料**不在版控内**，需自行准备：

| 资料 | 用途 | 预期位置 |
|---|---|---|
| 内政部村里界历史图资（106、108、111 年版） | 村里级绘图 | `SHP&JSON/`、`D:\Windows\Documents\村里界歷史圖資_111\...`（路径写在脚本档头） |
| `Base_JSON/`（GeoJSON＋`drawcore.py`） | 乡镇底图、空白底图 | 项目根目录 |
| `SHP&JSON/coast115_osm/out/{106,108,111,115}/` | AutoDrawMap 年代底图预设 | `SHP&JSON/` |
| `Video/assets/`、`Video/data/`、`Video/dist/` | 看板素材、原始 xlsx、产物 | `Video/` 下（仅 `src/`、`docs/` 入库） |
| `Mayors/2026NineInOne/board/dist/` | 2026 看板素材与渲染产物 | `Mayors/2026NineInOne/board/` |

各版本 SHP 的 `.dbf` 编码不同：106 年版为 `cp950`，108、111 年版为 UTF-8；旧档 `crs` 可能是 `None`，需先 `set_crs("EPSG:4326")` 再投影 `EPSG:3826`。

### 3. 跑一张图

```powershell
# 抓 2016 总统三层得票率（写入 Get_data/*.xlsx）
python Get_data\scrape_president_2016_rates.py

# 画 2016 桃竹苗村里级地图（脚本档头有 SHP 绝对路径，换机器要先改）
python Precident\2016Precident\scripts\Draw_TCM4_President_2016.py

# 2024 立委不分区政党票（乡镇市区版，免 SHP，用 Colorful.png 换色）
python County\2024LegislatorParty.py

# 2024 区域立委：台南市 A 版（20m/px）或 B 版（10m/px）
python LegislationYuan\2024DistrictLegislator\scripts\Tainan_legislative_map.py A

# AutoDrawMap：一份 JSON 出一张纯地图
cd AutoDrawMap
python -m autodrawmap examples\new_taipei_2024_atlarge.json

# webfill / webfill_hainan：直接双击 index.html 即可，无需服务器
```

### 4. 看板与影片

```powershell
cd Video

# 单场看板：建置资料 → 无头渲染（素材需先备妥于 dist/assets/）
python src\tools\build_board.py src\boards\2018-taipei-mayor
node src\tools\render_boards.mjs --boards 2018-taipei-mayor

# 全量渲染 + 版面验证（PASS/FAIL 逐场输出）
node src\tools\render_boards.mjs --all
python src\tools\verify_layout.py

# 影片：先出草稿，确认后再正式合成
python src\tools\make_video.py --draft
python src\tools\make_video.py
```

2026 九合一中英文看板与 4K 影片的完整重跑步骤见 [`Mayors/2026NineInOne/board/README.md`](Mayors/2026NineInOne/board/README.md) 与 [`Mayors/2026NineInOne/Video2026/重跑指导文档.md`](Mayors/2026NineInOne/Video2026/重跑指导文档.md)；2022 九合一 22 县市看板见 [`Mayors/2022NineInOne/board/README.md`](Mayors/2022NineInOne/board/README.md)。

## 子项目说明

### `AutoDrawMap/` —— 配置驱动绘图引擎与填色工作台

- `autodrawmap/`：`spec.py` 定义全部参数（MapSpec／DataSpec／BaseMapSpec／RenderSpec／LineSpec），`pipeline.py` 串联加载数据、名称匹配、底图 dissolve、栅格化与自检；`presets.py` 统一管理 `twvillage2012.json` 与 `coast115_osm` 106／108／111／115 底图及 2008／2012／2016／2020／2024 年代预设。统一输出**纯地图**（不拼图例／标题），固定写到 `AutoDrawMap/output/`。
- `webfill/`：纯静态三栏填色工作台，内置立委选区三版（2019＝2020／2024 版、2016 五都改制后 73 区、2008 改制前 25 县市原名）；填色后导出 PNG／SVG／JSON，右上角半圆饼图显示蓝绿票数比例。
- `webfill_hainan/`：海南岛版填色页，市县／乡镇／选区三级，支持多选、撤销重做、名称筛选与三种导出；数据由 `export_data.py` 从 `Hainan_town_new.shp` 生成，标签由 `precompute_labels.py` 预计算。
- 详见 [`AutoDrawMap/README.md`](AutoDrawMap/README.md)、[`AutoDrawMap/项目经验与运行方式.md`](AutoDrawMap/项目经验与运行方式.md)、[`AutoDrawMap/webfill_hainan/README.md`](AutoDrawMap/webfill_hainan/README.md)。

### `Get_data/` —— 开票资料爬虫

`GetData.py` 是通用多层入口，会自动辨识 `vote3 / vote312 / vote313 / vote31 / vote32` 五种页面层级；`scrape_president_1996~2020.py` 是各届专用版。核心手法：手动指定 `big5` 解码、以 `sha1(url)` 做磁碟快取断点续抓、全国→县市→乡镇→村里逐级下钻、三层加总与官方公告票数对账。方法论述见 [`Get_data/经验总结_爬虫与环境.md`](Get_data/经验总结_爬虫与环境.md)。

### `Precident/` —— 总统选举（1996–2024）

每届固定 `data/ + scripts/ + maps/`，绘图依地理分区拆成 `North4 / South2 / TCM4 / TCN3 / YCT4` 等脚本，共用的 `President20xx_Common.py` 提供读色票、地名正规化、洪水填充、平票斜纹与自检。新增县市组合的完整检查清单见 [`Precident/2016Precident/scripts/README.md`](Precident/2016Precident/scripts/README.md)。

### `Mayors/` —— 县市长选举

- `MayoralElections/`：台北县／新北市 1989–2022，配置驱动（`DATASETS` 描述每届差异），保留 `scripts/10`、`20`、`35` 等色阶演进版本。
- `KaohsiungMayorlElections/`：高雄市 2018、2022。
- `2022NineInOne/`：22 县市村里／乡镇地图、22 张 4K 看板与全国政党版图看板、配乐影片。
- `2026NineInOne/`：中英文双语 4K 看板（`board/`）、照片合成、英文版 4K 配乐影片（`Video2026/`）与 2026 九合一占位地图（`map/`）。看板排版参数集中在 `county_map.py` 与 `map_manual.json`，照片去背、线宽补强、徽章重制均为独立工具。
- `hsinchucounty/`：新竹县长选举补充资料。

### `LegislationYuan/` —— 立法委员

- `1948/`：第一届立法院选举历史底图与合成说明。
- `1992-2024District/`：1992–2024 区域立委地图、1969–1989 早期选区分区与看板影片工程（`video/`、`video1948-2004/` 含中英文版面）。
- `2008Legislator-at-Large/`：2008 区域立委（高雄、台中）＋不分区；README 把「立委选区界白线、与县市界重合处让位黑线」的规则写死，可直接当新选区模板。
- `2012Legislator-at-Large/`、`2016Legislator-at-Large/`、`2024Legislator-at-Large/`：各届不分区资料与转换程式。
- `2012-2024/`：2012–2024 不分区政党票批次绘图（村里／乡镇／县市）＋村里领先政党统计。
- `2024DistrictLegislator/`：2024 区域立委（含台南 A/B 两版色阶、`verify_tainan.py` 像素验证）。
- `maps/`：整理后的全台成品与稽核文件。

### `County/`、`Script/`、`Empty_Map/` —— 底图与绘图引擎

- `County/`：以「**底图色＝身分证**」的方式换色——`Colorful.png` 每个乡镇一种唯一纯色，`Name_Color_Correspondence.xlsx` 做颜色↔地名对照；用 `np.unique(..., return_inverse=True)` 一次映射，完全不需 SHP。适合快速产出乡镇级与跨届比较图。
- `Script/`：早期村里级核心，含 `normalize_text()` 名称正规化、精确＋`difflib` 模糊匹配、1px 线宽控制与边界擦除。
- `Empty_Map/`：空白底图与智慧标注（质心→代表点→16 方向避线→字级分档→小面编号）；另含海南、海口、新竹等地的空白图生成脚本（部分为本地资料，未入库）。

### `Video/` 与 `Mayors/*/board/` —— 开票看板与配乐影片

`Video/src/engine/` 是所有场次共用的 Canvas 引擎，`src/boards/<id>/meta.json` 是一届选举的唯一人工设定；新增一场＝加一个 `meta.json`＋素材，程式零改动。产物统一落 `dist/`，可整包删除重建。2026 版在共用引擎上新增英文版 `boards_en` 与照片合成；影片合成以音画同源时间轴、xfade/acrossfade 同步转场、片头免责声明与单曲 BGM 为规则。操作手册见 [`Video/docs/`](Video/docs/)。

### `study/` —— 学习讲义

[`study/00_总路线图_学完能做什么.md`](study/00_总路线图_学完能做什么.md) 是 24 天学习路线图；`第01天_唯一色底图换色法.md` 为逐行精讲讲义（含 Day 1 实作脚本与成果）；另附 Python 后端开发学习计划（详细版、重启版、繁体版）。

### `predict/` —— 光谱加权预测

`Keelong.md` 是资料（8 个政治光谱群 × 各候选人渗透率），`index.html` 直接解析 Markdown 表格，用纯 SVG 画环形扇形；改数字不必改程式。

## 绘图与工程惯例

这些规则是全项目共通、也是改图前必读的红线：

1. **三层线稿**：村里界 1px、乡镇市区界 3px、县市界／海岸线 5px；立委选区界另画白线（与县市界重合段让位给黑线）。
2. **色阶固定**：政党代表色集中在 `Shared/Color.txt`（各子项目另有 `color.txt`）；得票率自 35% 起、5% 一档，领先政党决定色系、得票率决定深浅，跨图可比。
3. **洪水填充**：以线稿为封闭堤坝，每一块 4-连通区域填单色，颜色取区域内像素所属村里的众数，保证颜色永不跨越黑线。
4. **名称匹配三件套**：NFKC → 异体字／PUA 映射（如「濓→濂」）→ 去「乡镇市区村里」后缀；先精确后模糊，未匹配一律输出清单并拒绝出图。
5. **聚合顺序**：同一个村里有多个投开票所时，**先加总票数、再算得票率**，不平均百分比。
6. **每一环都要自检**：资料层三层加总对帐；图层「油漆桶单色不变式＋独立几何逐像素比对＋允许色检查」；看板 `verify_layout.py` 逐场断言；影片用波形 MAE 验音画对位；渲染器以 SHA256 manifest 做逐位元组回归。
7. **禁 simplify**：边界几何不做简化，只做 `make_valid`、去零面积碎片与填平微小孔洞（孔洞是栅格化散点的元凶）。
8. **过程隔离**：备份、旧版、暂存与待删文件统一进 `invalid/`（gitignore），保留清单可还原，不污染主目录。

## 新增一届选举的 SOP

1. **抓资料**：复制对应的 `scrape_*.py`，改入口 URL、年份、输出档名；跑 `_check.py` 做三层对帐。
2. **转得票率**：写 `convert_*_to_rates.py`，输出「各里汇总」标准表（先加票数再算率）。
3. **选图资与比例尺**：依选举年挑最接近的村里界版本；先估 `bbox/比例尺` 是否小于 `MAX_PX`，过大就从 20m 放宽到 30m。
4. **复制绘图脚本**：只改 5 处常数（资料档、SHP、`TARGET_COUNTIES`、输出档名、图例起点），或直接在 AutoDrawMap 写一份 JSON 配置；跑完确认四项自检全绿。
5. **补文件**：在该届 `maps/` 留下「无资料与未匹配村里」报告；需要看板时在 `Video/src/boards/` 或 `Mayors/*/board/src/boards/` 新增 `meta.json` 与素材。

## 资料源与声明

- 开票资料：中央选举委员会公开选举结果，透过政治大学选举研究中心存档（`vote.nccu.edu.tw/cec/`）逐页取得；立委部分届次直接使用中选会投开票所原始档（`.xls`／`.xlsx`）。
- 边界图资：内政部地政司「村里界历史图资」（民国 106、108、111 年版）。
- 海岸线参考图资：OpenStreetMap `natural=coastline`（2026-12-11 下载），GeoJSON／SHP 与授权说明见 `SHP&JSON/coastline/README.md`（本机）。
- 海南乡镇界与选区：由海南村界、海岸线资料整理，最终成果与出图示例见 `SHP&JSON/Hainan/README.md`（本机）。
- 投票率、选举人数等行政数据：维基百科与中选会公告，仅作看板页眉资料。
- 本仓库的地图、图表、看板与影片为项目原创产出；原始资料与图资的授权依各主管机关规定。引用成品时请注明「资料来源：中选会」与本项目。
- 本仓库目前未附 `LICENSE` 档。

## 文件索引

| 文件 | 内容 |
|---|---|
| [`AutoDrawMap/README.md`](AutoDrawMap/README.md) | 配置驱动绘图引擎的模块划分、spec 写法与示例 |
| [`AutoDrawMap/项目经验与运行方式.md`](AutoDrawMap/项目经验与运行方式.md) | AutoDrawMap 踩坑与运行方式 |
| [`AutoDrawMap/webfill_hainan/README.md`](AutoDrawMap/webfill_hainan/README.md) | 海南填色页：三级视图、选区方案、手绘界线切分与重新生成数据 |
| [`Mayors/2026NineInOne/board/README.md`](Mayors/2026NineInOne/board/README.md) | 2026 九合一中英文 4K 看板：成果、占位数据说明与工具链 |
| [`Mayors/2026NineInOne/Video2026/重跑指导文档.md`](Mayors/2026NineInOne/Video2026/重跑指导文档.md) | 2026 英文版 4K 配乐影片：重跑指令、时间轴与转场规则 |
| [`Mayors/2022NineInOne/board/README.md`](Mayors/2022NineInOne/board/README.md) | 22 县市 4K 看板的资料来源、版面设计与踩坑记录 |
| [`Video/docs/README_批量做看板.md`](Video/docs/README_批量做看板.md)、[`README_合成视频.md`](Video/docs/README_合成视频.md) | 看板产线、看板→配乐 MP4 的合成与质检 |
| [`LegislationYuan/2008Legislator-at-Large/README.md`](LegislationYuan/2008Legislator-at-Large/README.md) | 区域立委绘图管线、选区白线几何规则、六项自检 |
| [`Precident/2016Precident/scripts/README.md`](Precident/2016Precident/scripts/README.md) | 选县市、挑图资、回针修复与出图检查清单 |
| [`County/README_立委不分區資料整理與地圖製作.md`](County/README_立委不分區資料整理與地圖製作.md) | 「唯一色底图换色」的模板复刻流程 |
| [`Get_data/经验总结_爬虫与环境.md`](Get_data/经验总结_爬虫与环境.md) | 老 ASP 网站爬取、编码与环境问题 |
| [`study/00_总路线图_学完能做什么.md`](study/00_总路线图_学完能做什么.md) | 24 天学习路线图与能力阶梯 |
| `invalid/清理報告_20261224.md`（本机） | 空间清理明细、隔离清单与后续回收建议 |

## 已知限制

- **大量资料不在版控内**：`Base_JSON/`、`SHP&JSON/`、`invalid/`、`Video/assets/`、`Video/data/`、`Video/dist/`、`Mayors/*/board/dist/`、`*.xls(x)`、`*.pdf`、`*.jpg`、`*.mp3`（`Video/` 下）等皆被 `.gitignore` 排除；新 clone 只会拿到程式、文件与已入库的地图 PNG。
- **绝对路径**：多支绘图脚本把村里界 SHP、Python 执行档写死在 `D:\Windows\...`，换机器需先改档头常数。
- **2026 看板占位数据**：`Mayors/2026NineInOne/board/README.md` 注明票数、投票率与地图仍沿用 2022 占位（候选人、选举人数已为真实资料）；正式开票后需替换重建。
- **2026-12 图片隔离**：`LegislationYuan/` 的 486 张图片（191.16 MiB）已在本机移至 `invalid/png2/` 待确认删除；若需使用请从该目录还原，完整清单见 `invalid/png2/清單_LegislationYuan圖片_20261225.json`。
- **资料与图资的时点差异**：选举年的村里名称未必与所选图资版本一致（改制、合并、改名），已用异体字映射与模糊匹配处理，剩余案例逐案列在该届「无资料与未匹配村里」报告，使用成品前建议先读该报告。
- **比例尺与记忆体**：全台村里图动辄 6000×12000 px，`MAX_SAFE_PX`／`MAX_PX` 是防爆记忆体的保险，调整前先看该脚本注解。
- **文件简繁混用**：历史文件与部分 README 仍为繁体或繁简混排；本 README 与新增文件以简体中文为准，路径与档名保留原字符。

---

> 本项目以资料正确性与可追溯性为优先：每一张图背后都有对应的资料表、稽核报告与自检输出。若只想快速看成品，从 `maps/County/` 与各届 `maps/`／`map/` 开始；若想改图，请先读上表的子项目文件。
