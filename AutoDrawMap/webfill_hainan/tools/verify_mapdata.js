// 可复用校验脚本：检查 webfill_hainan 生成的 mapdata.js / label_layouts.js 是否一致。
// 用法（在项目目录下）：
//   node tools/verify_mapdata.js                 # 打印总数，并抽查拆分乡镇与 3 个调整过的县市
//   node tools/verify_mapdata.js 瓊山縣 三亞市 儋縣  # 打印指定县市的全部选区构成
// 退出码 0 = 通过；1 = 发现缺失/不一致。
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const root = path.resolve(__dirname, "..");
const ctx = { window: {} };
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(root, "data/mapdata.js"), "utf8"), ctx);
vm.runInContext(fs.readFileSync(path.join(root, "data/label_layouts.js"), "utf8"), ctx);
const M = ctx.MAPDATA || {};
const LL = ctx.LABEL_LAYOUTS || {};

let errors = [];
const towns = M.towns || [];
const cities = M.cities || [];
const cs = M.constituencies || [];
const pix = M.pixel || {};

if (!towns.length) errors.push("mapdata.towns 为空");
if (!cs.length) errors.push("mapdata.constituencies 为空");
if (pix.townKeys && pix.townKeys.length !== towns.length) errors.push(`pixel.townKeys(${pix.townKeys.length}) != towns(${towns.length})`);
if (pix.districtKeys && pix.districtKeys.length !== cs.length) errors.push(`pixel.districtKeys(${pix.districtKeys.length}) != constituencies(${cs.length})`);

const pKeySet = new Set((pix.townKeys || []));
const townKeySet = new Set();
for (const f of towns) {
  const p = f.properties || {};
  if (!p.key || !p.town || !p.county) errors.push("乡镇要素缺少 key/town/county");
  if (townKeySet.has(p.key)) errors.push("重复乡镇 key: " + p.key);
  townKeySet.add(p.key);
  if (!(LL.town || {})[p.key]) errors.push("缺少乡镇标签布局: " + p.key);
  if (pix.townKeys && !pKeySet.has(p.key)) errors.push("pixel.townKeys 缺少: " + p.key);
}
const townNameSet = new Set(towns.map(f => f.properties.town));
const allMembers = [];
for (const f of cs) {
  const p = f.properties || {};
  if (!(LL.district || {})[p.key]) errors.push("缺少选区标签布局: " + p.key);
  if (!f.geometry || !f.geometry.coordinates || !f.geometry.coordinates.length) errors.push("选区几何为空: " + p.key);
  for (const t of (p.towns || [])) {
    if (!townNameSet.has(t)) errors.push(`选区 ${p.key} 引用了不存在的乡镇 ${t}`);
    allMembers.push(p.county + "|" + t);
  }
}
const dupMembers = allMembers.filter((k, i) => allMembers.indexOf(k) !== i);
if (dupMembers.length) errors.push("乡镇被多个选区重复引用: " + [...new Set(dupMembers)].join(", "));
const townMembers = new Set(allMembers);
for (const f of towns) {
  const p = f.properties;
  if (!townMembers.has(p.key)) errors.push("乡镇未被任何选区覆盖: " + p.key);
}
const countyCounts = {};
for (const c of cs) countyCounts[c.properties.county] = (countyCounts[c.properties.county] || 0) + 1;

console.log(`cities=${cities.length} towns=${towns.length} constituencies=${cs.length} districtLabels=${Object.keys(LL.district || {}).length}`);
console.log("per-county constituencies:", JSON.stringify(countyCounts));

const splitLike = towns.filter(f => /[東西南北]$/.test(f.properties.town));
console.log("方位命名乡镇:", splitLike.map(f => f.properties.key).join(" / "));
const zeros = splitLike.filter(f => !(LL.town || {})[f.properties.key]);
if (zeros.length) errors.push("拆分乡镇缺少标签布局: " + zeros.map(f => f.properties.key).join(", "));

const want = process.argv.slice(2);
const showCounties = want.length ? want : [];
for (const cty of showCounties) {
  const list = cs.filter(c => c.properties.county === cty).sort((a, b) => a.properties.seq - b.properties.seq);
  console.log(`\n【${cty}】${list.length} 个选区`);
  for (const c of list) console.log(`  ${c.properties.name}: ${(c.properties.towns || []).join("、")}`);
}

if (errors.length) {
  console.error("\nFAIL:");
  for (const e of errors) console.error("  - " + e);
  process.exit(1);
}
console.log("\nOK: 乡镇/选区/标签/像素底图键一致");