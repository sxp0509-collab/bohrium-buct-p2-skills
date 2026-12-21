# 从初稿到真实母版

先锁定全册的研究问题、方法、证据、限制和讲述顺序。以目标模板为容器，按每页功能、标题长度、图表数量选择版式。先检查不同母版下的同名布局。核实允许去除样张后再启用 replace_sample_slides。

    {"mode":"adapt","before":"/input/artifacts/starting-deck.pptx","template":"/input/artifacts/target-template.pptx","replace_sample_slides":true,"count":1,"seconds":60,"min_font_pt":16,"pages":[{"from":1,"role":"结果","claim":"条件 A 下的观察","source":"/input/paper.pdf","source_page":3,"anchor":"Fig. 2","seconds":45,"master":0,"layout":3,"copy":{"0":2,"1":3},"objects":[{"kind":"picture","slot":2,"from_id":4}],"require_notes":true}]}

copy 的键为目标占位符 idx，值为初稿形状 ID。示例保留标题、正文的段落层级，将源图等比放置在另一栏并继承备注。若需改写，用 slots 传入经核实的文案、notes 传入讲稿。未映射源页或形状进入 review，逐项标记保留、合并或获准删除及依据。脚本拒绝直接摊平超链接、字段和上下标，须单独迁移富文本与关系。图片若带原始裁切或旋转，需对照原图和成品核实可见内容。

按工单先保留模板字号和主题色。正文超长时去除重复、重排层级，固定页数下把推导移入备注并保留结论边界。对整册检查标题基线、页眉、页码、字体和留白，图号与正文逐处对应。检查每页到布局、母版和主题的实际关系。出现指纹差异时查看 XML 和渲染，记录原因。

## 可编辑对象

将对象写入页的 objects 数组。优先读取 slot 的实际边界，也可按模板版心设置 rect_pt 为左、上、宽、高四个磅值。文字和对象不能重复占位。图表只接收有明确依据的完整分类序列，支持 column、bar 和 line。缺测不填零。表格按行传递，示例二选一。

    {"kind":"chart","slot":1,"type":"column","categories":["A","B"],"series":{"测量值":[4,7]},"unit":"cm"}
    {"kind":"table","slot":1,"rows":[["组","压力"],["A","13 kPa"]],"font_pt":18}

脚本回读原生对象。科学图带多轴、误差线或公式时，逐项保留可编辑结构并核对嵌入工作簿。只有工单允许时才用原图，保留出处、分辨率、裁切和完整图例。

## 执行及复核

假设从 /app/work 运行。依赖 Python 3.10+、python-pptx、Pillow、lxml。安装 PyMuPDF 可检查页边、字形和最小字号，缺失时用 pdftotext 抽字并人工核版。先查真实文件，示例只解释接口。page、from、source_page 从 1 起算，master、layout 从 0 起算，slot 用布局的实际 idx。相对路径以 job.json 为基准。

    python "$S/deck.py" inspect /input/artifacts/target-template.pptx > template.json
    python "$S/deck.py" inspect /input/artifacts/starting-deck.pptx > original.json

无起始稿跳过第二条。每页补齐 role、claim、source、source_page、anchor、limits、seconds、change、reason，记录图号和面板。source 取 PDF 物理页或 UTF-8 文本第 1 页。过渡页说明无来源的原因。values 逐项给 source、display 和换算 reason。锚点只供定位，需对照原图复核误差线、样本量、分母、符号和适用范围。总秒数为上限，另按工单核对目标时长及页数。

run 已包含构建、真实导出与复查。如由外部 Office 渲染，改用下列顺序，先在新目录 build，再将该稿导出到 /app/output/presentation.pdf，最后 check。修改计划后重建并重新导出。

    python "$S/present.py" build job.json
    python "$S/present.py" check job.json
    python "$S/preview.py" /app/output/presentation.pdf pages /app/output/presentation.pptx

对照 binding.json、checks.json 与每页预览，核对字体替换、字号、遮挡、裁切、图例、单位、页脚及时间。交付 plan.json、claim-source.json、changes.json、time.json 和真实成品。按工单填 status、editable_source、export_artifact、content_map、compliance_checks、exceptions 等实际字段。finish 自动沿用 case_id 的值和类型。若要求其他文件名，核验完成后同步修改路径。

参考 [PptxGenJS](https://github.com/gitbrent/PptxGenJS) 的母版与占位符约定及 [python-pptx](https://github.com/scanny/python-pptx) 的布局接口，将版式选择、源对象映射和成品回读分开核验。
