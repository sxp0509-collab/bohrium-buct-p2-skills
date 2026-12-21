---
name: label-proof
description: 按确认词表修正科研图标签，处理原语言或中英排版，核对科学字符、字框和非目标区域。
---

# 科研图文字修正与双语排版

读 /input/case.json、task.md、capability_scope.json、font_rules.json 和可用的 terms.json。按原图和工单确认目标语言、位置、原字与新字。OCR 辅助定位，重复标签按坐标区分。下列路径按实际附件替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

1. 对 PNG 按原图像素标出安全框，框内引线另加保护区。按任务调用可用图像编辑模型，仅修复获准背景。纯色区域使用已确认的底色，科学曲线不得自行补画。
2. 按 [METHOD.md](METHOD.md) 写 labels.json。用 keep 保护数值与单位。执行 `python "$S/raster.py" /input/original.png labels.json /app/output`。若有独立确认表，追加 --approved approved.json。可编辑 SVG 用 labels.py。
3. 放大检查 figure.png，再按交付尺寸复读全部目标。逐字核对 μ/µ、−、±、上下标、限定词、删除授权、断行和遮挡。核对 labels_check.json 的实测字框、保护区及框外变化。记录实际工具与未决项。

按 output_contract 写 fields.json。运行 `python "$S/caseio.py" finish --fields fields.json` 写 result.json，再用 check 加必交文件名复查。
