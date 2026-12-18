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

## 把证据排成讲述顺序

先读全文，做来源索引。PDF 物理页与印刷页分列，图表记录面板、图注、比较条件、单位、样本量和误差定义。逐一核对摘要、正文、补充材料和勘误，区别本文结果和对前人的引述。只有图像时保留原图，不从像素猜出精确数据。可用 PyMuPDF 按页提取文本与图框（可选 pip install pymupdf），检查截屏是否漏坐标、比例尺或面板字母。

按受众先拟一句可支持的结论和一条局限，倒推听众还缺什么。按题目给定页数分配问题与缺口、研究框架和对照、关键结果、证据边界与结论。每个结果页只承担一个可复核判断，把条件直接写进标题或图注。删减次要背景前优先保留必要对照与限制。讲稿注明先看哪条曲线、可讲到什么程度、下一页解决什么问题。核算每页秒数，保留转场时间。

## 调用示例

用空模板作 base，若实际布局 1 含标题 0 和内容 1，可给 plan.json 写入以下演示数据。

    {"append":[{"layout":1,"slots":{"0":"测量条件","1":"两组使用同一时间窗"},"notes":"说明时间窗定义，再引出比较。"}]}

示例输出一页，备注位于演讲者备注区。真实素材需逐条绑定原文。模板已有样张时先检查是否必须保留，获准替换才能用 replace_sample_slides。超出模板容量先精简句子，再重排证据或调整页间分工。验收时分别从主张查来源、从必讲图表查展示页，列出遗漏和未用原因。
## 先查原件，再写稿

用 Python 3.10+ 和 python-pptx 1.0.2、Pillow、lxml（如环境允许可用 pip install python-pptx==1.0.2）运行 python "/skills/weekly-skill/deck.py" inspect deck.pptx > inventory.json。依次读取模板和实际初稿，记录画布、母版、主题、布局、占位符 idx、页码、对象 id、媒体和备注。模板样张只用于辨认设计。读取完整论文、图注、补充材料和任务对受众、页数、时长、语言、必讲和禁止改动项的约定，写出逐项验收表。

建立 page_map，每页记序号、角色、主张、证据文件与页码/章节/图表面板、原文短锚点、数据口径和限制、目标布局、对象 id、备注秒数。按展示顺序复核全稿时长。原图保持比例，标注原图号、单位、坐标与误差说明。数据确凿才重绘。区分作者观察、推断、引用他人成果和示意，冲突并列定位。缺失来源就缩小主张或显式标待核实。备注讲证据、限制和过渡。

## 写入和验收

python "/skills/weekly-skill/deck.py" build base.pptx plan.json final.pptx > after.json，按目标模板的真实索引构造计划。master 和 layout 从 0 开始，slots 的键是占位符 idx，页号从 1 开始。追加页可用 pictures 数组，每项含 path 与 rect_pt（左、上、宽、高，磅），按比例居中。复杂表格、图表、公式、超链接需另用原生对象 API 或保留原有部件，不能把整页截图铺底。修改脚本放在工作区，保存复跑版本。

用 python "/skills/weekly-skill/deck.py" diff base.pptx final.pptx > delta.json 追踪同一文件谱系内的改动。重新打开成品，检查缺图、隐藏页、备注、可编辑文字、越界、字体替换和总页数。用 LibreOffice 的 soffice -env:UserInstallation=file:///app/work/lo --headless --convert-to pdf --outdir /app/output final.pptx 或案例提供的真实渲染器导出。逐页栅格化，查看标题、注释、页脚、重叠、裁切和单位字形。把 PDF 文本、页数与 page_map 核对，修复后重导整册。XML 指纹差异可能仅是序列化变化，组内坐标和旋转框必须看渲染图。无渲染器时交代未验证的页，不宣称通过。交付 PPTX、真实预览、证据表、逐页变更与例外、版本和运行记录。

## 调研与复用

星数为调研时的记录。

[HKUDS/Paper2Slides](https://github.com/HKUDS/Paper2Slides)（3,881 ★）、[scanny/python-pptx](https://github.com/scanny/python-pptx)（3,614 ★）。Paper2Slides 按来源组织材料，python-pptx 提供可编辑对象。先立逐页证据卡，再实际写入占位符和备注，逐页反查图号。 依赖以运行环境为准。调整字段或更换材料后先复跑最小示例，再用实际输入验证。
