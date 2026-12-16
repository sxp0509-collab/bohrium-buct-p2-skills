---
name: label-proof
description: 对照确认的单语或中英标签表修改科研图，测量字形和换行，返还指定版本与核对记录。
---

# 科研双语标签修订

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 标签校对

1. 依确认表定位对象、目标语言、原文、替换值和安全区。只改指定版本，核对 μ/µ、负号、数字、上下标和单位。按案例调用可用图像模型局部修复；原图层能直接改字时优先保留其余结构。
2. 普通 SVG 可用 `python "/skills/weekly-skill/labels.py" /input/raw.svg labels.json revised.svg`。根据真实字体与可用区域换行，保留科学限定词，避免拆开数字与单位。复杂文字按原坐标和字形修改。
3. 用 `python "/skills/weekly-skill/preview.py" revised.svg .` 或原渲染器复查截断、缺字、重叠和引线。逐字回读并对照保护区。交付指定图、逐标签核对记录及未解决项，未使用模型时如实记录。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
