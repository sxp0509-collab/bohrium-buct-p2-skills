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

先读全文并核对图注，区分本研究实测、作者推断、引用和示意。按研究问题、设计与对照、关键结果和局限组织主线。每页拟一句可支持的主张，保留物理页、短原文、单位、条件和归属。先连读各页标题，检查能否从问题讲到结论。备注指明看哪个面板、该怎么读、什么条件下结论不成立，最后用一句话转到下一页。

按 [METHOD.md](METHOD.md) 写 job.json。图版与正文分属不同页时，给图片独立的 source_page。多图同页核对 caption_block 和裁框。缺文本占位符时，优先另选允许的版式。工单允许加框时可使用 text 对象。无 LibreOffice 时分开执行 build 和 check，中间用平台 Office 渲染器导出实际成品。

    python "$S/present.py" run job.json
    python "$S/preview.py" /app/output/presentation.pdf pages /app/output/presentation.pptx

对照 claim-source.json、成品与原文，逐页核对图号、数值、单位、版式和讲稿。查看 export_image_check 标出的区域，核实是否遮挡、错图或压缩失真。修复 errors 并核实 review。按原 output_contract 写 fields.json，记录真实状态和限制。执行

    python "$S/caseio.py" finish presentation.pptx presentation.pdf plan.json time.json speaker-notes.json changes.json checks.json binding.json claim-source.json --fields fields.json
    python "$S/caseio.py" check

核对 /app/output 内结果及 result.json。缺材料或工具时保留有效部分，列出未完成项。
