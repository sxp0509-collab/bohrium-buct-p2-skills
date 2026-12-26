# 调用示例与边界

使用 Python 3.10+ 和 Pillow。fontTools 用于查字形覆盖，PNG 缺库时记录未测，SVG 路径需要该库。用 fc-match 或可用字体清单找到真实字体路径。

## 局部 PNG 修订

逐项绑定原文、确认目标、语言、位置与保护区。先看图确认原字，OCR 仅作辅助。专业术语按给定写法，不自行改译。缺确认值时保留原字并列为未决。labels.json 示例

    [{"id":"L1","box":[20,30,210,60],"old":"Temp","new":"温度 Temperature","font":"font.ttf","range":[14,22],"background":"#ffffff","protect":[[0,0,6,60]],"align":"center"}]

按 SKILL.md 替换字体和路径后调用 raster.py。示意输出为 figure.png 与 labels_check.json，后者记录新旧文字、分行、实际字号、字框和像素核验。若独立确认表可用，直接从授权来源整理 approved.json，按 ID 核实全量新旧文字，可附位置。不要从待测计划倒填。

    {"L1":{"old":"Temp","new":"温度 Temperature","box":[20,30,210,60]}}

- box 用原图的左、上、宽、高，单位为像素。protect 为框内局部坐标的禁改矩形列表，例如左侧引线。禁止区域重叠。字形碰到保护区时调整安全框、字号范围或换行。可用 before_sha256 锁定已核实裁区的 RGBA 像素摘要。
- background 限已核实纯色。复杂背景改用 underlay，传入已确认的同尺寸原层或等大修复区。图像模型修复时明确“只编辑指定掩膜，保持其它文字、曲线、线宽、符号及引线位置”。不得凭空补画缺失数据。仅授权删除时 new 为空串并设 delete 为 true，有独立确认表时两边都要注明。
- range 为允许字号闭区间。长词优先按语言和术语边界分行，keep 可写 ["5 ± 2 μm"] 以保护不可拆短语。整体放不下时按授权移动到留白区并保留引线指向。复杂公式、上标和多字体另核字形与基线。
- 保存后重读图像，对照框外像素、框内禁改区及实际字框。相同环境下加 --verify 在临时目录重做并核对两个文件。复核后再按工单补充证据、结果和例外。重做一致无法代替目视校对，特别留意 μ/µ、−/-、±、上下标、空格、阈值、大小写和语言版本。

## 可编辑 SVG

普通水平文字可用 python "$S/labels.py" raw.svg labels.json revised.svg。采用同类计划，id 必须对应具有唯一原文的 text 节点。box 为已排除图元的局部安全范围，SVG 路线不使用 PNG 的背景、protect 或确认表。示意输出为 revised.svg 与 revised.labels.json。外部 CSS、多样式 tspan、旋转和父级变换需单独处理。按交付尺寸重新渲染，逐字复读并确认图例与对象对应。

参考 [fontTools](https://github.com/fonttools/fonttools) 的字体映射和 [Pillow](https://github.com/python-pillow/Pillow) 的字形测量方法，分别检查字符覆盖、实际墨迹与允许范围。
