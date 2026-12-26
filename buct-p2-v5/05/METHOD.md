# 操作与核验

适用静态 SVG，Python 3.10+。默认只需标准库。预览选项使用 PyMuPDF，环境缺失时省略该选项，改用工单指定的渲染器。

## 分清原件与可改区域

先对照 inventory.json、工单和图稿，逐图登记阶段、对象含义与数量、现用素材、朝向、边的起止点和锁定部分。指定母素材按原件复用，样式从真实参考提取。没有对应关系时保留原稿并列出缺口。重复图元若承担不同科学含义，分别绑定。

仅对授权区域调用实际图像工具。可传入下列简短指令，并替换角色。

> 按参考图的笔触和配色，在掩膜内更新指定对象，保留母素材的内部结构、数量和朝向。锁定其它图元、箭头两端和全部标注，不新增文字。返回与原画布对齐的局部结果。

检查尺寸、数量和层级，掩膜外从原件合回。模型偏离时缩小区域重试。核准的 PNG 可放入已有 image 槽。需要可编辑稿时保留原始图层及文本，交付中说明处理范围。

## 最小调用

假设输入有 series_a.svg，内含 id 为 slot1 的专用图标组和 data-role 为 label 的文字，以及带 viewBox 的静态图标 cell.svg。plan.json 示例

    {"roles":{"label":{"fill":"#103060","font-size":14}},"auto_roles":true,"all_series":true,"assets":{"cell":"cell.svg"},"figures":{"series_a.svg":{"placements":[{"id":"slot1","asset":"cell","stage":"接种","box":[5,6,40,40]}],"counts":{"cell":1}}}}

按 SKILL.md 运行 compose.py。示意输出有 series_a.svg、mapping.json、style-plan.json，指定 --png-scale 2 时另有 series_a.png。mapping 记入规则来源摘要、素材文件与摘要、阶段及实例。stage 缺失依次采用 data-stage 和槽 ID，交付前核实其含义。源文件名相对输入目录。复用时保持相对路径与同一批准素材，替换各图实例和坐标。

- box 是槽内局部坐标的左、上、宽、高。新增获准对象用新 id 和 add 为 true。counts 仅统计本次放置。禁止用图标覆盖含文字、连线或定义的组。all_series 要求覆盖全部 series_*.svg，未改页用空对象。
- 每幅图可另给 edits 数组。示例为 [{"id":"t1","role":"label","old":"A","new":"B"}]。原文须精确一致。替换 image 时使用 [{"id":"slot2","role":"image","asset":"icon.png"}] 并在 roles 中声明 image 为空对象。没有 id 时按清单 index 指定。只调样式时无需 assets 或 placements。
- 使用新空目录生成。相同环境、原件、计划及选项加 --verify 在临时目录重做，逐文件比较预期交付件。若失败先检查源、样式、计划或成品是否变化。核验范围不含额外文件。若需重命名或另行渲染，先复核工作副本，再按最终名称检查交付清单。

## 最后看图

逐图按实际交付尺寸检查，尤其留意渐变、字体替代、遮挡及带变换的组。脚本仅在坐标明确时拒绝整框位于画布外，结构一致无法证明视觉一致。复杂 CSS、外部引用及特殊路径须独立核对。提交前再核实数量、对象、可见文字、方向、素材来源、工具与例外。参考 [SVGO](https://github.com/svg/svgo) 对局部标识符的隔离方法，重用图标时同步更新内部引用。
