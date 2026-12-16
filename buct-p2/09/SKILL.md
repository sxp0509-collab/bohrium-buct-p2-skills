---
name: slide-change-audit
description: 按请求新建、修改或迭代一份学术演示稿，局部更新指定对象并核查非目标页面、媒体与备注。
---

# 学术演示生成与局部编辑

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 演示编辑

1. 识别编辑或新建。编辑时在原文件副本执行 `python "/skills/weekly-skill/deck.py" inspect /input/start.pptx > before.json`，核实页码、shape id、原文、来源和保护范围。新建按目标模板布局与备注写入。
2. 示例 `python "/skills/weekly-skill/deck.py" edit /input/start.pptx final.pptx 2 7 "Fig. 3" "Fig. 4" > diff.json`。页码从 1 开始。同一段可跨文本片段，替换继承首片段格式，检查科学上标。多处命中先定位。批量改动用 build 或原生对象接口。
3. 对照改动前后的文件、备注和图表引用。真实导出 PDF 后执行 `python "/skills/weekly-skill/preview.py" final.pdf previews final.pptx`。检查未授权区域像素和文本，对每页附证据位置与修改理由，交付可编辑版本和预览。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
