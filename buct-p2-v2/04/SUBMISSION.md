# 好任务

科研数据跨文件、统计、作图和成稿时，需要避免重复计数和混用旧结果。

# 好作品

按 SKILL.md 调用，参数见 METHOD.md。groups.py 共享同一分析集并对照第二来源，交付表、图和报告。多阶段用 replay.py 校验依赖并从失败处恢复。

# 好效果

[UCI Concrete](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength) 的 1030 行按 14 个龄期分组，逐点回查，均值与 SQLite 一致。等长但多一条重复、少一条原值的副本被检出。五步中断测试成功复用前三步。未测试并发。 未与官方基础 Agent 做对照。
