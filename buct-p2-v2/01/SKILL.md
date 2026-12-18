---
name: clean-metric-ledger
description: 按数据字典和逐指标工单修复科研汇总表中的存储、编码、单位与重复问题，生成清洗表及逐条审计。
---

# 清洗汇总指标

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先读清洗工单、字典、原始字节和逐指标质控规则。这是已发表的汇总值。保留文本编号、批次、原行列及精度，区分真零、检出限与缺测。不得估补或推断总体。核对乱码和小数分隔符，有唯一依据才修复。

1. 用 `python "/skills/weekly-skill/table.py" /input/raw.csv` 看表头与重复。宽表先保留原坐标转长，按 METHOD.md 把工单写成 rules.json。逐指标指定单位别名、因子、偏移和界限。
2. 执行 `python "/skills/weekly-skill/clean.py" /input/raw.csv rules.json work`。同键冲突全部标注，仅获准时去掉整行完全相同的副本。保留有疑问的原值和原因，分析表隔离待核项。
3. 重读 work/clean.csv，按指标与 qc.csv 核对输入量等于保留量加排除量。用 changes.csv 追到旧值，再抽查 quality.json 的逐行决定。按工单还原结构并交付清洗表、质控统计、规则与复跑代码。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
