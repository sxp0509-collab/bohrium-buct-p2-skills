---
name: series-asset-map
description: 在科学系列图新增、替换和统一风格时调用可用生图模型，按指定素材绑定对象并核对拓扑，交付可复用配置。
---

# 统一系列图素材

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

逐图读取 style.json、可用的 assets_map.json、terms.csv 和源文件。锁定节点数、实例、方向、图例、箭头端点与不可改文字。

1. 用 `python "/skills/weekly-skill/sync.py" /input/inputs/series > inventory.json` 识别文本、图层 ID 与画布。按对象角色绑定指定素材，先确认一幅再推广到整组。调用可用生图模型，传入原件、素材、参考样式和允许编辑的掩膜。只合成允许变化的局部，复用同一批准素材，保留掩膜外原图。记录实际工具和参数。
2. 把确认的样式和目标写成 patch.json，执行 `python "/skills/weekly-skill/sync.py" /input/inputs/series --apply patch.json --out unified`。保留已有 SVG 几何与箭头关系。新建简单图用 series.py。复杂曲线和位图另保留原始结构。
3. 用 preview.py 或实际渲染器逐幅看字形、遮挡、箭头与素材数量。交付全套图、要求的可编辑稿与预览、可复用样式及映射。模型不可用时说明替代方法和未完成项。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
