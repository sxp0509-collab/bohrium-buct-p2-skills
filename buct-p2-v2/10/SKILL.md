---
name: master-layout-fit
description: 将科研演示初稿按真实目标母版和布局迁移到指定模板，保留内容和讲稿，检查整册继承与渲染。
---

# 演示模板适配

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先执行 `python "/skills/weekly-skill/office.py" index /input > orders.json`，读工单、原论文和真实附件。对起始稿和目标模板各用 deck.py inspect，核对页数和时长。按内容角色、容量与占位符类型匹配实际母版和布局。

1. 建立逐页来源、主张、图号、文字、讲稿与源对象到目标位置的对应表。固定模板尺寸，正文超长先分层精简，保留科学限定。不凭同名布局认定继承。
2. 从目标模板建稿，按 METHOD.md 写 plan.json。`python "/skills/weekly-skill/deck.py" build /input/artifacts/target-template.pptx plan.json /app/output/presentation.pptx > after.json`。在原生占位符写入内容，按比例迁移图像，复杂对象单独处理。核对模板样张是否应移除。
3. 用 office.py render 从成品导出 PDF。用 office.py audit 加 --template 逐页核查主题、母版、布局与占位符，再用 preview.py 检查漏页、字体、裁切和引用。交付可编辑稿、预览、页级映射、备注、时间及偏差记录。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
