---
name: slide-change-audit
description: 按请求新建、修改或迭代一份学术演示稿，局部更新指定对象并核查非目标页面、媒体与备注。
---

# 学术演示生成与局部编辑

先读 /input/task.md、case.json、material.json 和 artifacts/slide-workorder.json，核对资源、交付字段、受众、页数、讲时和锁定项。在同一 shell 执行

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/office.py" index /input > orders.json

先把研究问题、方法、证据、限制排成一页一项的讲述顺序。用 deck.py inspect 查模板和起始稿。新建时复用真实布局，用原生表格和图表承载数据。编辑时按页和对象 ID 指定原值、授权范围及备注，用 scope.json 检查越界改动。

按 [METHOD.md](METHOD.md) 编写 job.json，替换示例路径及数据。运行

    python "$S/present.py" run job.json

缺 LibreOffice 时分两步执行 build 和 check，中间由平台从实际成品导出 PDF。逐页核对数值、图号、来源、讲稿和渲染，修复 errors 并查清 review。按原 output_contract 将实测结果写入 fields.json，保留限制及例外。执行

    python "$S/caseio.py" finish presentation.pptx presentation.pdf plan.json claim-source.json time.json changes.json checks.json binding.json --fields fields.json
    python "$S/caseio.py" check

在 /app/output 核对 result.json 和必交文件。工具缺失时保留有效产物，按实际情况注明未完成项。
