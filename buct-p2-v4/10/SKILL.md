---
name: master-layout-fit
description: 将科研演示初稿按真实目标母版和布局迁移到指定模板，保留内容和讲稿，检查整册继承与渲染。
---

# 学术演示模板与格式适配

先读 /input/task.md、case.json、material.json 和 artifacts/slide-workorder.json，核对资源、交付字段、受众、页数、讲时和锁定项。在同一 shell 执行

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/office.py" index /input > orders.json

用 deck.py inspect 分别查初稿与目标模板。按内容角色和容量匹配母版、版式和占位符。用 adapt 迁移文字、图片和讲稿，逐一处理未映射对象。保留原文的比较条件、误差与限制。标题超长先精简，图表等比放置。核对整册的继承、字体、主题色、页脚和引用。

按 [METHOD.md](METHOD.md) 编写 job.json，替换示例路径及数据。运行

    python "$S/present.py" run job.json

缺 LibreOffice 时分两步执行 build 和 check，中间由平台从实际成品导出 PDF。逐页核对数值、图号、来源、讲稿和渲染，修复 errors 并查清 review。按原 output_contract 将实测结果写入 fields.json，保留限制及例外。执行

    python "$S/caseio.py" finish presentation.pptx presentation.pdf plan.json claim-source.json time.json changes.json checks.json binding.json --fields fields.json
    python "$S/caseio.py" check

在 /app/output 核对 result.json 和必交文件。工具缺失时保留有效产物，按实际情况注明未完成项。
