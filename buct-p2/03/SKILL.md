---
name: plot-with-evidence
description: 把科研表格或查询结果转为可重画、可逐点追溯的图件、图注和绘图数据。
---

# 科研数据可视化

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 图与数据对账

1. 核准行粒度、非数值、重复值、单位和分母。示例命令 `python "/skills/weekly-skill/table.py" /input/data.csv --x time --y length --group arm --id sample --xlabel "Time (s)" --ylabel "Length (mm)"`。SQLite 加 --table 表名。无唯一键可省略 --id。
2. 检查 summary.json 的排除项和 marks.json 的对应坐标。散点保留每条观测，仅在同一序列内严格递增时加 --kind line。组间比较、分面和区间图按要求改绘图段，保留分组 n 和误差定义。
3. 重开 PNG/PDF 核查宽度、分辨率、中文和单位、标注、图例及灰度区分。交付实际图件、图注、绘图数据、口径和源码。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
