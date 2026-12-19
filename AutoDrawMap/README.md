# AutoDrawMap — 配置驱动的台湾选举地图绘制引擎

本项目要解决的问题：过去每生成「特定区域 × 特定年份 × 特定选举 × 特定层级」的地图，都要复制一整套绘图脚本。以 `LegislationYuan` 为例，`2024Legislator-at-Large/scripts/10` 与 `20`、`2012-2024/script` 的村里/乡镇/县市三套脚本、`2024DistrictLegislator/scripts/Tainan_legislative_map.py` 之间，有大量几乎相同的逻辑：读 Excel、正規化地名、匹配 SHP、查色阶、画线稿、填色、贴标题图例、自检。

AutoDrawMap 把这些逻辑拆成独立模块，并对外提供统一接口：**只要写一份配置（JSON 或 Python dataclass），就能直接出图**；换年份、换区域、换底图、换比例尺、换配色，都不需要改引擎代码。本项目统一输出**纯地图（不画图例/标题）**，产物固定放在 `AutoDrawMap/output/`；数据来源留空时输出空白底图。

---

## 一、模块拆分

```
AutoDrawMap/
├── README.md
├── autodrawmap/
│   ├── spec.py        # 绘图对象与全部有效参数（MapSpec / DataSpec / BaseMapSpec / RenderSpec / LineSpec）
│   ├── data.py        # 标准表读取 + 同村里多投开票所累加（先加票再算率）、按有效票加权
│   ├── raw.py         # 中选会原始投开票所表解析（2008/2012 多格式、多选区、一行跨多里）
│   ├── basemap.py     # SHP/GeoJSON 读取、CRS 统一、县市过滤、乡镇过滤（打印区域）、村里改挂、回针/微孔清理、军事/港区代理、dissolve
│   ├── presets.py     # 底图版本（coast115_osm 106/108/111/115 + twvillage2012.json）与年代预设（2008/2012/2016/2020/2024）
│   ├── insets.py      # 全台版面：金门/连江左上角附图、乌坵小框、远岛部件剔除
│   ├── names.py       # 地名正規化、去后缀、异体字映射、精确 + 同乡镇异体字模糊匹配
│   ├── color.py       # color.txt 色票读取、色阶范围选择、按得票率查色
│   ├── raster.py      # 线稿栅格化、4-连通洪水填充、油漆桶单色/允许色/几何参考自检
│   ├── pipeline.py    # 主管线 draw_map(spec)：数据/空白→底图→匹配填色→栅格→自检/报告
│   ├── server.py      # 本地网页服务：托管 web/index.html，POST /api/generate 直接生成地图
│   ├── cli.py         # 命令行入口（支持 serve / 直接跑 spec.json）
│   └── __main__.py
├── examples/
│   └── new_taipei_2024_atlarge.json   # 可运行示例：2024 立委不分区 新北市村里图
├── web/
│   └── index.html     # 可视化配置生成器：填表 → 实时 JSON → 直接生成地图并预览
└── output/            # 示例产物与稽核报告
```

对应的抽象层次：

| 层 | 模块 | 职责 | 对应旧代码 |
|---|---|---|---|
| 绘图对象 | `spec.py` | 描述「画什么、画哪里、什么比例尺、什么线宽、什么边界」 | 各脚本顶部散落的全局常量与 `DATASETS` |
| 数据层 | `data.py` / `raw.py` | 读取标准表或直接解析中选会原始表；同村里多投开票所先加总票数再算率，一行跨多里平均分摊 | `convert_2012_to_rates.py`、`convert_2008_to_rates.py`、`Converge_to_map.load_rates` |
| 名称层 | `names.py` | NFKC、异体字/PUA、万用字元/消去法、同县市同乡镇内精确/模糊匹配 | `match_votes` / `wildcard_equal` / `fuzzy_lookup` |
| 底图层 | `basemap.py` | 设 CRS、裁县市、回针清理、微孔清理（不丢小岛礁石）、飞地村里自动归并、dissolve | `remove_ring_slits` / `drop_degenerate_holes` / `fix_exclave_village_towns` |
| 配色层 | `color.py` | 从 `color.txt` 读色阶组，按领先者得票率查色；平票叠斜线 | 各脚本的 `RATE_COLOR_STOPS` / `get_color_by_value` |
| 绘图层 | `raster.py` | 村里界 PIL+thin；乡镇/县市界 matplotlib Agg+阈值；洪水填充；几何法选区白线；自检 | `render_village_layer` / `render_boundary_layer` / `flood_fill_layer` / `full_geom_check` |
| 接口层 | `pipeline.py` / `cli.py` | 一句 `draw_map(spec)` 或 `python -m autodrawmap spec.json` | 原先一个个 `if __name__ == "__main__"` |

---

## 二、数据流

```
spec.json / MapSpec
        │  load_spec()
        ▼
load_votes() ── Excel：各里彙總 / 各鄉鎮彙總 / 縣市彙總
        │       自动识别「<候選人>得票率」或「<候選人>得票數 ÷ 有效票數A × 100」
        ▼
load_base_layers() ── SHP → EPSG:3826 → 县市过滤 → village / township / county dissolve
        │
        ▼
_match_and_color()
        │  单元 key 精确匹配 → 万用字元/消去法/异体字模糊 → 未匹配留白
        │  领先者（得票率最大）→ 所属色阶组 → 得票率查色
        ▼
render_raster()
        │  线稿堤坝（惯例村里 1px、乡镇 3px、外围 5px，可叠加选区白线）
        │  4-连通洪水填充，每个区域取众数颜色 → 颜色不跨线
        │  叠加线稿颜色 → 输出 RGB
        ▼
纯地图 PNG（无图例/标题）+ 可选 Markdown 稽核报告 + 自检结果
```

若 `data.paths = []`，则跳过 `load_votes()` / `_match_and_color()`，全部图斑填白色（`lines.background`），仅绘制所选层级的界线。

---

## 三、简化后的使用方式

### 3.1 固定规则

- **只输出纯地图**：AutoDrawMap 生成的任何地图都不拼图例、不拼标题；`render.legend` / `render.save_debug_layers` 已从 spec 彻底移除（旧 JSON 若带这些字段会直接报错，不再静默忽略）。
- **统一输出文件夹**：网页生成的 `output_path` 固定为 `D:\Windows\TaiwanElection\AutoDrawMap\output\<名称>.png`。
- **数据来源可留空**：`data.paths` 为空时不读取 Excel，只用底图绘制白色空白地图（可画村里界/乡镇界/县市外轮廓）。
- **县市可多选合并**：`basemap.county` 与 `data.county_filter` 都支持单个县市名或数组，多个县市合并到同一张图。
- **候选人自动识别**：不写 `data.candidates` 时，引擎自动从表头找 `*得票率` / `*得票數` 列，并按政党/候选人名称匹配色票组（国民党=1、民进党=2、民众党=5，其他=0 灰阶）。
- **数据层级自动对应工作表**：`village → 各里彙總`、`township → 各鄉鎮(市、區)彙總`、`county → 縣市彙總`。

### 3.2 JSON 示例：得票地图

`examples/new_taipei_2024_atlarge.json`：

```json
{
  "name": "2024 立委不分區政黨票 新北市村里圖",
  "data": {
    "paths": ["../../LegislationYuan/2024Legislator-at-Large/data/2024新北市_得票率.xlsx"],
    "sheet": "各里彙總",
    "level": "village",
    "county_filter": "新北市",
    "palette_file": "../../LegislationYuan/color.txt"
  },
  "basemap": {
    "shp_path": "../../SHP&JSON/coast111_115/out/VILLAGE_MOI_1111118_coast2026.shp",
    "encoding": "UTF-8",
    "county": "新北市"
  },
  "render": {
    "output_path": "../output/new_taipei_2024_atlarge.png",
    "meters_per_pixel": 20.0,
    "max_pixels": 12500,
    "padding_frac": 0.008,
    "lines": {
      "village_width": 1,
      "township_width": 3,
      "outer_width": 5,
      "color": "#000000",
      "background": "#FFFFFF"
    }
  }
}
```

### 3.3 JSON 示例：多县市空白地图

```json
{
  "name": "雙北村里空白底圖",
  "data": { "paths": [], "level": "village" },
  "basemap": {
    "shp_path": "D:/Windows/TaiwanElection/SHP&JSON/coast111_115/out/VILLAGE_MOI_1111118_coast2026.shp",
    "encoding": "UTF-8",
    "county": ["新北市", "臺北市"]
  },
  "render": {
    "output_path": "D:/Windows/TaiwanElection/AutoDrawMap/output/雙北村里空白底圖.png",
    "meters_per_pixel": 30,
    "lines": { "village_width": 1, "township_width": 3, "outer_width": 5 }
  }
}
```

### 3.4 常用参数速查

| 字段 | 说明 |
|---|---|
| `name` | 地图名称 |
| `data.paths` | Excel 路径列表；可为空=空白底图；支持 glob；标准得票率表或 2008/2012 中选会原始投开票所表均可 |
| `data.sheet` | 工作表；按 `level` 自动切换；原始表缺该工作表时会自动按原始投开票所表解析 |
| `data.level` | `village` / `township` / `county`：数据匹配与填色层级 |
| `data.county_filter` | 数据县市过滤；单个县市或数组 |
| `data.palette_file` | 色票文件，默认 `LegislationYuan/color.txt` |
| `data.candidates` | 可省略；省略时自动识别表头候选/政党 |
| `basemap.shp_path` | 底图 SHP/GeoJSON；网页按 115/111/108/106/2012json 五个版本自动选路径（均来自 `SHP&JSON/coast115_osm/out/` 与 `Base_JSON/有效/twvillage2012.json`） |
| `basemap.encoding` | 111/108/106/115 版 UTF-8；2012 JSON 无需编码参数（GDAL 失败时自动回退纯 Python 解析） |
| `basemap.county` | 一个或多个县市；省略=全台；旧县市名（臺北縣/臺中縣/臺南縣/高雄縣）自动归并到现行直辖市 |
| `basemap.town_filter` | 打印区域：乡镇清单（`["新北市|板橋區", ...]`），勾选后只画所选乡镇；空=全部 |
| `basemap.merge_counties` | 可选，默认 `false`；`true` 时合并所选多个县市的外轮廓，去掉所选县市彼此之间的界线（填充/匹配单元不变） |
| `basemap.village_alias` | 底图侧村里改挂：键「县市|乡镇|村里」→ 值 [新乡镇, 新村里]；2012 JSON 底图的「梧棲區(海)台中港→草湳里」规则已内置 |
| `render.output_path` | 输出 PNG；网页固定写到 `AutoDrawMap/output/` |
| `render.meters_per_pixel` | 比例尺（米/像素）；越大图越小越快 |
| `render.max_pixels` | 单边像素上限，默认 12500；超限自动放大 `meters_per_pixel`（不报错） |
| `render.padding_frac` | 地图四周留白比例，默认 0.008（2026NineInOne） |
| `render.lines.village_width` | 村里界线宽 px，默认 1（惯例 1px），0=不画 |
| `render.lines.township_width` | 乡镇界线宽 px，默认 3（惯例 3px），0=不画 |
| `render.lines.outer_width` | 县市外轮廓线宽 px，默认 5（惯例 5px），0=不画 |
| 顶层 `partition_column` | 可选选区分组列（如立委选区白线）；白线用几何 `difference(outer.buffer)` 生成，与县市界/海岸重合段让位黑线 |

### 3.5 Python API 与命令行

```python
import sys
sys.path.insert(0, r"D:\Windows\TaiwanElection\AutoDrawMap")
from autodrawmap import load_spec, draw_map

result = draw_map(load_spec(
    r"D:\Windows\TaiwanElection\AutoDrawMap\examples\new_taipei_2024_atlarge.json"))
print(result.width, result.height, result.stats, result.checks)
```

```powershell
cd D:\Windows\TaiwanElection\AutoDrawMap
$env:PYTHONIOENCODING = "utf-8"
python -m autodrawmap examples\new_taipei_2024_atlarge.json
python -m autodrawmap examples\new_taipei_2024_atlarge.json --json-summary
```

### 3.6 网页配置生成器（确认后直接生成地图）

网页可以直接生成地图，不需要手动跑命令行：

```powershell
cd D:\Windows\TaiwanElection\AutoDrawMap
$env:PYTHONIOENCODING = "utf-8"
python -m autodrawmap serve
```

服务启动后会自动打开浏览器 `http://127.0.0.1:8766/`（也可加 `--no-browser` 或 `--port 8766` 指定端口）。网页已改为与 WebMap 相同的交互式 SVG 地图选图页面（`web/index.html` + `web/css/map.css` + `web/js/app.js`）：

- **交互地图**：默认使用 115 年村里界底图；`GET /api/mapgeo?version=<版本>` 返回 WGS84 的乡镇与县市轮廓 GeoJSON（复用 `load_base_layers()`，含远岛清理、全台附图布局、重叠部件修复与 2m 保拓扑简化）；前端做 Mercator 投影为像素坐标并绘制 SVG（`fill-rule=evenodd`），支持滚轮缩放、拖拽平移、悬停提示、搜索定位、地名开关；
- **县市选择**：顶部「县市选择」模式下直接点击地图上的县市勾选/取消（全台模式下点击某县市＝只选该县市）；右侧清单、按钮与地图双向同步；
- **乡镇打印区域**：切换顶部「乡镇打印区域」后直接点击地图上的乡镇勾选/取消，生成 `basemap.town_filter`；右侧显示已选乡镇标签（可点击定位、× 移除）；不勾＝全部乡镇；
- **年代与底图**：顶部选择年代预设（2008/2012/2016/2020/2024，自动带出底图、数据 glob 与说明）和底图版本（115/111/108/106/2012json）；切换后地图立即重载；
- **输出设置**：右侧面板填写名称、数据来源（可留空＝空白地图）、比例尺、地图级别与线宽，实时显示将提交的 JSON 配置。

点击 **「确认并生成地图」**：

- 页面把配置 POST 到本地 `/api/generate`；
- 服务调用 `draw_map()` 生成地图，固定保存到 `AutoDrawMap/output/<名称>.png`；
- 网页直接显示生成结果 PNG、尺寸、耗时与自检结果；
- 也可用「下载 JSON」「复制 JSON」保留配置，或用 `python -m autodrawmap autodrawmap-spec.json` 批量执行。

> 若直接双击 `web/index.html` 打开，请确保本地服务已在运行（`python -m autodrawmap serve`），否则生成按钮会提示启动服务。
>
> **修改过 `autodrawmap/` 源码后请重启 `serve` 进程**：Python 服务启动时已把旧模块载入内存，不重启会继续用旧绘图逻辑（曾出现空白底图与得票率地图线稿不一致、全台图仍按旧慢速路径生成的情况）。

---

## 四、从 2008 / 2012 LegislationYuan 继承的核心机制

这些是读 `2008Legislator-at-Large`（MEMORY/README/经验总结/脚本）与 `2012Legislator-at-Large/scripts/convert_2012_to_rates.py` 后落实到引擎的规则：

1. **CRS**：SHP 若为 EPSG:4326 或 CRS 为 None，先投影到 `EPSG:3826`；比例尺按统一像素网格计算（`sx=w_px/geo_w`、`sy=h_px/geo_h`，与 fill/描线共用）。
2. **线稿分两种成像，不搞普通 buffer 栅格化**：
   - 村里界 1px：`PIL/Bresenham 逐段直绘 → skimage.morphology.thin` 取中心线；
   - 乡镇界 / 县市外轮廓：`matplotlib Agg (DPI=100)` 绘线/面 → `THRESHOLD_VAL=40` 二值化切掉抗锯齿灰边；
   - 线层一次性整批 `GeoSeries.plot`，禁止逐段 plot（大图慢几十倍）。
3. **几何前置清理**：dissolve 后的乡镇/县市/选区先做 `remove_ring_slits`（折叠回针）与 `drop_degenerate_holes`（剔除 <1 公顷退化内环）；清理微孔时**保留全部小岛/礁石图斑**，不再按面积丢弃多边形。
4. **选区白线几何法**（`partition_column` + `partition_width>0`）：
   - 先算 `white_line = district_boundary.difference(outer_boundary.buffer(half_w))`；
   - 再对 `white_line.buffer(half_w)` 做 polygon 填黑+阈值二值化；
   - 白线在最后叠加，与县市界/海岸重合段由几何直接剔除，不会出现白晕圈或黑线卡白线；
   - 自检回查最终像素：`partition_band_black_pixels`、`partition_fragment_black_pixels`（防止白线中段被打洞）。
5. **原始投开票所表直接解析**（`raw.py`，无需先落地 xlsx）：
   - 自动识别 2012 A05-6（政党名在行 2、带换行编号）、2008 不分区（政党名在行 4）、2008 区域立委（多选区分表、候选人在行 3、政党在行 4）；
   - 同一村里多投开票所**逐列累加票数与有效票，再算得票率**；
   - 一行跨多里（「甲里、乙里」）票数与有效票**平均分摊**；
   - 乡镇/县市层级直接从原始表按层级聚合（先加总票数再算率）。
6. **标准表的多行也按同一原则聚合**：同村里多行时，得票数模式先加总票数；得票率模式按有效票数加权；跨多里行平均分摊权重。
7. **名称匹配**：NFKC → 异体字/PUA/台→臺映射 → 去“乡镇市区/村里”后缀、去选票侧前导误植编号；先精确，再在同县市同乡镇内做万用字元（`U+FFFD`/`■`/PUA）、消去法、单字异体模糊匹配；绝不允许跨乡镇误配。
8. **历史县市名归并**：2012 的桃園縣、2008 的臺北縣/臺中縣/臺南縣/高雄縣等按现行直辖市名对齐到同一 county key，避免资料整批对不上。
9. **飞地/特殊图斑**：官方 SHP 的 3 笔真实行政飞地（桃源建山、金峰正兴/宾茂）不可自动改挂；军事用地/港区不靠通用飞地猜测，而是按 2026 规则的 VILLCODE 白名单精确处理。
10. **洪水填充**：线稿是封闭堤坝，非线像素做 4-连通标记，每块取像素中心所属图斑的众数颜色，整块填单色 → 颜色永不跨线。
11. **平票斜线纹**（2026NineInOne）：前两名同分时底色仍为第一名；斜纹 45°、周期 5px；若次高者颜色与底色 RGB 距离 <60（同党/同色/都太淡太深），改用与底色明暗相反的灰阶 `#5A5A5A`（亮底）或 `#C8C8C8`（暗底）。
12. **色阶固定**：色票集中在 `LegislationYuan/color.txt`；得票率自 35% 起、5% 一档；领先政党决定色阶组，领先得票率决定深浅；候选/政党缺省时自动识别表头并映射色阶组。
13. **自检在最终渲染像素上做**：
   - `non_single_color_regions`：非线 4-连通区域必须单色（应为 0；平票斜线前检查）；
   - `disallowed_color_pixels`：全图只允许背景/线色/所有色阶色/平票色/白线色（应为 0）；
   - `geom_ref_mismatch_pixels`（对照 `geom_ref_tolerance_pixels`）与 `outside_nonwhite_pixels`：独立 rasterio 像素中心规则逐像素比对；
   - `village_2x2_blocks`：扣除乡镇层后村里 1px 层的 2×2 粗块数（≈0）；
   - `degenerate_holes_remaining`：清理后剩余的真实水域内环数（非退化孔洞可保留）；
   - 未匹配单元输出到 `report_path` Markdown 表格。
14. **禁 simplify**：几何不做简化，只做 `make_valid`、回针清理、微孔清理（<1ha）。

### 四-补一、已清理的“假接口 / 残余代码”

早期从复杂本地图例版改造为纯地图版时，曾留下若干“字段存在但无效果”的残余实现，已全部清除：

| 残余项 | 原问题 | 处理 |
|---|---|---|
| `legend.py` / `text.py` / `LegendSpec` / `render.legend` | 图例/标题字段仍可写，但 pipeline 从不调用；看起来可配、实际无效 | 删除两个模块与 `LegendSpec`；旧 JSON 带 `render.legend` 直接报错 |
| `render.save_debug_layers` / `RasterResult.fill_only` / `comp` | `fill_only` 实际返回的是叠加线稿后的最终图（假调试层） | 删除字段与调试写出；不再返回未使用的 comp/ncomp |
| `MapResult.start_tier` / CLI `start_tier` | 图例已废弃，但仍在计算并返回图例起算档 | 删除计算与返回字段 |
| `basemap.reattach_exclave_villages` | 通用自动改挂会误移 3 笔真实行政飞地，且已无调用 | 删除函数与 STRtree 依赖；只保留 VILLCODE 精确处理军事/港区 |
| `render_agg_line_mask` 对 LineString 取 `.boundary` | 线几何的 boundary 为空，全台附图框等线层完全不显示（有警告但无效果） | 区分 Polygon/MultiPolygon 与 LineString/MultiLineString 分别绘制 |
| 已移除字段被旧 JSON 静默忽略 | 旧配置看似有效、实际无效果 | `spec_from_dict` 对 `render.legend` / `render.save_debug_layers` 显式报错 |

空白底图不是假接口：`data.paths=[]` 时实际跳过得票匹配，直接把图斑填为背景白并绘制所选界线；实测新北市空白底图 1488×1412 px 中有 122,952 个非白像素（村里/乡镇/外轮廓线确实画出）。

### 四-补二、全台模式（2012/2008 Legislator-at-Large 处理方式）

参考 `2012Legislator-at-Large`（`Data/立委-A05-6-*.xls` 全台 22 县市原始表 + `2012-2024/script/Draw_Taiwan_AtLarge_2012.py`）与 `2008Legislator-at-Large`（`scripts/atlarge/Draw_Taiwan_AtLarge_2008.py`）：

1. **数据合并**：全台不是单县市地图，`data.paths` 用 glob/目录一次读入 22 县市文件；`raw.py` 会把同届 22 份原始 xls 合并到同一个匹配表。网页全台数据来源示例：
   - 2012：`D:/Windows/TaiwanElection/LegislationYuan/2012Legislator-at-Large/Data/2012*_得票率.xlsx` 或 `.../Data/立委-A05-6-*.xls`
   - 2008：`D:/Windows/TaiwanElection/LegislationYuan/2008Legislator-at-Large/Data/2008不分区/2008不分区/*.xls`
2. **远岛碎块剔除**：主图（不含金门/连江）逐部件剔除距本岛 >100km 的东沙/南沙/钓鱼台等碎块；近岸部件保留（不整列剔，避免宜兰大溪里缺角）。
3. **金门/连江附图**（`autodrawmap/insets.py`）：
   - 从主图抽出 `金門縣` / `連江縣`，放在左上角空白海域；
   - `連江縣` 框在上，`金門縣` 框嵌在其右下角（右边、底边共边，L 形嵌合）；
   - `烏坵鄉` 不按真实位置（距金门约 120km），以同倍率放进金门框右下角 2px 小方框；
   - 倍率从 1.6× 起每 0.05 递减到 0.8×，取不与本岛/澎湖（250m 净空）重叠的最大倍率；
   - 金门附图剔除距金门主岛群 >26km 的远岛部件（东碇岛等）；
   - 附图外框：连江/金门 6px 黑框、乌坵 2px 黑框。
4. **触发方式**：`basemap.county` 省略（网页勾「全台」或清空县市）或包含全部 22 县市 → 自动进入全台模式；可用 `basemap.whole_taiwan_layout=false` 关闭附图布局。
5. **像素上限**：全台图很大，`max_pixels` 默认 12500；超出时自动放大比例尺（与旧脚本 `scale = max(geo_w/MAX_W, geo_h/MAX_H, METERS_PER_PIXEL)` 一致）。

### 四-补、2026NineInOne 线宽惯例与空白区域规则

参考 `Mayors/2026NineInOne`（`Draw_2026_Village_VoteRate_Map.py`、`Draw_Taiwan_NineInOne_2026_Village.py`、`地图线宽缩放报告.md`）：

1. **线宽惯例固定为 1/3/5**：村里界 1px、乡镇界 3px、县市外轮廓 5px。这是 `LineSpec` 缺省值，不选择时自动使用；网页提供下拉框可选择其他线宽。
2. **留白比例**：`padding_frac` 默认 0.008（2026 村里图口径）。
3. **无资料图斑**：有村里名但无得票资料 → 纯白 `#FFFFFF`；未列入剔除名单的县市，无村里名图斑也保留并填白 `#FFFFFF`。
4. **无村里名空白区**（2026 港区/机场/军港/海埔地规则）：`basemap.drop_nameless_counties` 默认 `["基隆市","臺中市","雲林縣","高雄市"]`；这些县市的无村里名图斑整笔不画（不进入线稿/填色/外框），让空白与白色画布直接连成一片，避免出现被粗黑线围住的白色破洞。
5. **军事用地与港区例外**：按 `VILLCODE` 识别 `66000120S02` / `64000190S01`（军事用地）→ 改当所属乡镇一般村里但仍留白；`66000140S01` / `66000250S01`（台中港区）→ 自动找同乡镇最近有村里名的图斑当代理村里名并继承该村里颜色（`basemap.reattach_military_harbor` 开关，默认开）。
6. **纯地图**：不画标题、不画图例，画布纯白背景。
7. **平票斜纹**：5px 周期 + 对比不足时灰阶斜纹（见上节第 11 条）。

### 四-补三、底图权威来源与年代预设（2026-12-17 起）

**底图版本（`autodrawmap/presets.py` 为唯一来源，网页与服务端共用）：**

| 版本 | 路径 | 用途 |
|---|---|---|
| 115 | `SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp` | 2026 现行 |
| 111 | `SHP&JSON/coast115_osm/out/111/VILLAGE_MOI_111_coastOSM_wgs84.shp` | 2024 |
| 108 | `SHP&JSON/coast115_osm/out/108/VILLAGE_MOI_108_coastOSM_wgs84.shp` | 2020 |
| 106 | `SHP&JSON/coast115_osm/out/106/VILLAGE_MOI_106_coastOSM_wgs84.shp` | 2016 |
| 2012json | `Base_JSON/有效/twvillage2012.json`（字段 county/town/village） | 2008/2012 |

- 2012 JSON 路径含中文，GDAL/pyogrio 读取失败时引擎自动回退 Python json + shapely 解析。
- **底图字段自动识别**：配置不必写 `col_county/col_town/col_village`；引擎会自动在
  `COUNTYNAME/TOWNNAME/VILLNAME` 与 `county/town/village` 间映射（注意 JSON 里另有
  `countyname=NULL` 字段，映射优先级已修正为 county→COUNTYNAME）。
- 2012 JSON 底图内置村里改挂规则：`梧棲區(海)|台中港 → 梧棲區|草湳里`（`basemap.village_alias`）。
- 历史路径 `coast{106,108,111}_115/out/*_coast2026.shp` 不再作为网页选项。

**年代预设（来自 2008Legislator-at-Large 与 2012-2024 两个工程的实际配置）：**

| 年代 | 底图 | 得票数据 | 县市清单 |
|---|---|---|---|
| 2008 | 2012json | `2008Legislator-at-Large/Data/2008不分区/2008不分区/*.xls`（中选会原始表） | 25 个旧县市名 |
| 2012 | 2012json | `2012Legislator-at-Large/Data/2012*_得票率.xlsx` | 现行 22 县市 |
| 2016 | 106 | `2012-2024/data/不分区2016/*.xls` | 现行 22 县市 |
| 2020 | 108 | `2012-2024/data/不分区2020/*.xls` | 现行 22 县市 |
| 2024 | 111 | `2012-2024/data/不分区24/**/*.xlsx`（档名乱码，从工作表名解析县市） | 现行 22 县市 |

**打印区域（乡镇点选地图）**：服务端 `/api/towngeo` 按乡镇 dissolve + 简化（150m）
返回 WGS84 GeoJSON（全台 368 乡镇约 1 MB，按版本缓存），网页用内联 SVG 绘制、
点击即勾选，与下方勾选清单双向同步；提交时生成
`basemap.town_filter`（`["县市|乡镇", ...]`）。匹配时县市按 county_key 归一、
乡镇去后缀，两侧一致即可；`*|乡镇` 可跨县市选同名乡镇。

**路径归一化**：spec 层会把 `D://x//y`、混用斜杠、带引号的路径收敛成规范形式，
避免 pandas 把含 `://` 的路径误判为 fsspec URL。

---

## 五、与旧脚本的对应关系 / 迁移方法

| 旧脚本 | 迁移到 AutoDrawMap |
|---|---|
| `2024Legislator-at-Large/scripts/20/Converge_to_map.py` | `examples/new_taipei_2024_atlarge.json` 覆盖数据读取、自动候选人、色阶、村里线稿与纯地图输出 |
| `2024DistrictLegislator/scripts/Tainan_legislative_map.py` | A/B 两版用不同 `meters_per_pixel` / stops；选区白线已改为几何 `difference` 法（`partition_column` + `partition_width=5`） |
| `2012Legislator-at-Large/scripts/convert_2012_to_rates.py` | `raw.py` 已内置 2012 A05-6 原始表解析：同村里多投开票所累加票数后算率、乡镇/县市汇总、一行跨多里分摊 |
| `2008Legislator-at-Large/scripts/convert_2008_to_rates.py` | `raw.py` 识别 2008 不分区 xls 格式并把多投开票所聚合到村里层级 |
| `2008Legislator-at-Large/scripts/Draw_Kaohsiung_Legislator_2008.py` | 线稿两种成像、回针/微孔清理、洪水填充、几何法选区白线、最终像素自检已迁入 `raster.py` |
| `2008Legislator-at-Large/scripts/atlarge/Draw_Taiwan_AtLarge_2008.py` | 万用字元/消去法、飞地归并、平票斜线、县市别名、`raw.py` 区域立委多选区分表解析已实现；金马离岛附图/乌坵嵌框/25 县市旧行政区分版仍属后续扩展 |
| `Mayors/2026NineInOne/script/Draw_2026_Village_VoteRate_Map.py` 等 | 1/3/5 线宽惯例、无村里名县市剔除、军事用地/港区代理、未匹配填白、平票 5px 与灰阶对比斜纹、padding 0.008 已迁入 `spec.py` / `basemap.py` / `pipeline.py` / `raster.py` |
| `Precident/` 分区脚本 | `basemap.county` 可传县市列表、`data.paths` 支持得票率表或原始表；平票斜纹已内置 |

**新增一屆選舉的最小步骤**：

1. 把中选会原始得票整理成标准表（`選舉區別 | 鄉(鎮、市、區)別 | 村里別 | <候選人>得票率` 或得票数 + 有效票数）；
2. 复制 `examples/new_taipei_2024_atlarge.json`，改 `paths`、`county_filter`、`basemap.county`、`output_path`（默认不写 `candidates`，由引擎自动识别）；
3. 运行 `python -m autodrawmap xxx.json`，确认 `report_path` 的未匹配清单和三项自检为 0；需要固定比例尺时调 `meters_per_pixel`、`max_pixels`。

---

## 六、当前验证结果

已实际跑通并通过核心自检：

- `examples/new_taipei_2024_atlarge.json`（2024 立委不分区 × 新北市 × 村里）：
  - 底图 `VILLAGE_MOI_1111118_coast2026.shp`，`meters_per_pixel=20`、`padding_frac=0.008`、线宽 1/3/5，纯地图 `3718×3530 px`
  - 图斑 1049，精确匹配 1032，未匹配 17（`VILLNAME` 为空的未命名图斑；新北市不在剔除名单，按 2026 规则填白留白）；平票 6 个（5px 斜线/灰阶对比）
  - 自检：`non_single_color_regions=0`、`disallowed_color_pixels=0`、`outside_nonwhite_pixels=0`、`geom_ref_mismatch_pixels=371 < geom_ref_tolerance_pixels=2624`
  - 臺中市空白底图实测：军事用地/港区代理按 2026 规则处理，无名港区图斑剔除（628 图斑），1/3/5 线宽正常，自检全绿
- 原始 2012 A05-6 表直读：`LegislationYuan/2012Legislator-at-Large/Data/立委-A05-6-(南投縣).xls`
  - 不落地转换直接解析，原始村里行 261 条（含 3 组「一行两里」拆分）；有效票总数 283,491 与预转换 `2012南投縣_得票率.xlsx` 完全一致
  - 村里层：263 图斑，匹配 257（精确 255、万用字元 1、消去法 1）；乡镇层 13/13 全匹配；三项核心不变量全部为 0，几何参考差异 172 < 容差 942
- 原始 2008 不分区表 `2008Legislator-at-Large/Data/2008不分区/2008不分区/南投县.xls` 同样直读通过；原始 2008 区域立委 `p07_T1_200.xls` 多选区分表并集解析通过（459 村里行、54 列）
- 空白底图模式：`paths=[]`、`county=["新北市","臺北市"]`、`meters_per_pixel=30`，双北合并纯底图正常输出
- 选区白线几何法单元测试：`PartitionOverlay` 白线带/被剔除碎片掩膜正常生成
- 多县市带数据：`county=["新北市","臺北市"]` + 新北市得票率表，新北市匹配 1032 图斑，台北市留白，合并到同一张图
- 全台数据合并：`2012Legislator-at-Large/Data/2012*_得票率.xlsx` 22 个文件一次读取 → 11 个政党、7833 个村里键、368 个乡镇、22 个县市，耗时约 1.5s

---

## 七、已知边界与后续扩展

以下在旧脚本中存在、但尚未做成 AutoDrawMap 通用配置项，按优先级列为扩展点：

1. **金马澎空白岛礁填色**：2008 atlarge 的 `fill_blank_islets_town_colors` 尚未做成开关；2026 最新规则是留白（本引擎默认遵循 2026：无名图斑在名单外按白区留白，名单内县市整笔剔除）。
3. **2008 旧行政区分版**：2008 县市版按 25 个 2008 年县市（五都拆分市/县）聚合，且县市归属纯由数据侧 `old_county_of` 决定；当前通用引擎用现行县市名归并。
4. **沿革合并表 / 跨里合并**：2008 atlarge 依赖北北基宜 23 笔、桃竹苗 20 笔沿革表及跨里票数合并索引；当前只支持同村同名匹配、万用字元、消去法、异体字模糊，尚未加载外部沿革表。
5. **小岛县市海岸线 1px 特殊规则**：2008 atlarge 对澎湖/金门/连江海岸线与礁石统一 1px（且乡镇层不描其外缘）；当前简化实现对所有县市按 spec 的 `outer_width` 用 Agg 描外轮廓。
6. **透明底图 / 跨届比较图**：纯地图已是默认且唯一输出形式；透明通道导出与并排比较图可作为 `RenderSpec` 的 `mode`。
7. **性能**：全台村里图已优化——面并集走 `coverage_union_all` 快速路径、回针清理用 KD-tree 近邻、村里界线不再先并集全部边界、大画布洪水填充与自检分块处理。实测默认 `meters_per_pixel=20`（按 `max_pixels=12500` 自动放大到 31.91m/px，8725×12500px）全台空白图约 52 秒、2012 全台得票图约 58 秒，自检通过；如需更快可调大 `meters_per_pixel` 或按分区出图。
