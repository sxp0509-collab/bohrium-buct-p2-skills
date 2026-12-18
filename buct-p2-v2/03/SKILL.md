---
name: plot-with-evidence
description: 把科研表格或查询结果转为可重画、可逐点追溯的图件、图注和绘图数据。
---

# 科研数据可视化

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

按工单选择图形，先查原表、字典、缺测、单位、分母、重复与分组顺序。SQLite 只读，和 CSV 同源时只取一份。核对字体和最终画布。

1. 组间分布用 `python "/skills/weekly-skill/groups.py" /input/data.csv --group arm --value length --unit mm --plot --width 165 --dpi 300`。group-study 中的 groups.png 和 groups.pdf 共用量轴，点表示真实记录，纵向抖动只为避让，线段表示四分位区间，短线是中位数。
2. 连续变量关系用 `python "/skills/weekly-skill/table.py" /input/data.sqlite --table records --x time --y length --group arm --xlabel "Time (s)" --ylabel "Length (mm)"`。仅同一有序序列可连线。按题意加误差或注释，交代聚合口径与误差定义。
3. 按原始行键检查 groups-marks.json 或 marks.json 中的坐标、有效 n 和极值。重开 PNG/PDF 看单位、字号、截断、图例、灰度与缺字。交付实际图件、图注、绘图数据、源码和排除理由。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
