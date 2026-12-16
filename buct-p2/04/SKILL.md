---
name: replay-analysis
description: 编排科研数据导入、清洗、统计、作图和报告，验证阶段一致性并从中断处恢复。
---

# 多步骤数据分析

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 多步分析

1. 按工单明确唯一数据源、独立单元和规则。在原表副本上处理缺失码、单位及重复，记录变化和保留理由。SQLite 与导出表对账，防止连接放大。
2. 一次读取完成简单分析和作图。例如 `python "/skills/weekly-skill/table.py" /input/data.sqlite --table records --group arm --value y --x x --y y --compare A B`。仅在两独立组设计下使用 --compare。缺失按选定列共同排除，不合工单时另行定义分析集。
3. 从 summary.json 与 marks.json 生成报告，对照原表重算有效 n、主结果、图中点和单位。提交真实表、统计、图注、报告及脚本。复杂链条可用 `python "/skills/weekly-skill/replay.py" plan.json` 记录各阶段并恢复失败步骤，简单分析无需创建计划。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
