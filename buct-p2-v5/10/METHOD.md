# 依据母版逐页重排

## 审阅并建立对应关系

目标文件决定画布和主题。按封面、问题、方法、结果和限制匹配容量合适的版式。对照 before.json 的对象 ID 与 template.json 的母版、布局、占位符 idx 和边界。以目标模板为基底，仅在确认可移除样张时启用 replace_sample_slides。下面是单页接口示例，实际计划覆盖全部页。

    {"mode":"adapt","before":"/input/artifacts/starting-deck.pptx","template":"/input/artifacts/target-template.pptx","replace_sample_slides":true,"count":1,"seconds":60,"min_font_pt":16,"pages":[{"from":1,"role":"结果","claim":"压力随条件变化","source":"/input/paper.pdf","source_page":3,"anchor":"Table 1","limits":"仅在指定温度下","seconds":45,"master":0,"layout":3,"copy":{"0":2,"1":3},"objects":[{"kind":"table","from_id":4,"slot":2,"font_pt":16}],"require_notes":true}]}

按 SKILL.md 调用。示意输出为一页可编辑稿、实际导出的 PDF、时间与来源记录。from 和 source_page 从 1 起，master 和 layout 从 0 起。copy 的键为目标占位符 idx，值是源页形状 ID。例中把源对象 2、3 的文字迁入两处原生占位符，把表格 4 搬到另一个容器。文字保留段落层级、显式粗斜体与上下标，字号和颜色从目标版式继承。默认保留备注。需要改写时用 slots 和 notes 并说明依据。

原图改用 {"kind":"picture","from_id":4,"slot":2}，按比例置入。禁止直接复制整页或拉伸图片。普通数值表保留原文与原生单元格。合并单元、软换行、超链接、公式、裁切或旋转图像单独处理后核验。图表可以根据已核实的原始数据在 objects 中重建，例如 {"kind":"chart","type":"column","slot":2,"categories":["A","B"],"series":{"压力":[4,7]},"unit":"kPa"}。检查图例、误差线、单位与嵌入数据，缺测不可填零。

## 导出和复查

Python 3.10+、python-pptx、Pillow、lxml。用 PyMuPDF 复查渲染。缺少时可用 pdftotext 提取文字并用实际图片核对版式。自动导出需 LibreOffice。使用外部渲染器时，先执行 build，从生成的 presentation.pptx 实际导出同目录 presentation.pdf，再执行 check。

    python "$S/present.py" build job.json
    python "$S/present.py" check job.json
    python "$S/preview.py" /app/output/presentation.pdf pages /app/output/presentation.pptx

按源页核对漏页、对象去向、图表数值、符号、备注和改写依据。对照每页的主题、母版与布局指纹，查看导出字体、图例、裁切、对齐和页脚。标题过长先精简，再换版式，按需把细节移到讲稿，保留限定条件。超限后重新导出全册。

借鉴 [PptxGenJS](https://github.com/gitbrent/PptxGenJS) 对母版与占位符的组织方式，用 [python-pptx](https://github.com/scanny/python-pptx) 逐个迁移对象并回读实际文件。


## 生成交付草稿

handoff.py 按公开的演示接口组织 case_id、status、editable_source、export_artifact、content_map、compliance_checks 和 exceptions。状态取自工单，reviewed 仅为格式示例。查看草稿中的页级主张、证据、秒数和模板记录。若字段不同或还有额外要求，先修订再 finish。为保护已编辑的草稿，再次运行时用 --draft 新文件名。成品或输入变更须先重建、重导、重查。文字命中和文件一致性无法证明结论成立，逐页核实材料与可见内容。
