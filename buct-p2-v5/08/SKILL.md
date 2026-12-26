---
name: paper-storyboard
description: 将论文和实际模板转换成可编辑学术演示，按页定位主张、图版、讲稿和时长，回读 PPTX 和导出 PDF。
---

# 论文转学术演示

先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和资源说明。锁定受众、页数、讲时、语言、模板和输出字段。以下示例从同一 shell 执行，按附件修改路径。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/office.py" index /input > orders.json
    python "$S/paper.py" /input/paper.pdf source --preview
    python "$S/deck.py" inspect /input/artifacts/target-template.pptx > layouts.json

先读全文并核对图注。按研究问题、设计与对照、关键结果和局限组织主线。每页拟一句可支持的主张，保留物理页、短原文、单位、条件和归属。讲稿说明怎样读证据、结论边界和转场。

按 [METHOD.md](METHOD.md) 写 job.json。执行下列命令。无 LibreOffice 时分开执行 build 和 check，中间用平台 Office 渲染器导出实际成品。

    python "$S/present.py" run job.json
    python "$S/preview.py" /app/output/presentation.pdf pages /app/output/presentation.pptx

逐页核对图号、图版、数值、版式和讲稿。修复 errors 并核实 review。

## 交付

实测后按 case.json 指定的实际状态运行下例。将示例状态值替换为本案值。handoff.py 从成品生成七字段草稿并核对来源、时间和文件摘要。逐项对照原 output_contract，按真实类型修改草稿并注明例外。无法套用时直接按契约写 fields.json。

    python "$S/handoff.py" --status reviewed
    python "$S/caseio.py" finish presentation.pptx presentation.pdf plan.json claim-source.json time.json speaker-notes.json changes.json binding.json checks.json --fields fields.json
    python "$S/caseio.py" check

复核 /app/output 内 result.json 和必交件。缺少工具或材料时按实际完成情况列明缺口。
