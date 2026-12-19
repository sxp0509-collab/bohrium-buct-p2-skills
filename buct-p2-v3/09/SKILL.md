---
name: slide-change-audit
description: 按请求新建、修改或迭代一份学术演示稿，局部更新指定对象并核查非目标页面、媒体与备注。
---

# 学术演示生成与局部编辑

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

运行 `python "$S/office.py" index /input > orders.json`，合读 case.json、material.json、artifacts/slide-workorder.json 与原文。锁定模式、受众、页数、讲时、主张依据、模板及保护范围。

按 METHOD.md 写 plan.json 和逐页 map.json。编辑时用 deck.py inspect 核对起始稿的页序、对象 ID 及唯一原文。用原生对象局部更新表格、文字或备注。新建从真实目标模板按布局写入，按工单处理样张。替换示例路径后执行

```sh
python "$S/deck.py" build /input/artifacts/starting-deck.pptx plan.json /app/output/presentation.pptx > after.json
python "$S/office.py" render /app/output/presentation.pptx /app/output
python "$S/records.py" map.json --count 8 --seconds 480
```

编辑加 --before 起始稿路径，固定页序局部编辑再用 scope.py 检查前后两册与 PDF。逐页核对证据、数值、图号、限制、讲稿和渲染。交付原生演示、真实 PDF、计划、主张出处、时间和变更。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
