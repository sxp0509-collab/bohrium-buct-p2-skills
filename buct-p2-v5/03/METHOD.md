# 从源表到可重画图件

Python 3.10+，绘图依赖 Matplotlib 3.7+、NumPy、Pillow。PDF 回读用 PyMuPDF，缺失时另用可用渲染器核实。CSV、TSV 按原文件编码读取，默认 UTF-8，可传 --encoding 和 --sep。SQLite 只读。

## 选择任务

- 研究两个连续变量的关系，优先在位置轴上展示原始点。先读字典，核对一行一个样本还是一次测量。需要对数轴时用 --xlog 或 --ylog，发现非正数停止。未授权不能删除观测。
- 连线会暗示时间连续。先核实个体、排序、重复时点和采样间隔。程序在排除过记录时拒绝直接连线。缺测要分段，不能把两段当作连续趋势。日期须先解析并保存变换和原始值。
- 比较独立组分布时，可运行 python "$S/groups.py" /input/data.csv --group arm --value length --unit mm --plot --out dist。点为观察值，横段表示组内 Q1 至 Q3，短竖线为中位数。该分支交付 groups.png、groups.pdf、groups-marks.json、analysis.csv、analysis.json、report.md 和所用源码。推断另核设计假设。拟合、置信带和显著性仅按工单加，并保存方法、比较族和数据。

## 散点示例

例表 data.csv 内容如下，y 的 -999 已获字典确认是缺测码。

    sample,arm,time,length
    01,A,1,4
    02,B,1,4
    03,B,2,-999

在 SKILL.md 的工作目录中执行

    python "$S/table.py" data.csv --id sample --group arm --x time --y length --missing-y=-999 --xlabel "Time (s)" --ylabel "Length (mm)" --out fig
    python fig/rerun.py data.csv --out redraw

示意结果为读入 3 行、绘制 2 点、排除 1 行，同一面板有 1 个重合点。用 --facet 可分面显示。两轴分别用 --missing-x、--missing-y 声明精确缺测码，可重复。空组、空值、数值解析失败及非有限数列入排除记录。无唯一键时保留同值记录并使用从 1 开始的读取序号。若指定 --id，必须非空且唯一。

## 核验与移交

核对 plot-data.csv 的来源、组别、坐标与面板，marks.json 的图元、共享范围、文件摘要和 PDF 字体，summary.json 的输入、组内有效数和排除。灰度预览 gray.png 供缩印检查。多组同轴时同时用颜色与形状，超过五组自动共享尺度分面。密集重叠时另查遮挡。中文标签用 --font 指定覆盖字形的字体文件，再看 PDF 的嵌入和边界。

交付 plot.pdf、plot.png、图注 caption.md 及要求的记录。重跑时把 recipe.json 和本次输出的全部 .py 文件放在同一目录，用可信脚本、相同来源和全新目录运行。脚本核对数据、代码和可选字体摘要，版本供人工核对。不同系统的字体排版可能变化，应重新核查图注和渲染。

参考 [seaborn](https://github.com/mwaskom/seaborn) 的变量映射与分面，用 [Matplotlib](https://github.com/matplotlib/matplotlib) 读取实际点坐标、共享轴与导出尺寸。
