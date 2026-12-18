---
name: contrast-lab
description: 对科研数据做有设计依据的描述统计、组间比较和区间估计，解释效应与不确定性。
---

# 统计推断与解读

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先确认工单、字典、分析单位、组别、配对键和缺测规则。SQLite 与 CSV 同源时只分析一份。分组、数值与主键列按真实名称替换，先检查差异。

1. 描述统计用 `python "/skills/weekly-skill/groups.py" /input/data.sqlite --table records --group arm --value score --id sample --against /input/data.csv`。没有对应表或唯一键则去掉对应选项。检查 group-study/analysis.json 的分母、组内离散度、排除与对账。离群标志只供复核。
2. 若是独立组均值问题，检查分布、异常与方差，再按设计追加 `--test welch --pairs` 或 `--test anova`。比较秩分布用 `--test kruskal`。配对先按 ID 严格对齐再用 contrast.py，聚类与重复测量另建模。样本不足退回描述。
3. 按原量纲报方向、差值和区间，给出整体效应、统计量、自由度、p 值、比较族与校正。结合样本来源和混杂解释实际含义，不把观察相关写成因果。交付分析集、代码、结果及复核记录。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
