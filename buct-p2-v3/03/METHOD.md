# 方法与示例

## 从原始点到成品

table.py 可以接收 --width 毫米、--dpi、--xlog、--ylog、--font 字体文件、--facet。默认每点一条观测，点重叠只记数，不合并。fig/plot-data.csv 保存行号或 ID、组别、横纵坐标和面板。caption.md 是依据实际绘图数据生成的图注草稿。marks.json 记录编码、轴界、点位、重叠数、图件摘要、像素和 PDF 检查。输出需要 Matplotlib 3.7+、NumPy、Pillow，PDF 字体与边界复核可用 PyMuPDF 1.24+。

遇到组数超过五个或类别名很长时分面共用尺度。打印预览过密就调整宽度、换行或分版，不把数值改成易画的形式。多组分布另用 groups.py 的四分位图，文件名为 groups.png、groups.pdf、groups-marks.json。

## 按实际文件运行

分组命令接收 UTF-8 CSV、TSV 或只读 SQLite。--table 为实际表名，--other-table 指另一数据库表名，--against 只比较所选 ID、分组和测量列，保留重复次数与文本前导零，其他列另核。查看 analysis.csv 和 analysis.json 中的原值、排除原因、单位、输入摘要与分母。字典中的非空缺测码须预先处理。每次使用新的 --out 目录。数据集版本以实际附件为准，不按名称写死行数、阈值或组别。

Python 3.10+。描述统计只需标准库，推断依赖 SciPy，画图用 Matplotlib、NumPy 与 Pillow。--test welch 是独立组异方差均值比较，--pairs 仅配合均值检验，给出两两 Welch 检验及 Holm 校正，95% 区间是各自的边际区间。--plot 按组绘制原始点和四分位区间，多组共用量轴分面。分组报告是草稿，最终按工单补齐解释和复核。

## 确认分析集

先看字段字典、版本、单位、行粒度和工单。保存输入哈希、原始行号或稳定主键、脚本、实际命令、包版本、随机种子和规则。若有 SQLite，用 sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)，只做查询，检查 sqlite_master、PRAGMA table_info、空值、主键和重复。确认证据要求用哪份数据。表格与数据库同时出现时比较列映射、记录数和带重复次数的行多重集，记录差异，不能拼成双倍样本。连接前后查一对多倍增、漏配及计数。

列出分析集流向，记录每步输入数、排除数及理由、输出数与未决数。同值观测可来自独立单位，保留无证据删除的行。按指标区分未测、低于检测限、无效、零。不要让读取器自动把字符串代码转为空值。以上口径、必要中间表和可复跑命令随结果交付。

## 让读者可以从图追回原始观测

先写读者需要比较的量和统计单元，再定位置、颜色、形状、面板及轴单位。连续关系用散点，时间趋势按个体和时间排序后连线，重复时点先按授权口径处理。无序分组用原始点配箱线或区间。柱长从零起，非零基线的点图明确标注范围。偏态跨数量级数据先数非正值，对数轴标明底数，不能静默删点。多面板比较统一色标或说明尺度差异。保留配色以外的识别通道。

## 执行与复核

Python 3.10+、Matplotlib 3.7+、Pillow 10+，可用 pip install matplotlib pillow。原始散点或严格递增的线图调用 python "/skills/weekly-skill/plot.py" < chart.json。输入示例：

    {"rows":[{"x":1,"y":4,"source":"T#7","group":"A"}],"xlabel":"Time (s)","ylabel":"Length (mm)","out":"fig","width_mm":127,"dpi":300,"kind":"scatter"}

示例产出 plot.png、plot.pdf 和 marks.json，A 首点为 [1,4] 且标明 T#7。最多五种同轴样式，超出时分面。需要类别轴、区间、拟合或热图时在工作副本改写绘图段。区间图保存中心、上下界、有效 n、置信度和计算方法，非对称误差按中心减下界、上界减中心传入。显著性只用有效统计结果，记录比较族与校正。无相应要求时避免多余标记。

用原表独立重算每组点数、极端值和代表点，检查密集重叠及遮挡。固定栏宽，预期像素为毫米乘 dpi 除以 25.4。读回 PNG 和 PDF，查字号、边界、图例顺序、中文字体覆盖与嵌入、黑白缩印。图注写对象、口径、单位、误差线、排除、缩写和限制。交付任务指定格式、图注、绘图数据、源码与编码表。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[mwaskom/seaborn](https://github.com/mwaskom/seaborn)（调研时 14,153 ★）。将按变量分配图形编码的思路落实为组名、形状、面板和点来源的映射。
