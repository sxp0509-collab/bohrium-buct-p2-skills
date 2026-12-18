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

## 把改动范围写到对象

先判断是新建还是编辑。有起始稿且要求编辑时从其副本开始，保留不可变原件、版本号与文件指纹。把指令拆成页码、slide_id、shape_id、原值、目标值、来源、可联动项、锁定项和验收动作。检查标题相似、图号重复、隐藏页及节标题导致的页码错位。新增内容只用论文或指定材料，保留对照、条件和不确定性。新建时沿用真实模板的布局和备注，按“问题、证据、解释、限制”安排页序。

## 调用示例

若第 2 页形状 7 的单个 run 含唯一旧图号，且已核对新图号，plan.json 可写为

    {"edits":[{"page":2,"id":7,"old":"Fig. 3","new":"Fig. 4"}]}

示例 diff 仅第 2 页 shapes 出现 7。原文跨 run 时须检查格式边界，重复出现时脚本会拒绝。先从 OOXML 定位跨段范围，保留原 rPr、上下标、超链接、段落和字段。禁止整稿无差别替换。新建页可用 append 数组，每项为 {"layout":1,"slots":{"0":"标题","1":"正文"},"notes":"讲解"}，按实际布局修改。替换共享图片时创建新图片关系并仅切换目标节点，不能覆盖共用二进制部件。图表数据变更要同步图表缓存与工作簿，核对备注和图注，未授权的连带冲突单列。

## 确认未改坏别页

同一渲染器同一尺寸导出前后两版，对齐 slide_id 后对未改页比较整页像素，对改页比较允许区域之外。解释时间字段和抗锯齿差异。对比页序、主题、母版、引用关系、图表和备注。有差异先定位共享依赖，再从原稿重放所需改动。交付一份明确命名的最终版和逐页改动记录，列出请求、实际结果、来源、剩余风险和回滚入口。
## 先查原件，再写稿

用 Python 3.10+ 和 python-pptx 1.0.2、Pillow、lxml（如环境允许可用 pip install python-pptx==1.0.2）运行 python "/skills/weekly-skill/deck.py" inspect deck.pptx > inventory.json。依次读取模板和实际初稿，记录画布、母版、主题、布局、占位符 idx、页码、对象 id、媒体和备注。模板样张只用于辨认设计。读取完整论文、图注、补充材料和任务对受众、页数、时长、语言、必讲和禁止改动项的约定，写出逐项验收表。

建立 page_map，每页记序号、角色、主张、证据文件与页码/章节/图表面板、原文短锚点、数据口径和限制、目标布局、对象 id、备注秒数。按展示顺序复核全稿时长。原图保持比例，标注原图号、单位、坐标与误差说明。数据确凿才重绘。区分作者观察、推断、引用他人成果和示意，冲突并列定位。缺失来源就缩小主张或显式标待核实。备注讲证据、限制和过渡。

## 写入和验收

python "/skills/weekly-skill/deck.py" build base.pptx plan.json final.pptx > after.json，按目标模板的真实索引构造计划。master 和 layout 从 0 开始，slots 的键是占位符 idx，页号从 1 开始。追加页可用 pictures 数组，每项含 path 与 rect_pt（左、上、宽、高，磅），按比例居中。复杂表格、图表、公式、超链接需另用原生对象 API 或保留原有部件，不能把整页截图铺底。修改脚本放在工作区，保存复跑版本。

用 python "/skills/weekly-skill/deck.py" diff base.pptx final.pptx > delta.json 追踪同一文件谱系内的改动。重新打开成品，检查缺图、隐藏页、备注、可编辑文字、越界、字体替换和总页数。用 LibreOffice 的 soffice -env:UserInstallation=file:///app/work/lo --headless --convert-to pdf --outdir /app/output final.pptx 或案例提供的真实渲染器导出。逐页栅格化，查看标题、注释、页脚、重叠、裁切和单位字形。把 PDF 文本、页数与 page_map 核对，修复后重导整册。XML 指纹差异可能仅是序列化变化，组内坐标和旋转框必须看渲染图。无渲染器时交代未验证的页，不宣称通过。交付 PPTX、真实预览、证据表、逐页变更与例外、版本和运行记录。

## 调研与复用

星数为调研时的记录。

[scanny/python-pptx](https://github.com/scanny/python-pptx)（3,614 ★）、[gitbrent/PptxGenJS](https://github.com/gitbrent/PptxGenJS)（6,478 ★）。python-pptx 支持读改已有文件，PptxGenJS 可构建 OOXML 演示。把修改范围缩到指定对象，比较改动前后页面、媒体和备注。 依赖以运行环境为准。调整字段或更换材料后先复跑最小示例，再用实际输入验证。
