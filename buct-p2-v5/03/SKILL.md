---
name: plot-with-evidence
description: 从科研表或只读 SQLite 绘制散点、序列或分组分布，交付图注、逐点来源与可搬迁重跑脚本。
---

# 科研数据可视化

先读 /input/case.json、task.md、字段字典和原表，确认统计单位、缺测码、轴单位、出图尺寸和交付字段。按实际工单替换下列文件及参数。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/table.py" /input/data.csv --id sample --x time --y length --group arm --xlabel "Time (s)" --ylabel "Length (mm)" --width 85 --dpi 320 --out fig

无分组或唯一键时删去对应选项。数据库加 --table。连续关系默认散点，多组可加 --facet。只有同一序列时点严格递增且无缺口时用 --kind line。比较分布时改用 groups.py，详见 [METHOD.md](METHOD.md)。

核对 summary.json 的分母和排除、marks.json 的编码与 review。打开 PDF、PNG 和灰度图，检查图例、字形、裁切和遮挡。按任务语言完成图注，交付要求的图件、点表、说明和代码。

按工单将成品放在 /app/output，在工作目录按原 output_contract 写 fields.json。运行 python "$S/caseio.py" finish --fields fields.json，随后运行 python "$S/caseio.py" check 并追加必交文件相对路径。修复 errors，核实 review，注明未完成项。
