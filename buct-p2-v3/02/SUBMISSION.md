# 好任务

研究人员需要同时看效应方向和不确定性。独立组比较与连续变量关联分开处理。

# 好作品

按 SKILL.md 调用，示例见 METHOD.md。groups.py 和 contrast.py 给出组间差与多重校正。association.py 用完整行计算线性模型、稳健标准误、边际区间和杠杆。

# 好效果

[Iris](https://archive.ics.uci.edu/dataset/53/iris) 的三种整体检验与 SciPy 一致。[Concrete](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength) 的 1,030 行另增 1 条缺测对照，正确排除后，系数、HC3 标准误、区间及 Holm 校正与 statsmodels 一致。未覆盖聚类模型。 以上为本地验证，未与官方基础 Agent 对照。
