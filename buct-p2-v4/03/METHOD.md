# 制图与复核

Python 3.10+、NumPy、Matplotlib 3.7+、Pillow。Spearman 另需 SciPy，检查 PDF 字体和边界用 PyMuPDF。每次指定新输出目录，保留版本、输入摘要和命令。对照字段字典检查空值、缺测码和计量单位，不把分类编码当连续量。

## 散点与分布

table.py 用位置编码两项测量，颜色和形状同时编码分组。组多时共享尺度分面。点重叠保留全部观测，在图注说明。对数轴 --xlog、--ylog 先查非正值。plot-data.csv 与 marks.json 可回溯每点的来源、坐标、组与面板。比较组间分布用 groups.py 的原始点和四分位区间，保留标记为异常的点。配对或误差图需按实验设计另写绘图段，保留配对键、中心、上下界、置信度和算法。

## 相关矩阵示例

在工作区保存 demo.csv。

    id,x,y,z
    a,1,2,3
    b,2,4,2
    c,3,6,1
    d,4,8,

运行 python "$S/matrix.py" demo.csv --id id --columns x y z --out demo。默认所有列完整的 a、b、c 参与，x 与 y 的 Pearson r 为 1，x 与 z 为 −1。另用 --cohort pairwise --out pairs 时前者 n 为 4，后者仍为 3。逐对样本可能不同，禁止按同一总体直接比较。非线性单调关系可用 --method spearman，按每对有效值处理并列秩。常量或不足三例显示 NA。

选 2 至 14 个测量列。matrix-data.csv 记录绘图数据，matrix.json 列出每个唯一组合的未舍入系数、样本键、异常与复核项。正负号和数字辅助读色，色阶固定在 −1 到 1。查散点确认离群或分组是否主导相关，不推断因果。

## 成品

用 --width 指定毫米，--dpi 指定分辨率。按毫米乘 dpi 除以 25.4 核像素。检查 PDF 字体嵌入、灰度图 grayscale.png、字号、图例、裁切、行列顺序和色标。中文用 --font 指定字形齐全的字体文件。矩阵可用 --labels 提供等量短名并在图注展开。改图后重新核对源数据和成品。

参考 [seaborn](https://github.com/mwaskom/seaborn)（调研时 14,153 ★）的变量映射与分面设计。
