# 方法与示例

## 从真实起始稿迁移

先对源稿与模板分别执行 deck.py inspect。源稿对象看 id，模板看 master_index、layout_index 和占位符 idx。下列 move.json 示例从源稿第 1 页取形状 2、3 的文字，放入模板指定布局的占位符 0、1，形状 4 是原图。仅在允许清空模板样张时启用 replace_sample_slides。

    {"replace_sample_slides":true,"pages":[{"from":1,"master":0,"layout":3,"slots":{"0":2,"1":3},"pictures":[{"id":4,"slot":2}]}]}

迁移工具保留普通文字与段落级别、讲稿、原图字节和比例。图片按 slot 的边界居中等比放置为可编辑图片，或用 rect_pt 给定左、上、宽、高。脚本回读目标各页占位符、文本、主题、母版、布局与媒体摘要。逐个处理 review 中未映射的对象或页。链接、公式、复杂格式、裁切图片和原生图表需要专门迁移。只有 review 已逐项解决并重新验证才可声明完整。

## 按实际文件运行

在 /app/work 中执行，下列 S 指 /skills/weekly-skill。按真实输入替换目录、页数与秒数。先用 office.py index /input 读出工单，用 pages 取得 PDF 逐页文字和字体信息。缺 PyMuPDF 时回退到 pdftotext，扫描页另用实际渲染与 OCR。没有可用组合时保留可完成部分和具体缺口。

    S=/skills/weekly-skill
    O=/app/output
    python "$S/office.py" render "$O/presentation.pptx" "$O"
    python "$S/records.py" map.json --template /input/artifacts/target-template.pptx --count 8 --seconds 480
    python "$S/preview.py" "$O/presentation.pdf" pages "$O/presentation.pptx"

render 需要 LibreOffice，缺少时调用平台真实 Office 渲染器。map.json 按页排列，完整列出所有页。下例是一条记录。

    [{"page":1,"claim":"本文报告的研究设计","source":"/input/paper.pdf","source_page":3,"anchor":"Study design","seconds":45,"allowed_shapes":[]}]

source 支持 PDF 或纯文本，PDF 页码从 1 起。逐页人工确认主张得到该处支持，原文命中只能帮助定位。无来源的过渡页写明理由。编辑同一份稿时加 --before 起始稿路径，allowed_shapes 为允许变化的对象 ID，空数组保护全页。迁移到不同文件时用源页映射单独核内容。review 提示需看原稿、XML 或渲染图，errors 提示计数、时间或越权修改等明确问题。最终字段按真实工单另行组织。

## 先盘点两册

以目标模板副本建稿。把源文件每页拆为标题、正文层级、原生图表/表格、图片、公式、证据脚注与讲稿，记录对象 ID 及原始比例。目标文件按母版分组，记录布局索引、对象类型、占位符 idx、可用边界、主题字体、徽标和页脚安全区。存在重名布局时用 master、layout 索引和指纹联合定位。封面、章节、单图、对照、结论分别选语义与容量匹配的布局，保留逐页对应表。

## 调用示例

当目标模板的样张已确认可移除，实际第一个母版的布局 0 有相应占位符，可使用以下输入。

    {"replace_sample_slides":true,"append":[{"master":0,"layout":0,"slots":{"0":"研究问题","1":"条件与范围"},"notes":"引出假设"}]}

示例输出一页并继承目标布局。仅对可丢弃的简单样张启用清除，复杂自定义放映或节引用先查关系。不能跨文件复制整张幻灯片 XML 或把原稿当成背景。标题和正文写入真实占位符，移除冲突的局部样式但保留科学上标及特殊字形。图表和公式按类型重建，重连嵌入资源，图注、备注和出处同步迁移。图片用最小缩放比等比容纳，禁止拉伸。溢出按去冗、换布局、重排、允许时拆页的顺序处理，不能通过删单位、删结论限定词或无限缩字解决。

## 全册交叉核验

逐页核对最终 layout_hash、master_hash、themes 与目标布局清单及页面尺寸，检查占位符 idx 和直接格式覆盖。模板和源稿的 slide_id 可能相同，跨文件比较用人工建立的源页到目标页映射。按映射核对所有标题、数值、符号、图号、页脚、原图比例及备注。逐页记录继承、替代字体、重排原因和未解决项，包含封底与附录。

## 演讲时间和原文校验

制作 map.json，每页一项。记录 role、claim、source、source_page、anchor、limits、seconds、change 和 reason。可加 values，例如 [{"source":"13.04 kPa","display":"13 kPa","reason":"按工单取整数"}]。source_page 使用 PDF 的物理页码，纯文本从第 1 页定位。按实际工单替换页数和秒数。

    python /skills/weekly-skill/records.py map.json --count 8 --seconds 480 --out /app/output

编辑同一稿件加 --before，套模板加 --template。命令从已有 presentation.pptx 和 presentation.pdf 回读，写出 plan.json、claim-source.json、time.json、changes.json、checks.json。核对数值、单位、图表面板、原文和页序。文字命中不能证明语义正确，图中数值必须看图。按契约填写 editable_source、export_artifact、content_map、compliance_checks、exceptions 和实际状态。若文件名不同先在工作区适配。

依赖 Python 3.10+、python-pptx 1.0.2、Pillow、lxml，页面栅格复查需要 PyMuPDF。用 python /skills/weekly-skill/deck.py build base.pptx plan.json /app/output/presentation.pptx 从真实基底建稿。master 和 layout 从 0 起算，slots 键是实际占位符 idx。可选 pictures 中的每一项含 path 与 rect_pt（左上位置及宽高，单位为磅）。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[gitbrent/PptxGenJS](https://github.com/gitbrent/PptxGenJS)（调研时 6,486 ★）。参考母版中按角色绑定占位符的方法，按真实目标模板索引重建页面。
