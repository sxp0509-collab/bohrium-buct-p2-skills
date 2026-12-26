---
name: clean-metric-ledger
description: 按数据字典清洗科研长表或宽表，区分缺测、异常和重复，复算单位、逐项核对字段分母并从原件重放。
---

# 数据清洗和字段质量复核

先读 /input/case.json、task.md、字典和附件。确认每行粒度、真实键、编码、分隔符和原始单位。示例从同一 shell 执行，路径按实际替换。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    python "$S/caseio.py" probe

按 [METHOD.md](METHOD.md) 编制 rules.json。仅按字典指定修复、缺测码、换算、主键规范化和物理边界。无依据不得补值、合并记录或删异常。多表先核实版本、连接方向、漏配与重复倍增。

    python "$S/prepare.py" /input/raw.csv rules.json checked
    python "$S/prepare.py" /input/raw.csv rules.json checked --verify

核对 manifest.json 指定的 clean.csv 或 wide.csv。查 duplicates.csv、denominators.csv 和 review.csv，区分真零、缺测、未解值与超界值。对照 changes.csv 核实每次更改，宽表另查 cells.csv。说明下游统计能用哪些记录及其分母。

将工单所需表、规则、复跑代码与审计文件放入 /app/output。按原 output_contract 写 fields.json，标明来源、状态和限制。用 python "$S/caseio.py" finish --fields fields.json 写 result.json，再用 python "$S/caseio.py" check 加必交文件名核验。
