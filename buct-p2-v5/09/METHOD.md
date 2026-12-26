# 先明确新建或修改

新建从目标模板开始。核实样张可移除后才开启 replace_sample_slides。把结论写成标题，用讲稿说明依据及边界。

    {"mode":"create","template":"/input/artifacts/target-template.pptx","replace_sample_slides":true,"count":1,"seconds":50,"pages":[{"role":"结果","claim":"A 组压力为 13 kPa","seconds":40,"source":"/input/paper.pdf","source_page":3,"anchor":"Table 1","layout":1,"slots":{"0":"A 组压力为 13 kPa","1":"表 1，指定测量条件"},"notes":"说明测量条件和不确定性","values":[{"source":"13 kPa","display":"13 kPa"}]}]}

固定页序编辑从起始稿重放最小改动。以下仅演示一页，真实计划含所有页。未授权页的 allowed_shapes 为空，讲稿另行授权。先核实原值唯一，单元格另加 cell 数组，行列从 0 起。

    {"mode":"edit","before":"/input/artifacts/starting-deck.pptx","count":1,"seconds":50,"edits":[{"page":1,"id":2,"old":"12 kPa","new":"13 kPa"},{"page":1,"notes":true,"old":"初步值","new":"复核值"}],"pages":[{"seconds":40,"claim":"实测压力","source":"/input/paper.pdf","source_page":3,"anchor":"Table 1","allowed_shapes":[2],"allow_notes":true,"change":"同步标题与备注","reason":"原表修订"}]}

将原稿用相同渲染器导出，check 加 --old-pdf before.pdf。检查 scope.json 中授权框外的像素和未改页，以及框内每处文字。edit_runs.py 只替换有变化的字符。等长改动保留各文字片段的样式，跨样式变长且边界不明确时先拆分。用完整旧值或含上下文的唯一短语，不能把 3 kPa 当作 13 kPa 的独立值。共享媒体或改页序时单独处理 OOXML 关系，用 deck.py diff 和 slide_id 重建对应表，复查全册。禁止批量替换同名引用。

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

参考 [python-pptx](https://github.com/scanny/python-pptx) 的对象模型，按形状与备注区分修改范围，补充真实导出和前后版对照。


## 生成交付草稿

handoff.py 按公开的演示接口组织 case_id、status、editable_source、export_artifact、content_map、compliance_checks 和 exceptions。状态取自工单，reviewed 仅为格式示例。查看草稿中的页级主张、证据、秒数和模板记录。若字段不同或还有额外要求，先修订再 finish。为保护已编辑的草稿，再次运行时用 --draft 新文件名。成品或输入变更须先重建、重导、重查。文字命中和文件一致性无法证明结论成立，逐页核实材料与可见内容。
