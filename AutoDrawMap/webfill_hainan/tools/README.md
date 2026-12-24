# tools 目录说明

可复用工具，均在项目根目录 `D:\Windows\TaiwanElection\AutoDrawMap\webfill_hainan` 下执行。

## hand_boundary_tools.py

从边界编辑器导出的 `boundaries-*.shp` 中识别新增手绘线并切分乡镇图斑的工具函数：

- `load_new_hand_lines(shp_pattern, town_geoms, town_counties, coincide_ratio=0.5)`
  → `[(county, LineString), ...]`，按「与现有乡镇边界重合比例 < 0.5」识别新线并归属县市；SHP 缺少 `.shx` 时自动复制到临时目录恢复 SHX，不改原文件。
- `split_polygon_by_lines(poly, lines)`
  → 用线迭代切分多边形，返回按面积降序的 `Polygon` 列表。
- `direction_names(pieces, ns_pair=True)`
  → 两块按质心纬度返回「北 / 南」；三块及以上按八方位命名并自动去重。

## verify_mapdata.js

校验当前生成的 `data/mapdata.js` 与 `data/label_layouts.js`：

```powershell
node tools\verify_mapdata.js                      # 总数检查 + 拆分乡镇标签检查
node tools\verify_mapdata.js 瓊山縣 三亞市 儋縣    # 额外打印指定县市的全部选区构成
```

检查项：乡镇/选区/标签数量一致、每个乡镇有标签布局、选区引用的乡镇存在、乡镇未被多个选区重复引用、每个乡镇至少属于一个选区、pixel.townKeys 与 towns 一致。

## 原始 326 乡镇 JS 基线

`data/mapdata_326.js` 是手绘界线切分前的完整 `MAPDATA` 快照（326 乡镇 / 65 选区），结构与 `data/mapdata.js` 相同，仅作备份，不被页面加载。