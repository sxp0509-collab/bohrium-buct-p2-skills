---
name: clean-metric-ledger
description: 按工单核对已发表汇总值，修复转录、存储编码和单位问题，还原宽表并交出逐格审计。
---

# 清洗汇总指标

读 /input/case.json、task.md、数据字典和实际附件。核对环境资源，在同一 shell 执行

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

先检查原始字节、分隔符、表头、批次、键及指标粒度。按 [METHOD.md](METHOD.md) 用字典编制 rules.json，逐项写明允许的修复、缺测原因、单位与上下界。保留原件和有效位。禁止插补、将未测当零或按表行推断总体。

以下示例按实际路径替换。各指标单独成列时执行

```sh
python "$S/wide.py" /input/raw.csv rules.json wide
python "$S/wide.py" /input/raw.csv rules.json wide --verify
```

已有指标、数值、单位三列的长表改用

```sh
python "$S/clean.py" /input/raw.csv rules.json clean
python "$S/verify_clean.py" /input/raw.csv rules.json clean
```

逐条看 review.csv 和 changes.csv。核实同键冲突、未知单位、越界和未决缺测。仅按明确授权合并完全相同副本。按指标核算输入、保留、排除和问题分母。宽表另查 cells.csv 和 wide-qc.json，确认原坐标与输出值逐格对应。按工单交付清洗表、字典、质量说明、决策表和复跑文件。

将成品放在 /app/output，按 output_contract 写 fields.json，注明真实状态、来源和限制。用 `python "$S/caseio.py" finish --fields fields.json` 生成 result.json，再运行 `python "$S/caseio.py" check` 并追加必交文件相对路径。修复 errors，核实 review。
