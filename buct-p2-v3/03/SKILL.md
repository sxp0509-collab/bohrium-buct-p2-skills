---
name: plot-with-evidence
description: 把科研表格或查询结果转为可重画、可逐点追溯的图件、图注和绘图数据。
---

# 科研数据可视化

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

先写出图要回答的科学问题。核准原表行粒度、单位、缺测及重复，按字段关系选图，记录取舍。

连续关系优先用散点，显示原始观测。先替换列名与单位，再执行

```sh
python "$S/table.py" /input/data.csv --id sample --x time --y length --group arm --xlabel "Time (s)" --ylabel "Length (mm)" --width 85 --dpi 320 --out fig
```

SQLite 加 --table。无分组或唯一键就删去相应选项。多类别可加 --facet，颜色和形状双重区分。仅同一序列的严格递增时点可用 --kind line。仅比较组间分布时改用 `python "$S/groups.py" /input/data.csv --group arm --value length --unit mm --plot`。

由原表复核 n、极值、各组坐标及排除。重开 PDF、PNG 检查字体、物理宽度、图例、灰度及遮挡。核实 marks.json 的 review。按任务语言完成图注，标明样本、分组、单位、重叠、误差和统计口径。交付图件、图注、绘图数据与代码。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
