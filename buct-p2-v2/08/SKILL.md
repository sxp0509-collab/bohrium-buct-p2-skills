---
name: paper-storyboard
description: 从完整科研论文和指定模板生成有讲解节奏、逐页证据、原生可编辑对象和真实预览的学术演示。
---

# 论文转学术演示

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

运行 `python "/skills/weekly-skill/office.py" index /input > orders.json`，读取实际工单、材料与目标模板。锁定受众、总页数、时长、语言和必须保留的证据。用 `python "/skills/weekly-skill/office.py" pages /input/paper.pdf > paper.json` 建页码索引。扫描页用渲染与 OCR 补读，通读图表、正文和附录。

1. 按问题、方法、证据和局限安排讲述顺序。一页一条可核主张，记录原页、图号、面板、短原文与讲述秒数。区分作者观察、推断与引用。保留条件、样本量、单位和不确定性。
2. 用 deck.py inspect 清点真实模板，按 METHOD.md 以 deck.py build 写入原生标题、图表和备注。保持原图比例。按工单给出讲稿、过渡和解释。
3. 用 office.py render 从成品导出 PDF。用 office.py audit 对照页数、时长、证据锚点与版式，再用 preview.py 逐页查看导出效果。交付可编辑稿、真实预览、页级证据表、时间与例外记录。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
