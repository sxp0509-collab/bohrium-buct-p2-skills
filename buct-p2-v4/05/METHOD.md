# 按图绑定和验证

## 先确认原件

Python 3.10+。sync.py 读取指定目录下的 series_*.svg 及同目录规则、素材表和术语表。按工单映射真实字段，记录源文件、对象语义、实例 ID、节点数、箭头端点、参考色与锁定区。原稿和输入清单冲突时保留证据并注明。对给定素材直接复用，避免让模型重绘同一对象。

调用可用图像编辑模型时注明每张输入图的角色。例如“只修改指定区域中的目标图标，沿用参考图的笔触和光照。保留全部文字、节点数量、朝向与箭头端点，不新增装饰。”仅复用已核准的局部结果。工具不可用时说明替代实现和限制，不能声称使用过模型。

## 配置现有图稿

compose.py 与 sync.py 只需标准库。根据 inventory.json 中实际 ID 编写 plan.json。下面给定一个专用图标组 tube1 和标签 t1，局部矩形以左、上、宽、高表示。

    {"roles":{"label":{"fill":"#103060","font-size":14}},"assets":{"tube":"tube.svg"},"figures":{"series_a.svg":{"edits":[{"id":"t1","role":"label"}],"placements":[{"id":"tube1","asset":"tube","box":[5,6,40,40],"check_color":"#416a88"}],"counts":{"tube":1}}}}

- figures 列出所有应交图，未修改的图用空对象。需要覆盖整个目录的系列图时，顶层增设 all_series 为 true。auto_roles 为 true 时，按匹配的 data-role 统一样式。只给已批准更名的普通文本提供 old 和 new。无 ID 可用清单 index。
- placements 替换专用 g 组内的图元，存在变换时按组的局部坐标填写。获准新增时在该项设 add 为 true 并给新 ID。counts 只计本轮放置，需另清点原有对象。图标应是带 viewBox 的静态 SVG，内联样式，引用自包含。复用时重命名定义及内部引用。文字、连线或外部样式与图标混在同一组时先拆分，保留原始拓扑。
- 普通 image 槽可在 edits 用 asset 指向同目录 SVG 或 PNG，role 对应 roles 中的样式对象。此路径嵌入原件，显示取决于渲染器。新建简单直连图可另用 series.py，配置示例见下文。

## 检查交付件

用空目录作为输出。compose.py 生成处理后图稿、style-plan.json 和 mapping.json。核对最终视图和实例数量。样式变更时先更新同一配置，增补图沿用角色和素材键。随交付保留原目录相对路径所需的授权素材。

inspect_series.py 回读上述目录，比较输入、素材、输出摘要及实例绑定。默认用 PyMuPDF 和 Pillow 预览，对每个 placement 临时单独移除再渲染。inspection.json 的 visible_pixels 为两幅图真正不同的像素数。零值可能源自遮挡、出界、重叠或渲染器限制。可选 check_color 要求受影响区域至少有一个像素的 RGB 三通道各与指定实色相差不超过 8。只对确有实色填充的对象设置。它不能证明全部色彩正确。若有渐变、箭头、外部字体或 CSS，在目标渲染器对照原件检查，不能只看预览。--scale 0 不生成预览，须另做渲染。

新建图仅在工单要求且几何和连线明确时执行 `python /skills/weekly-skill/series.py figures.json work`。简单素材要求 viewBox、内联基础几何，使用 currentColor 标明可改色区。figures.json 示例为一节点图。

    {"style":{"font":"Arial","pt":14,"ink":"#222222","edge":"#333333","line":2,"palette":{"a":"#0072B2"}},"assets":{"a":"a.svg"},"figures":[{"name":"panel.svg","size":[120,90],"count":1,"nodes":[{"id":"n1","asset":"a","center":[60,32],"size":[40,40],"label":"A","baseline":75}],"edges":[]}]}

## 方法参考

[svg/svgo](https://github.com/svg/svgo)（调研时 22,879 ★）。参考其 SVG 标识符隔离与分步处理思路，合成后另以局部渲染差异检查可见性。
