---
name: clean-metric-ledger
description: 按数据字典和逐指标工单修复科研汇总表中的存储、编码、单位与重复问题，生成清洗表及逐条审计。
---

# 清洗汇总指标

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

按清洗工单和数据字典核对已发表汇总值。保留编码、行列、批次、前导零和有效位。逐指标记录允许的修复、缺测码、单位、上下界与主键。禁止插补、推断总体或把未测当作零。

用 `python "$S/table.py" /input/raw.csv` 盘点原表。宽表保留原坐标转长，按 METHOD.md 建 rules.json，执行

```sh
python "$S/clean.py" /input/raw.csv rules.json clean
python "$S/verify_clean.py" /input/raw.csv rules.json clean
```

仅按明确授权标准化标识符，近似重复列为待审。同键异值保留冲突，只有工单允许才去掉完全相同副本。按记录键对照原值与换算结果。检查 review.csv、fields.csv、qc.csv 和 changes.csv，按指标核实保留加排除等于输入。区分空白、缺测原因、无效、真零及未知单位。按约定恢复表形和字段，交付清洗表、质量说明、决策表、规则和复跑脚本。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
