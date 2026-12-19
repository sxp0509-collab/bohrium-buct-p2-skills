# 方法与示例

## 只改指定单元格或讲稿

deck.py build 的 edits 支持指定表格单元和讲稿。页码从 1 开始，表格行列从 0 开始。先用 deck.py inspect 核对对象 ID，原值必须唯一。示例为对同一页作两处授权的修订。

    {"edits":[{"page":2,"id":4,"cell":[1,1],"old":"12 kPa","new":"13 kPa"},{"page":2,"notes":true,"old":"初步值","new":"核实值"}]}

固定页序编辑使用下面的比对。先在同一渲染器中导出两份真实 PDF。在 map.json 每页声明 allowed_shapes，允许更改讲稿时另设 allow_notes 为 true。未授权修改的页用空数组。可用 expected_shapes 指定应出现差异的对象。

    python /skills/weekly-skill/scope.py before.pptx presentation.pptx map.json --pdf before.pdf presentation.pdf > scope.json

scope.py 的像素比较使用 PyMuPDF 与 Pillow。查看结构、媒体、讲稿及对象原始边界外的像素变化。授权对象内部仍需逐字检查。新增或重新排序时用 deck.py diff 并按 slide_id 重新建立映射。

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

## 把改动范围写到对象

先判断是新建还是编辑。有起始稿且要求编辑时从其副本开始，保留不可变原件、版本号与文件指纹。把指令拆成页码、slide_id、shape_id、原值、目标值、来源、可联动项、锁定项和验收动作。检查标题相似、图号重复、隐藏页及节标题导致的页码错位。新增内容只用论文或指定材料，保留对照、条件和不确定性。新建时沿用真实模板的布局和备注，按“问题、证据、解释、限制”安排页序。

## 调用示例

若第 2 页形状 7 的单个 run 含唯一旧图号，且已核对新图号，plan.json 可写为

    {"edits":[{"page":2,"id":7,"old":"Fig. 3","new":"Fig. 4"}]}

示例 diff 仅第 2 页 shapes 出现 7。原文跨 run 时须检查格式边界，重复出现时脚本会拒绝。先从 OOXML 定位跨段范围，保留原 rPr、上下标、超链接、段落和字段。禁止整稿无差别替换。新建页可用 append 数组，每项为 {"layout":1,"slots":{"0":"标题","1":"正文"},"notes":"讲解"}，按实际布局修改。替换共享图片时创建新图片关系并仅切换目标节点，不能覆盖共用二进制部件。图表数据变更要同步图表缓存与工作簿，核对备注和图注，未授权的连带冲突单列。

## 确认未改坏别页

同一渲染器同一尺寸导出前后两版，对齐 slide_id 后对未改页比较整页像素，对改页比较允许区域之外。解释时间字段和抗锯齿差异。对比页序、主题、母版、引用关系、图表和备注。有差异先定位共享依赖，再从原稿重放所需改动。交付一份明确命名的最终版和逐页改动记录，列出请求、实际结果、来源、剩余风险和回滚入口。

## 演讲时间和原文校验

制作 map.json，每页一项。记录 role、claim、source、source_page、anchor、limits、seconds、change 和 reason。可加 values，例如 [{"source":"13.04 kPa","display":"13 kPa","reason":"按工单取整数"}]。source_page 使用 PDF 的物理页码，纯文本从第 1 页定位。按实际工单替换页数和秒数。

    python /skills/weekly-skill/records.py map.json --count 8 --seconds 480 --out /app/output

编辑同一稿件加 --before，套模板加 --template。命令从已有 presentation.pptx 和 presentation.pdf 回读，写出 plan.json、claim-source.json、time.json、changes.json、checks.json。核对数值、单位、图表面板、原文和页序。文字命中不能证明语义正确，图中数值必须看图。按契约填写 editable_source、export_artifact、content_map、compliance_checks、exceptions 和实际状态。若文件名不同先在工作区适配。

依赖 Python 3.10+、python-pptx 1.0.2、Pillow、lxml，页面栅格复查需要 PyMuPDF。用 python /skills/weekly-skill/deck.py build base.pptx plan.json /app/output/presentation.pptx 从真实基底建稿。master 和 layout 从 0 起算，slots 键是实际占位符 idx。可选 pictures 中的每一项含 path 与 rect_pt（左上位置及宽高，单位为磅）。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[scanny/python-pptx](https://github.com/scanny/python-pptx)（调研时 3,618 ★）。使用原生对象、单元格和备注接口，按对象边界复查渲染结果。
