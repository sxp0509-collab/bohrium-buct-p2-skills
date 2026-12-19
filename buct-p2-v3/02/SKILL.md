---
name: contrast-lab
description: 对科研数据做有设计依据的描述统计、组间比较和区间估计，解释效应与不确定性。
---

# 统计推断与解读

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

读字典和工单，先确认分析单位、方向、组别、配对、单位与缺失口径。同源 CSV 和 SQLite 只分析一份。列出排除记录、重复和异常，再按设计选路径。

- 独立组用 `python "$S/groups.py" /input/data.csv --group arm --value score --id sample`。核对 group-study/analysis.json 中样本数、分位数和波动。均值比较按假设追加 `--test welch --pairs` 或 `--test anova`，秩比较用 `--test kruskal`。配对按键对齐后用 contrast.py。
- 连续关联用 `python "$S/association.py" /input/data.sqlite --table records --x dose age --y response --out model`。复查 observations.csv 的残差、杠杆和分母，再读 model.json 区分双变量关联与调整后系数。聚类、非线性和重复测量另建模。

交付分析集、代码和结果。报告方向、效应与实际单位、95% 区间、统计量、自由度、原始与校正 p。说明诊断、独立性、混杂及实际意义。禁止将相关性写成因果。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
