---
name: replay-analysis
description: 对科研表或 SQLite 中的分组测量串联清洗、统计、出图和报告，从原件核算逐组分母及重复和极端值对均值的影响。
---

# 多步骤数据分析

读 /input/case.json、task.md、数据字典和附件。确认权威表、观测单位、组别、缺测码和交付字段。示例沿用同一 shell，按实际数据替换参数。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/pipeline.py" /input/data.sqlite --table records --id sample --group arm --value y --unit mm --against /input/data.csv --out runs

单表去掉 --against，无唯一键去掉 --id。字典明确的缺测码才加 --missing=-999。先看描述统计，独立组均值问题可按需加 --test welch --pairs。方法与复跑见 [METHOD.md](METHOD.md)。

仅采用返回的 directory。核对 verified.json、row-flow.csv、impact.json、统计与组图。报告各组纳入数及排除原因，比较敏感性均值，保留原始口径。查未通过项和 process.log。对照 report.md，在副本补充结论、混杂和限制。

将指定成果放入 /app/output，按原 output_contract 写 fields.json。执行 python "$S/caseio.py" finish --fields fields.json，再用 check 加必交文件名复核。保留真实状态与未决项。
