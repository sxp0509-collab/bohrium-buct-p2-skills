---
name: series-asset-map
description: 在科学系列图新增、替换和统一风格时调用可用生图模型，按指定素材绑定对象并核对拓扑，交付可复用配置。
---

# 统一系列图素材

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

读取系列原稿、参考图、style.json、可用的 assets_map.json 和 terms.csv。逐图列出对象含义、计数、连线方向、固定文字与允许修改区。

1. 执行 `python "$S/sync.py" /input/inputs/series > inventory.json`。先绑定指定素材。按工单调用可用生图模型，传原件、参考、指定素材和局部掩膜。先验证一幅，重复对象复用同一已批准素材，恢复掩膜外原图。记录实际工具与参数。
2. 仅改原样式、图像槽和文字用 sync.py。跨图放置可编辑 SVG 图标时按 METHOD.md 编写 plan.json，运行 `python "$S/compose.py" /input/inputs/series plan.json work`。指定数量与位置，逐图核实结果。简单直连图另用 series.py。
3. 用实际渲染器检查全部图稿，核对箭头端点、节点数、图例、文字、遮挡与色彩。交付系列图、素材、映射、样式配置及要求的预览。模型不可用时如实说明替代处理与剩余缺口。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
