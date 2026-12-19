---
name: label-proof
description: 对照确认的单语或中英标签表修改科研图，测量字形和换行，返还指定版本与核对记录。
---

# 科研双语标签修订

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

读取 capability_scope.json、font_rules.json、任务和可用的 terms.json。对照原图、目标语言、准确文本与位置。OCR 只辅助定位，逐字确认科学符号、限定词及同名标签。

按原图像素画安全框，框内引线设保护区。按工单调用可用图像编辑模型，只在批准掩膜内修复背景。复杂底图用核实的 underlay，纯色才指定 background。不得猜测补画曲线。依 METHOD.md 写 labels.json。

```sh
python "$S/raster.py" /input/original.png labels.json /app/output
python "$S/proof.py" /input/original.png labels.json /app/output proofs
```

逐项查看 proofs 里的原图、成品和差异，核对断行、单位、上下标、遗漏、缺字、删除授权及框外像素。缩放回实际尺寸再读一遍。SVG 改用 labels.py。交付 figure.png、labels_check.json 或契约指定文件，附各项处理结果、实际工具与未决项。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
