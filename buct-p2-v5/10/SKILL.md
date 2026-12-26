---
name: master-layout-fit
description: 将科研初稿迁入指定的 PowerPoint 母版和布局，保留文字层级、上下标、原生表格、图片与备注，复查整册导出。
---

# 学术 PPT 模板与格式适配

读 /input 的 case.json、task.md、材料和工单。确认页数、讲时、语言、模板和保护项。下文按实际文件替换，在同一 shell 执行。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/office.py" index /input > orders.json
    python "$S/deck.py" inspect /input/artifacts/starting-deck.pptx > before.json
    python "$S/deck.py" inspect /input/artifacts/target-template.pptx > template.json

按 [METHOD.md](METHOD.md) 写 job.json。逐页把源对象 ID 分配给目标版式中的真实占位符，超长正文先提炼并保留限制，核实图号、单位和讲稿。执行

    python "$S/present.py" run job.json

无 LibreOffice 时分步 build 和 check，中间用平台 Office 渲染器导出 PDF。对照 binding.json 和全册预览，修复 errors，核实 review 中的未映射对象和字号。

## 交付

实测后按 case.json 指定的实际状态运行下例。将示例状态值替换为本案值。handoff.py 从成品生成七字段草稿并核对来源、时间和文件摘要。逐项对照原 output_contract，按真实类型修改草稿并注明例外。无法套用时直接按契约写 fields.json。

    python "$S/handoff.py" --status reviewed
    python "$S/caseio.py" finish presentation.pptx presentation.pdf plan.json claim-source.json time.json changes.json binding.json checks.json --fields fields.json
    python "$S/caseio.py" check

复核 /app/output 内 result.json 和必交件。缺少工具或材料时按实际完成情况列明缺口。
