---
name: contrast-lab
description: 对科研数据做描述统计和组间比较，核对分析集，报告效应、区间、多重校正与解释边界。
---

# 统计推断与解读

先读 /input/case.json、task.md、字典和实际附件，核对环境资源。在同一 shell 执行

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

锁定独立单位、组别、响应量、方向、配对键和比较族。按实际表名与列名替换，缺少副本或唯一键时去掉对应选项。缺测码仅按字典声明。

```sh
python "$S/groups.py" /input/data.sqlite --table records --group arm --value score --id sample --against /input/data.csv --unit cm --out describe
```

查 analysis.json 的对账、排除、各组分母、离散度与极端点。同源数据只分析一次。核实独立性、分布和方差后，按设计重跑，换新 --out 目录。异方差均值比较加 `--test welch --pairs`，等方差整体比较用 `--test anova`，秩比较用 `--test kruskal --pairs`。需要图时加 `--plot`。配对先对齐 ID 再用 contrast.py，聚类与重复测量另建模。细节见 [METHOD.md](METHOD.md)。

核对 comparisons.csv 和整体检验。按原单位解释方向、效应及区间，区分边际区间和同时区间。报告自由度、原始及校正 p、实际意义和混杂限制。保留分析集、代码与复核记录。

将成品放在 /app/output，按 output_contract 写 fields.json，注明来源、限制与真实状态。运行 `python "$S/caseio.py" finish --fields fields.json` 生成 result.json，再运行 `python "$S/caseio.py" check` 并追加必交文件相对路径。修复 errors，核实 review。
