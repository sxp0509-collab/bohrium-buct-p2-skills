---
name: contrast-lab
description: 核查科研数据来源与分析分母，比较独立组或按 ID 对齐的两次测量，报告效应、置信区间及适用限制。
---

# 统计分析与结果解释

读 /input/case.json、task.md、数据字典和附件。先确认独立单位、重复结构、缺测码、估计目标、量纲和比较方向。示例按工单替换，在同一 shell 执行。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe
    python "$S/groups.py" /input/data.sqlite --table records --id sample --group arm --value score --unit cm --against /input/data.csv --out describe

同源库表只分析一份。无对应表时去掉 --against。查 analysis.json 的来源核对、排除原因和分组分母，结合分布、离群和假设诊断选择方法。独立组均值可另用新目录追加 --test welch --pairs，其他设计见 [METHOD.md](METHOD.md)。

同一主体两次测量改用以下示例，比较后减前。核对 paired.csv 与失配名单，禁止按行序配对。

    python "$S/groups.py" /input/visits.csv --id person --group visit --value x --unit cm --paired post pre --out study

在 /app/output 交付分析集、结果、解释和复跑文件。按原 output_contract 写 fields.json，保留实际状态、来源和限制。执行 python "$S/caseio.py" finish --fields fields.json 写 result.json，再用 python "$S/caseio.py" check 加必交文件名核验。
