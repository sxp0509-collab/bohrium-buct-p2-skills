# 好任务

两组平均数相差多少与能否外推是不同问题。配对错位和零方差会让数字失去解释基础。

# 好作品

按 SKILL.md 中的最小例子和依赖说明调用。按设计和分析集确定统计方法。对两组有限观测以 contrast.py 计算差值、区间和检验，复杂设计按入口另行建模。

# 好效果

自制两组数据的 Welch 和配对 t 统计量、p 和区间与 SciPy 对应函数差值均小于 1e-10。常数组停止推断，不等长配对被拒绝。公开 Iris 样本的两组均值差还通过 SQLite 聚合复算。 公开样本来自 [UCI Iris](https://archive.ics.uci.edu/dataset/53/iris) 的 bezdekIris.data。 本地检查未与官方基础 Agent 对照。
