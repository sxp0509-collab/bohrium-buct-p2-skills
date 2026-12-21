# 好任务

比较科研样本各组差异，先核实同源库表和有效分母，再说明差异有多大、区间有多宽。

# 好作品

按 SKILL.md 调用。groups.py 从描述统计进入整体检验。均值比较分列边际与 Bonferroni 同时区间、Hedges g 和 Holm p。秩比较用并列校正的 Dunn 检验。配对另用 contrast.py。

# 好效果

本地用 [UCI Iris](https://archive.ics.uci.edu/dataset/53/iris) 的 bezdek 版 150 行复核萼片长度。Welch 整体检验和 3 对差值区间、校正 p 与 SciPy、statsmodels 一致。另测并列秩与库表不符，后者暂停推断。聚类须另建模。未与官方基础 Agent 对照。
