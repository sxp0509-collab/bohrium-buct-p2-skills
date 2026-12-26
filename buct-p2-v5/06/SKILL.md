---
name: label-proof
description: 对照确认的单语或双语标签表修订科研图，按字形测量排版，保护非目标图元并返回指定版本及核对记录。
---

# 科研图文字修正与双语排版

先读 /input/case.json、task.md、capability_scope.json、font_rules.json 和可用的 terms.json。核对目标语言、原文、确认词、位置、数字、单位与公式，重复词按对象区分。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe

用 OCR 辅助定位，回看原图确认安全框和须保留的引线。按任务调用可用图像编辑模型，限定掩膜、原锚点和字重，复原框外原像素。仅用核实过的底图或纯色底排字，科学曲线缺失时返回原层核对。记录工具与限制。

按 [METHOD.md](METHOD.md) 写 labels.json。在同一 shell 运行，按工单替换路径。有独立确认表时，两条命令都追加 --approved approved.json。

    python "$S/raster.py" /input/original.png labels.json /app/output
    python "$S/raster.py" /input/original.png labels.json /app/output --verify

检查 figure.png 与 labels_check.json，放大回读易混符号、断行和遮挡，核对原分辨率。只交指定版本。按真实 output_contract 写 fields.json，填实际路径和未决项。执行 python "$S/caseio.py" finish figure.png labels_check.json --fields fields.json，再用 check 复核 result.json。
