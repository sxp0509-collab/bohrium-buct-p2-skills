# 方法、参数与最小示例

## 按实际文件运行

在 /app/work 中执行，下列 S 指 /skills/weekly-skill。按真实输入替换目录、页数与秒数。先用 office.py index /input 读出工单，用 pages 取得 PDF 逐页文字和字体信息。缺 PyMuPDF 时回退到 pdftotext，扫描页另用实际渲染与 OCR。没有可用组合时保留可完成部分和具体缺口。

    S=/skills/weekly-skill
    O=/app/output
    python "$S/office.py" render "$O/presentation.pptx" "$O"
    python "$S/office.py" audit "$O/presentation.pptx" "$O/presentation.pdf" --template /input/artifacts/target-template.pptx --plan map.json --count 8 --seconds 480 > audit.json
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
## 先查原件，再写稿

用 Python 3.10+ 和 python-pptx 1.0.2、Pillow、lxml（如环境允许可用 pip install python-pptx==1.0.2）运行 python "/skills/weekly-skill/deck.py" inspect deck.pptx > inventory.json。依次读取模板和实际初稿，记录画布、母版、主题、布局、占位符 idx、页码、对象 id、媒体和备注。模板样张只用于辨认设计。读取完整论文、图注、补充材料和任务对受众、页数、时长、语言、必讲和禁止改动项的约定，写出逐项验收表。

建立 page_map，每页记序号、角色、主张、证据文件与页码/章节/图表面板、原文短锚点、数据口径和限制、目标布局、对象 id、备注秒数。按展示顺序复核全稿时长。原图保持比例，标注原图号、单位、坐标与误差说明。数据确凿才重绘。区分作者观察、推断、引用他人成果和示意，冲突并列定位。缺失来源就缩小主张或显式标待核实。备注讲证据、限制和过渡。

## 写入和验收

python "/skills/weekly-skill/deck.py" build base.pptx plan.json final.pptx > after.json，按目标模板的真实索引构造计划。master 和 layout 从 0 开始，slots 的键是占位符 idx，页号从 1 开始。追加页可用 pictures 数组，每项含 path 与 rect_pt（左、上、宽、高，磅），按比例居中。复杂表格、图表、公式、超链接需另用原生对象 API 或保留原有部件，不能把整页截图铺底。修改脚本放在工作区，保存复跑版本。

用 python "/skills/weekly-skill/deck.py" diff base.pptx final.pptx > delta.json 追踪同一文件谱系内的改动。重新打开成品，检查缺图、隐藏页、备注、可编辑文字、越界、字体替换和总页数。用 LibreOffice 的 soffice -env:UserInstallation=file:///app/work/lo --headless --convert-to pdf --outdir /app/output final.pptx 或案例提供的真实渲染器导出。逐页栅格化，查看标题、注释、页脚、重叠、裁切和单位字形。把 PDF 文本、页数与 page_map 核对，修复后重导整册。XML 指纹差异可能仅是序列化变化，组内坐标和旋转框必须看渲染图。无渲染器时交代未验证的页，不宣称通过。交付 PPTX、真实预览、证据表、逐页变更与例外、版本和运行记录。

## 调研与复用

星数为调研时的记录。

[gitbrent/PptxGenJS](https://github.com/gitbrent/PptxGenJS)（6,478 ★）、[scanny/python-pptx](https://github.com/scanny/python-pptx)（3,614 ★）。PptxGenJS 显式配置母版，python-pptx 可从现有布局建页。以目标文件为容器，核对每页布局关系、母版与主题指纹，记录回退。 依赖以运行环境为准。调整字段或更换材料后先复跑最小示例，再用实际输入验证。
