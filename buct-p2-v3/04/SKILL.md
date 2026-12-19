---
name: replay-analysis
description: 编排科研数据导入、清洗、统计、作图和报告，验证阶段一致性并从中断处恢复。
---

# 多步骤数据分析

先读 /input/case.json、task.md 和实际附件。检查环境资源与工具。以下命令在同一 shell 执行，路径和参数按工单替换。

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
python "$S/caseio.py" probe
```

先从工单列出目标、权威来源、字段口径、统计单元、排除与交付格式。读取数据字典。不要拼接同源数据库和导出表。按实际字段替换下面的分组流程。

```sh
python "$S/pipeline.py" /input/data.sqlite --table records --id sample --group arm --value y --unit mm --against /input/data.csv --out runs
```

无对照表或唯一键时删去相关选项。显式缺测码可加 --missing=-999。先描述，满足独立组设计再按需加 --test welch --pairs。仅使用命令返回的 directory。核对 verified.json、analysis.json、analysis.csv、图元清单及 report.md。根据统计意义、混杂和不确定性补写结论。

失败查看 failed.json 和日志。先核列、单位和重复次数，修复后原命令重跑。连续关系可用 table.py。复杂流程按 METHOD.md 运行 replay.py，记录每段依赖与恢复点。交付同次分析集、统计、图、报告、源码、运行记录及限制。

将成品放在 /app/output，按原 output_contract 写 fields.json，注明状态、来源和限制。执行 `python "$S/caseio.py" finish --fields fields.json` 写入 result.json，再用 `python "$S/caseio.py" check` 加必交文件相对路径复查。修复 errors，核实 review。参数与边界见 [METHOD.md](METHOD.md)。
