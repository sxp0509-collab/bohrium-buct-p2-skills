# 方法与示例

## 为一组图复用同一个矢量图标

使用 Python 3.10+。对原 SVG 批量套用已核实的 data-role 样式。将指定的母素材按比例放入已有空组或专用图标组。示例 plan.json 如下。

    {"roles":{"label":{"fill":"#103060","font-size":14}},"auto_roles":true,"assets":{"cell":"cell.svg"},"figures":{"series_a.svg":{"placements":[{"id":"slot1","asset":"cell","box":[5,6,40,40]}],"counts":{"cell":1}}}}

box 是父组局部坐标中的左、上、宽、高。原组若带变换，位置按变换前坐标填写。获准新增时另写 add 为 true 与新 id。counts 只统计本轮 placements。需覆盖全部 series_*.svg 时设顶层 all_series 为 true。可按图加 edits，格式同 sync.py。图标应有 viewBox 和内联静态属性，渐变引用自动加前缀。组内有标签、箭头或外部引用时先检查对象边界。输出目录需为空，保留 style-plan.json、mapping.json 与原始授权素材。复用新图时检查 slots、计数、坐标及渲染结果。

## 按实际文件运行

sync.py 仅需 Python 3.10+ 标准库。命令中的目录应直接含 series_*.svg 及同目录规则。读取 inventory.json，匹配角色与唯一 id，无 id 时可使用该清单的 index。patch.json 最小结构为

    {"roles":{"stage":{"fill":"#124560","font-size":16},"asset":{}},"figures":{"series_a.svg":[{"id":"t1","role":"stage","old":"A","new":"B"},{"id":"slot","role":"asset","asset":"icon.svg"}]}}

仅在获准改字时写 old/new。资产路径相对输入目录，已有 image 槽按比例嵌入 SVG 或 PNG。逐图列出全部待交文件，未改的图用空数组，每个元素合并成一次操作。mapping.json 记录样式、实例和文件摘要。修改后验证基础几何与箭头，外部 CSS、tspan 和复杂遮挡仍需另查，随稿保留引用资产。

## 确认图稿里什么可以变

为每幅图分别列原文件、画布、阅读方向、阶段、对象类型和数量、实例 ID、坐标、连线起终点、箭头、图例、锁定文字和禁止改动区。把每个实例绑定到题目授权的素材 ID，记录原文件哈希。按明确要求、已确认参考样式、现有图的顺序解决样式选择。不能因形似互换不同科学对象。先核对单幅，再跨图汇总。

## 局部生成，统一复用

查实际生图工具及输入权限。把原图、参考图和指定素材按角色分别传入，明确每张图的职责。对必须沿用的现成素材直接复用。用可用的图像编辑模型仅处理允许变动的对象或局部，锁定区从原件复合回去。可据实填写下列调用说明。

> 以指定参考图确定笔触、投影与色阶。在标出的区域内呈现给定对象，保持朝向和内部结构。画布、节点数、箭头两端、其它对象与全部给定标注保持原状。返回与原画布对齐的局部结果，禁止新增文字、连接和装饰。

每个角色只确认一个母素材，保留版本、来源与真实调用记录。对新增图复用同一母素材和样式值。若模型改变数量、方向或细节，丢弃受影响区域，缩小掩膜重做。不要重绘整组。没有模型就如实标明，按允许范围做确定性矢量合成，说明未完成的模型步骤。

## 可编辑合成

简单直连图可用 Python 3.10+ 标准库 python "/skills/weekly-skill/series.py" figures.json output。最小示例的 a.svg 为自制资源，内容为 <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><circle cx="10" cy="10" r="9" fill="currentColor"/></svg>。配置示例如下。

    {"style":{"font":"Arial","pt":14,"ink":"#222222","edge":"#333333","line":2,"palette":{"a":"#0072B2"}},"assets":{"a":"a.svg"},"figures":[{"name":"panel.svg","size":[120,90],"count":1,"nodes":[{"id":"n1","asset":"a","center":[60,32],"size":[40,40],"label":"A","baseline":75}],"edges":[]}]}

示例生成 panel.svg 与 mapping.json，n1 引用 a。坐标、字号 pt 键都按 SVG 用户单位给出。边用有序对数组。仅支持带 viewBox 的内联简单图元，currentColor 对应可改色区，固定色保留。复杂路径、渐变、原图背景或模型生成的位图应保留原图层，在副本上局部替换对象，前缀化 ID 并修正引用，嵌入实际资源。不得把示例布局套到原图。

用实际 SVG 渲染器如 Inkscape 或 CairoSVG 导出指定尺寸 PNG，打开逐图检查节点中心、箭头尖端、文字、层次、空白和方向。与输入清单双向逐个核对，防止节点在 XML 中存在却未显示。映射中补上阶段、素材来源和相对路径、锁定项、偏差及修复说明。交付全系列、预览、可复用母素材和配置，避免外部断链。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[svg/svgo](https://github.com/svg/svgo)（调研时 22,879 ★）。借鉴 SVG 标识符隔离机制，让多次嵌入同一素材时的局部引用互不干扰。
