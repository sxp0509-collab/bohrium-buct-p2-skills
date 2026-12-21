# 科研标签修改方法

## 先锁定字符和位置

按原图逐项记录 ID、旧文、新文、语言、可更改区域和禁改对象。不能根据提示语所用语言擅自翻译。OCR 只用于辅助，逐字符对照给定术语和公式。区别希腊字母 μ 与微符号 µ、数学负号 − 与连字符 -。未确认的旧值或译法保留并说明。

PNG 主流程用 Python 3.10+、Pillow 10+，可用 fontTools 4+ 核对字体覆盖。用 fc-match 或实际字体资源定位字体文件。labels.json 示例为数组。

    [{"id":"L1","box":[20,30,220,80],"old":"Diameter","new":"直径 5 ± 2 μm","keep":["5 ± 2 μm"],"font":"font.ttf","range":[14,24],"background":"#ffffff","fill":"#151515","align":"center","protect":[[0,0,4,80]]}]

box 为整图的左、上、宽、高，单位是像素。protect 为框内局部坐标的禁止编辑矩形列表。mask 可指定原图大小或框大小的黑白图，白色区域允许编辑，黑色保护。range 是最小和最大像素字号。keep 中的词组须与 new 完全相同，自动换行时保持整组。可按确认表中的换行组织双语，保留所有限定词。设置 delete 为 true 且 new 为空串才删除标签。

若有独立确认表，将原表按 ID 转写为 approved.json 后追加 --approved approved.json。逐个核对目标集、old、new 和可选 box。删除另需确认表明确给出 delete 为 true。避免从排版计划复制一份自证准确。

    {"L1":{"old":"Diameter","new":"直径 5 ± 2 μm","box":[20,30,220,80]}}

## 获得可核实的底图

传给可用图像模型原件和准确掩膜，注明“仅修复掩膜内原标签背景，保留全部箭头、图元与其他标注，不新增内容”。只采纳核实的底图。复杂背景去掉 background，改用 underlay 指向与原图或局部框同尺寸的修复图。原图含被遮挡曲线时应查原始图层，无法确认则标明未解决。未使用生图工具时如实记录替代处理。

## 核对实际结果

脚本按真实字体从大到小测量字宽和行高。文字落入保护区、超出边界、框相互覆盖、给定词组放不下时会停止。调整授权范围内的位置或字号，不可擦除引线或删减文字。重开 PNG 比较原件和成品，核对 changed_outside_mask、changed_outside_boxes、逐标签墨迹边界和 special_characters 中的码位。码位来自排版字符串，仍须目视复读成品，确认上下标、复杂公式、字形和语言版本。

对普通水平 SVG 使用 `python /skills/weekly-skill/labels.py raw.svg labels.json revised.svg`。ID 必须对应唯一的 text 元素，old 需精确匹配，box 和字号使用局部坐标。脚本回读字符及非目标节点，需要 fontTools。复杂 tspan、旋转、外部样式和多层公式按原图层单独处理。按工单渲染并提交实际所需格式。

## 方法参考

[fonttools/fonttools](https://github.com/fonttools/fonttools) 和 [python-pillow/Pillow](https://github.com/python-pillow/Pillow) 用于覆盖和排字测量。参考 [Tesseract](https://github.com/tesseract-ocr/tesseract) 的局部识别思路，以对照表和原图作为最终依据。
