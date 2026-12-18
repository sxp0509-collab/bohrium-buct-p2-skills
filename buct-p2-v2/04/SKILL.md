---
name: replay-analysis
description: 编排科研数据导入、清洗、统计、作图和报告，验证阶段一致性并从中断处恢复。
---

# 多步骤数据分析

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

把工单拆成输入、处理、统计、图和报告。先核对字段字典、独立单元、单位与排除规则。同源库表与导出表只取一份，连接时核查主键倍增与漏配。

1. 简单分组流程运行 `python "/skills/weekly-skill/groups.py" /input/data.sqlite --table records --group arm --value y --id sample --against /input/data.csv --plot --out work`。查看 work/analysis.json 的 comparison，差异先查来源版本、重复次数和字段类型。无对应表或唯一键就删对应参数。
2. 用同一分析集形成表、图与 report.md。需要推断才按设计加检验。按来源独立复算每组 n、均值和单位，逐行比对 groups-marks.json。把限制、异常处理、工单结论与复跑命令补到报告。
3. 多阶段流程按 METHOD.md 写 plan.json，执行 `python "/skills/weekly-skill/replay.py" plan.json`。失败时保存日志，修正最早失效步骤并重跑依赖它的阶段。交付同次运行的结果、脚本、日志、输入指纹和核验表。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
