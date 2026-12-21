# 方法与复核

Python 3.10+。描述统计用标准库，推断用 SciPy 1.11+，绘图用 Matplotlib、NumPy 和 Pillow。每次指定新 --out 目录。先约定响应量、独立单位、方向、置信度、实际意义阈值和比较族，避免事后选方法。

## 先描述再核对

groups.py 读取 UTF-8 CSV、TSV 或只读 SQLite。--against 按 ID、组别和数值列逐项核对重复次数，--other-table 指定另一库表名。不同源或不同口径须先查明，禁止拼成双倍样本。--id 要求非空且唯一，无 ID 时保留读入顺序。按字典重复传入 --missing=-999 等响应缺测码。保留同值观测与 IQR 标志，按原始证据决定排除。

analysis.csv 保存分析值、原值和标志。analysis.json 记录版本、哈希、命令和排除。核实输入数等于有效加排除，分组报告有效 n、缺失、均值、样本 SD、中位数、线性四分位数及范围。--plot 输出原始点和四分位区间，检查尺度、单位和遮挡。report.md 是草稿，按工单补齐理由和应用解释。

## 比较与区间

独立组示例，在 SKILL.md 的工作目录执行

    python "$S/groups.py" /input/data.csv --group arm --value score --unit cm --test welch --pairs --out study

结合分布图、离群、组内 Shapiro 和中位数中心 Levene 诊断判断假设。不能仅凭单个诊断 p 换方法。整体检验报告 F 或 H、自由度和 p。描述性 η² 为组间平方和除总平方和。小样本、零方差和来源不一致时检查 review，不能估计的量留空。

- 均值检验的 --pairs 对全部组对计算双侧 Welch。comparisons.csv 记录 A 减 B、标准误对应的边际 95% 区间、t、自由度和原始 p。m 对时每对按 1−0.05/m 构造 Bonferroni 同时区间，与 p_bonferroni 对照。Holm 校正 p 单列，不能用它反推该区间。Hedges g 按合并组内 SD 和小样本修正给出描述性标准化差。方差差异大时以原单位效应为主。
- Kruskal–Wallis 后的 --pairs 使用全样本平均秩、并列校正方差和 Dunn 双侧正态近似，报告平均秩差与 Holm p。形状不同时不能解释成单纯中位数差。样本很小时说明近似局限。
- 仅有预设部分比较或跨多个响应量校正时，按完整目标族另算。独立复核可用 SciPy ttest_ind 的 equal_var=False 和 confidence_interval，以及 [statsmodels](https://github.com/statsmodels/statsmodels) 的 multipletests。展示值最后舍入。区间跨零不能据此判为等效。

## 配对与其他设计

先按 ID 严格一一匹配，记录未配对数，针对配对差检查分布。执行 python "$S/contrast.py" < pair.json。示例

    {"a":[1,2,3],"b":[2,3,5],"paired":true,"level":0.95}

核对差值均值等于 −4/3。重复测量、聚类、比例或回归需按设计另建模。若重抽样，按独立单位、整对或整簇抽取，记录种子、次数和失败数。结合具体单位和样本来源解释实际意义，避免将观察关联写成因果。
