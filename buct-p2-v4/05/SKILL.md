---
name: series-asset-map
description: 对照指定素材和样式统一已有科研系列图、增补图或替换图，保持对象含义与连接关系并核实渲染结果。
---

# 系列图素材与风格统一

读 /input/case.json、task.md、实际图稿与环境资源。下列命令在同一 shell 执行，路径以工单为准。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
F=/input/inputs/series
python "$S/caseio.py" probe
python "$S/sync.py" "$F" > inventory.json
```

1. 对照 style.json、可用的 assets_map.json 和 terms.csv，逐图锁定对象数量、方向、连线、图例与原文。把每个实例绑定到授权素材，先核对一幅再复用。
2. 按任务调用可用生图模型，传原图、参考样式、指定素材和编辑掩膜。只处理获准区域，恢复掩膜外原图。记录实际调用与未执行项。保留已确认的同源图标。
3. 按 [METHOD.md](METHOD.md) 写 plan.json，执行 `python "$S/compose.py" "$F" plan.json work`。运行 `python "$S/inspect_series.py" "$F" work proofs`，用预览核对实例是否可见、用色、字形、箭头和遮挡。无渲染库时可加 --scale 0 做结构复核，再交由实际渲染器逐图检查。

在 /app/output 交付全部指定图稿、可复用素材映射、样式和要求的预览。按 output_contract 写 fields.json，运行 `python "$S/caseio.py" finish --fields fields.json`，再用 check 加必交文件名复查。注明未决项和实际限制。
