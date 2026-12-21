---
name: plot-with-evidence
description: 把科研表格或查询结果绘为散点、趋势、分布或相关矩阵，交付可追溯的出版图件与图注。
---

# 科研数据可视化

先读 /input/case.json、task.md 与实际附件，按工单替换以下路径和列名。在同一 shell 执行。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

先明确读者要比较的量，核准字段、单位、观测粒度、重复及缺测。CSV、TSV 或只读 SQLite 选一个权威来源，SQLite 加 --table 表名。无稳定唯一键时删去 --id，用读取顺序追踪。缺测码按字典加 --missing=-999。

按需求选一条执行，保持工单指定的物理尺寸和分辨率。

```sh
python "$S/table.py" /input/data.csv --id sample --x time --y length --group arm --xlabel "Time (s)" --ylabel "Length (mm)" --width 85 --dpi 320 --out fig
python "$S/matrix.py" /input/data.csv --id sample --columns x y z --method pearson --cohort complete --out corr
python "$S/groups.py" /input/data.csv --group arm --value length --unit mm --plot --out dist
```

散点保留原始观测，无组别删去 --group，组多用 --facet。仅同一序列严格递增时点加 --kind line。矩阵按格复查样本与系数，分布图核实四分位和离群点。

从原表抽查极值、行号、排除原因和各组 n。重开 PDF、PNG 做缩印及灰度检查。按工单语言完善 caption.md 或另写图注，解释单位、样本、统计口径和局限。附绘图数据、完整命令和脚本。

按工单命名成品并放入 /app/output。依据 output_contract 与实际结果写 fields.json，注明未决项。运行 `python "$S/caseio.py" finish --fields fields.json` 生成 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，逐项核实 review。参数与边界见 [METHOD.md](METHOD.md)。
