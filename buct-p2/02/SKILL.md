---
name: contrast-lab
description: 对科研数据做有设计依据的描述统计、组间比较和区间估计，解释效应与不确定性。
---

# 统计推断与解读

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 统计与解释

1. 确认统计单元、分组、单位、配对键及缺失策略。若 CSV 与 SQLite 同源，只分析一份，对照行数及字段。缺测码先按字典处理。
2. 示例为独立两组 A 减 B。执行 `python "/skills/weekly-skill/table.py" /input/data.sqlite --table records --group arm --value score --compare A B`。CSV 可去掉 --table。summary.json 含排除记录、分组统计、Welch 检验和差值区间。仅描述时省略 --compare。
3. 配对按 ID 对齐后用 contrast.py 的 paired 模式。多组先整体检验，按设计选 ANOVA、Welch 或秩方法，说明假设、效应量及多重校正。常数、小样本或聚类需单独判断。交付可复算数值、分析脚本、限制及实际意义。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
