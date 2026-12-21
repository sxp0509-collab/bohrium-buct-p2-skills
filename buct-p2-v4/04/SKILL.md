---
name: replay-analysis
description: 串联科研数据导入、同源核对、清洗、统计、制图和报告，复查原始行与结果，并恢复失败任务。
---

# 多步骤数据分析

先读 /input/case.json、task.md 与实际附件，按工单替换以下路径和列名。在同一 shell 执行。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

从字典确定权威来源、主键、单位、分组、统计单元及排除规则。同源数据库与导出表只分析一份。按实际列名执行。

```sh
python "$S/pipeline.py" /input/data.sqlite --table records --id sample --group arm --value y --unit mm --against /input/data.csv --out runs
```

单表删去 --against 和对照路径。CSV、TSV 删去 --table。无唯一键删去 --id。异名列用 --other-id、--other-group、--other-value 映射，缺测码加 --missing=-999。默认描述统计，独立组均值比较按需加 --test welch --pairs。

只读本次返回的 directory。先核 verified.json、analysis.csv、exclusions.csv 与 analysis.json，再重开图件，对照报告的分母、单位及数值，补写解释、不确定性和限制。另存最终报告，保留原始运行目录。

失败查 failed.json 和 process.log。同源差异见 reconciliation.json，查明原因后修正配置或换用经核实的来源，重跑原流程。复杂任务用 replay.py 按阶段恢复。交付同次分析表、统计、图、报告、运行记录及源代码。

按工单命名成品并放入 /app/output。依据 output_contract 与实际结果写 fields.json，注明未决项。运行 `python "$S/caseio.py" finish --fields fields.json` 生成 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，逐项核实 review。参数与边界见 [METHOD.md](METHOD.md)。
