---
name: paper-storyboard
description: 从完整科研论文和指定模板生成有讲解节奏、逐页证据、原生可编辑对象和真实预览的学术演示。
---

# 论文转学术演示

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 论文转演示

1. 通读论文、图表和附录，按受众、页数与时间分配问题、方法、关键证据和边界。每页记录主张、来源页码/节/图号、讲述重点和秒数。区分作者结论与他人引用。
2. 运行 `python "/skills/weekly-skill/deck.py" inspect /input/template.pptx > template.json`。从真实母版和布局 idx 写入可编辑标题、原图及讲稿。可直接调用 python-pptx，或按 METHOD.md 使用 deck.py build。保持原图比例、编号和单位。
3. 用实际 Office 渲染器导出 PDF，再执行 `python "/skills/weekly-skill/preview.py" final.pdf previews final.pptx`。逐页核对来源与字形，修复遮挡后重导。交付演示、真实预览、页级映射和版本记录。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
