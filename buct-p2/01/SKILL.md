---
name: clean-metric-ledger
description: 按数据字典和逐指标工单修复科研汇总表中的存储、编码、单位与重复问题，生成清洗表及逐条审计。
---

# 清洗汇总指标

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 汇总表清洗

1. 先从工单找主键、缺测码、逐指标单位与边界。可用 `python "/skills/weekly-skill/table.py" /input/raw.csv` 读出记录数、空值和重复数。若另有数据库，只用于对账，不合并不同版本。
2. 已有匹配规则表时运行 `python "/skills/weekly-skill/clean.py" /input/raw.csv /input/rules.json .`。其他格式按 METHOD.md 映射规则或在工作区直接处理。保留原文本、行列号与换算依据。不要推断总体或填补空值。
3. 将同键冲突与完全重复分开，按批次和指标复算清洗表与审计表。原始数应等于保留加排除。交付清洗表、逐行决定、问题计数和复跑代码。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
