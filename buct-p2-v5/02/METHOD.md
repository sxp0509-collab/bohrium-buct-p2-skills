# 从问题到估计量

Python 3.10+。描述统计用标准库，推断用 SciPy，独立组分布图另需 Matplotlib、NumPy、Pillow。先用 caseio.py probe 查看可用工具。缺依赖时保留已核实的分析集和描述结果，列出未算项目。每次用新的 --out 目录。

## 核对分析集

groups.py 读取 UTF-8 CSV、TSV 或只读 SQLite。用 --table 指明数据库表，--against 和 --other-table 对同名选列按记录及出现次数核对。只比较所选 ID、组和响应值，单位、筛选条件与其他元数据按字典另查。来源不符时推断暂停。选择真实主键，保留前导零。没有独立 ID 可去掉 --id，此时行号仅作定位，独立性和重复另核。

按字典重复指定 --missing=-999 或 --missing ND。单位先换算一致，--unit 仅作标注。读 analysis.json 的 flow，逐组核对输入等于纳入加排除。analysis.csv 保留原值和离群标志。1.5 IQR 围栏只标记，极端值须查依据，另做有理由的敏感性分析。不可按检验结果挑选分析集。

## 两次测量示例

visits.csv 示例数据

    person,visit,x
    01,pre,2
    02,post,7
    03,pre,3
    01,post,5
    02,pre,3
    03,post,4

按 SKILL.md 的 --paired post pre 命令运行，示例输出 paired.csv 按主体列 A、B 和 A_minus_B。三个差值为 3、4、1，平均差为 8/3 cm。组内 ID 重复或空白时停止，缺一侧的未匹配观测进入排除记录。只分析两侧都完整的主体，说明失访偏差。检查差值分布、主体间独立性、配对 t、自由度、双侧 p、原量纲 95% 区间及 dz。差值零方差、有效对数不足时不强行推断。聚类和多次随访需另建模。

## 独立组

先按设计锁定主方法、双侧比较族、实际意义阈值和置信水平。查看组内分位数、分布图及适用的 Shapiro 和中位数 Levene，单个诊断 p 不决定检验。可选 --plot 将原始观察、四分位区间和中位数共轴展示，抖动仅用于分离重叠点，种子见 groups-marks.json。

- --test welch 比较独立组均值，--test anova 用于等方差模型。--pairs 追加各对 Welch 差值、边际区间、Bonferroni 同时区间与 Holm 校正 p。Hedges g 用合并 SD，仅作补充。原量纲均值差区间不充作 g 的区间。
- --test kruskal 比较秩分布，--pairs 追加并列校正的 Dunn 检验与 Holm 校正。组间形状差异大时避免解释为中位数差异。

对照 report.md、analysis.json、comparisons.csv（有两两检验时）。给出数据出处、纳入分母、方向、效应和不确定性。区间跨零不能证明等效，观察关联不足以判断因果。交付真实命令、脚本与版本、关键统计量及未决事项。

参考 [SciPy](https://github.com/scipy/scipy) 的配对检验与 [statsmodels](https://github.com/statsmodels/statsmodels) 的多重比较方法。先按主体或独立单位确定分析集，再从同一组观测计算效应、区间和检验。
