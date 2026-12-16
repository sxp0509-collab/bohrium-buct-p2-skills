---
name: master-layout-fit
description: 将科研演示初稿按真实目标母版和布局迁移到指定模板，保留内容和讲稿，检查整册继承与渲染。
---

# 演示模板适配

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 模板迁移

1. 对起始稿和目标模板分别运行 `python "/skills/weekly-skill/deck.py" inspect /input/template.pptx > template.json`。按源页角色与内容容量选目标 master_index、layout_index 和占位符 idx。页号和同名布局不能单独当标识。
2. 从目标模板副本建稿。使用原生 API 或 `python "/skills/weekly-skill/deck.py" build /input/template.pptx plan.json final.pptx > after.json`。按页迁移正文、图表、图号、页脚、出处和讲稿。保持宽高比及科学符号，超长先重排。
3. 全册核对目标母版、主题、实际布局和页面尺寸。导出真实 PDF，执行 `python "/skills/weekly-skill/preview.py" final.pdf previews final.pptx`，检查漏页、裁切与字体。交付可编辑稿、预览、页级映射与偏差记录。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
