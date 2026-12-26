# 方法与调用

## 确定源证据和讲解顺序

Python 3.10+，依赖 python-pptx、Pillow、lxml。PDF 图版和预览依赖 PyMuPDF，自动导出使用 LibreOffice。先 probe 检查环境，按工单选择可用工具。相对路径从 job.json 所在目录计算。

paper.py 在 source/index.json 列出候选图注，p0001.json 与同名 PNG 展示各文本块和对应纸面。逐页看图，区别图注、正文引用、示意图和实验结果。扫描页用实际渲染和 OCR，复核后将文字存为 UTF-8 并保留原页映射。若缺 PyMuPDF，可用 office.py pages 借助 pdftotext，图像改用经核实的现有文件。材料为文本时直接填 source，source_page 取 1。加密文件须取得可读副本。

先概括论文新贡献及最强限制，再从受众视角决定背景和方法要讲到哪一步。结果页的标题写有条件的判断。正文给出关键对照、单位、误差含义和样本量。备注说明先看哪个面板、哪些解释仍属推断、下一页如何推进。引用他人结果写清归属。每页保留 role、claim、anchor、limits 和秒数，可补 attribution、conditions、panel、transition、change 和 reason。卡片不直接替代原文核实。

## 单页接口示例

以下为演示数据。在实际工单中按指定页数扩展 pages，核对所有源页、模板索引和数字。仅在可移除模板样张时设置 replace_sample_slides。

    {"paper":"/input/paper.pdf","template":"/input/artifacts/target-template.pptx","replace_sample_slides":true,"count":1,"seconds":50,"pages":[{"role":"结果","claim":"20 °C 下测得 13 kPa","source_page":3,"anchor":"Pressure was 13 kPa","limits":"仅两只传感器","seconds":45,"layout":3,"slots":{"0":"20 °C 下测得 13 kPa","1":"图 10A，配对传感器"},"objects":[{"kind":"picture","slot":2,"caption":"Fig. 10","clip_pt":[40,116,415,324]}],"values":[{"source":"13 kPa","display":"13 kPa"}],"notes":"先指向 A 面板的纵轴，说明两只传感器采用相同标定。这个结果仅适用于所测温度。"}]}

在 SKILL.md 的工作目录运行 python "$S/present.py" run job.json。示意输出为一页 presentation.pptx、真实导出的 presentation.pdf 和时间记录 [{"page":1,"seconds":45,"end":45}]。可用每页 source 覆盖 paper。物理页从 1 起算，master 和 layout 从 0 起算，slot 为真实占位符 idx。总秒数是上限，另查是否达到工单要求。只有明确免讲稿时才将 require_notes 设为 false。

clip_pt 取 PDF 预览中左、上、右、下四个磅坐标，保留比例尺、误差线、面板编号及完整坐标轴。caption 取同一物理页可提取的图注片段。核对图注和框选区域之间的实际关系。含公式或扫描图且无法定位文字时，改用 picture 的 path 指向核实后的原图。图像等比放置，只有对象整体可编辑。若模板缺占位符，对象可指定 rect_pt 为左、上、宽、高四个磅值。

有原生文字占位符时直接填写 slots。允许给空白版式加框时，将 slots 设为 {}，在 objects 中为标题和正文分别加 text。rect_pt 取自模板允许的区域，字号遵循工单。可补 font 和 bold。避免压住页脚，换行后看实际导出有无截断。禁止加框的模板若无合适版式，记录冲突。

    {"kind":"text","rect_pt":[35,27,655,73],"text":"20 °C 下测得 13 kPa","font_pt":29,"bold":true}

有原始数据时可选可编辑表格或图表，替换 objects 内的一项。缺测不填零。保留误差和统计口径，不从截图推算精确数字。

    {"kind":"table","slot":2,"rows":[["组","压力"],["A","13 kPa"]],"font_pt":18}
    {"kind":"chart","slot":2,"type":"column","categories":["A","B"],"series":{"测量值":[4,7]},"unit":"cm"}

## 正文和图版不在同一页

页面 source_page 用主张所在页。假设结果在第 3 页，图 10 在第 5 页，且第 5 页有两张图。按源页索引和预览复核后填写图片对象。此处数字仅说明字段。

    {"kind":"picture","slot":2,"caption":"Fig. 10","source_page":5,"caption_block":8,"clip_pt":[42,317,408,492]}

caption_block 取索引中的 block，含义是文本块编号。可省略，多个图注候选时优先给出。图版另有来源文件时再填图片 source。脚本核对图号和块编号，记录原页、裁框、图注位置和文件摘要。另一图注更近或只在正文命中时会提示 review。跨栏图、组合图及图注换页必须目视比对。用可信原图 path 处理无法直接定位的例外。

同页多组相似读数时，在 values 每项补 context，选一段包含组名、条件和数字的连续原文。核对源句、页码和实际导出显示值，单位或精度变化须有 reason。

    {"source":"13 kPa","display":"13 kPa","context":"Pressure was 13 kPa at 20 C."}

## 交付与复核

外部渲染时先运行 python "$S/present.py" build job.json，再将成品 PPTX 实际导出为同目录同名 PDF，最后运行 python "$S/present.py" check job.json。源文件或计划变化后重建并重导。

用 speaker-notes.json 逐页试讲。它从成品回读标题和备注，附起止秒数、转场与原文定位。按要求删减重复解说，若需对比两个结果，先说明各自分母和对照。检查 plan.json、claim-source.json、binding.json、time.json、changes.json 和 checks.json。核实原文、图号、对象、讲稿、母版和实际字体，记录渲染器版本。values 换算或舍入时补 reason。图版回读比对嵌入图片摘要，导出框差异超过 2 磅提示复查。讲稿照抄单栏或按顺序拼接页面文字会提示重写。优先补读图线索、限定条件或可追问的证据。

图框吻合时，取 PDF 可见区域和 PPTX 内嵌原图，在白底上缩至 160 × 160 后比较。claim-source.json 的 export_image_check 记录 RGB 平均绝对差和 10 × 10 网格中最大的局部通道平均差。按 0 到 255 计，前者超过 8 或后者超过 38 时提示查看原图。阈值用于排查明显遮挡或替换，无法保证小字、细线和每个数据点无误。分块渲染、透明叠加、复杂公式和字体替换需逐页看预览。文字溢出时先移次要推导到讲稿，保留限定条件和清晰字号。

按案例原字段填写状态、可编辑源、导出件、页级证据、合规检查和 exceptions。finish 沿用 case_id 值及类型。若工单另定文件名，在核验后同步调整路径和必交清单。

参考 [PPTAgent](https://github.com/icip-cas/PPTAgent) 的生成后复核思路，用 [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 定位论文页面，以 [python-pptx](https://github.com/scanny/python-pptx) 操作原生对象，用 [Pillow](https://github.com/python-pillow/Pillow) 比较实际显示区域。
