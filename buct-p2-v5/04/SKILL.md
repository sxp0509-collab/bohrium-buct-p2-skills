---
name: replay-analysis
description: 将科研表格或 SQLite 中的分组测量串成可复核的清洗、统计、绘图和报告流程，核对多份来源并保留失败现场。
---

# 多步骤数据分析

先读 /input/case.json、task.md、数据字典与附件。确认权威表、分析单元、字段单位、排除规则和交付要求。按实际文件及字段替换参数。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/pipeline.py" /input/data.sqlite --table records --id sample --group arm --value y --unit mm --against /input/data.csv --out runs

单表时去掉 --against。无唯一键时去掉 --id。同源库表和导出表不能拼接。缺测码按字典加 --missing=-999。先做描述，确认独立组均值问题再按需加 --test welch --pairs。

只采用返回的 directory。核实 verified.json、analysis.json 和组图，给 report.md 补充结论、混杂与限制。复跑方法见 [METHOD.md](METHOD.md)。失败检查 failed.json 和 process.log，修复后重跑。

将成品放在 /app/output，按原 output_contract 写 fields.json 并注明真实状态。运行 python "$S/caseio.py" finish --fields fields.json，再用 python "$S/caseio.py" check 加必交文件名复查。修复 errors，核实 review。
