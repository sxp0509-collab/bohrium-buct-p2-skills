---
name: master-layout-fit
description: 将科研演示初稿按真实目标母版和布局迁移到指定模板，保留内容和讲稿，检查整册继承与渲染。
---

# 演示模板适配

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

用 `python "$S/office.py" index /input > orders.json` 确认工单和原件。用 deck.py inspect 读取目标模板与起始稿。逐页对齐主张、证据、图号、讲稿和目标母版、布局、占位符。按角色与内容容量匹配，不能仅看同名布局。

按 METHOD.md 写 move.json 和逐页 map.json。迁移已有文字、备注及未裁图片时执行

```sh
python "$S/migrate.py" /input/artifacts/starting-deck.pptx /input/artifacts/target-template.pptx move.json /app/output/presentation.pptx > migration.json
```

逐项处理 review，补建遗漏的原生表格、图表和公式。需要重写或新建时用 deck.py build。保留原图比例、单位、图注、科学限定词和页脚，溢出优先换布局。用 office.py render 导出真实 PDF，执行 `python "$S/records.py" map.json --template /input/artifacts/target-template.pptx --count 8 --seconds 480`。按实际页数和时长替换参数。逐页检查继承、字体和渲染，交付可编辑稿、PDF、证据表、讲稿及偏差记录。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
