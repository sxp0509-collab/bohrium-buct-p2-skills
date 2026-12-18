---
name: slide-change-audit
description: 按请求新建、修改或迭代一份学术演示稿，局部更新指定对象并核查非目标页面、媒体与备注。
---

# 学术演示生成与局部编辑

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先运行 `python "/skills/weekly-skill/office.py" index /input > orders.json`。合读 case.json、material.json 和 artifacts/slide-workorder.json，确定新建或编辑、受众、页数、时长、来源、继承与保护范围。按实际路径读取 target-template.pptx 和编辑时的 starting-deck.pptx。

1. 编辑用 deck.py inspect 对齐页序、slide_id、对象 id 与原值。例 `python "/skills/weekly-skill/deck.py" edit /input/artifacts/starting-deck.pptx /app/output/presentation.pptx 2 7 "Fig. 3" "Fig. 4" > diff.json`。只替换已核实的唯一目标。新建按真实模板用 build。
2. 从成品导出真实 PDF。按 METHOD.md 用 office.py audit 检查授权对象、未改页、页数、证据与时长。对比渲染，检查备注、共享媒体、母版和格式。保存计划、主张出处、时间与变更表。
3. 交付 presentation.pptx 与实际 PDF。照工单填写所有根字段，包括要求的 editable_source、export_artifact、content_map、compliance_checks 和 exceptions。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
