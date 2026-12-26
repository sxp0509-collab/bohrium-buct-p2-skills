# 从原表到可复核报告

Python 3.10+。绘图用 Matplotlib、NumPy 和 Pillow，推断需要 SciPy。支持 UTF-8 CSV、TSV 与只读 SQLite。先查单位、来源版本、主键、空值和样本设计。每行应代表一条可解释的测量。该流程适用于分组比较。配对、重复测量或多因素模型需单列设计和代码。

## 最小示例

假设字典明确 -999 为 mass 缺测码，table.csv 如下。

    sample,arm,mass
    001,A,3
    002,A,-999
    003,B,4
    004,B,6

在 SKILL.md 的工作目录执行

    python "$S/pipeline.py" table.csv --group arm --value mass --id sample --unit mg --missing=-999 --out runs

示意结果为 input 4、retained 3、excluded 1、groups 2。A 只有一个有效样本，样本标准差不可估计。B 均值 5 mg。记录返回的 directory，以下以 D 表示它的实际路径。

    python "$D/rerun.py" table.csv --out fresh

## 每一步的核验

1. 指定 --against 时按选定 ID、分组和指标核对两侧多重集，保留重复次数和前导零。第二份库表可加 --other-table。列名、单位、空值编码不同先对齐并记录规则。未核字段不推定一致。出现差异时先查 analysis.json，暂停推断和出图。
2. --id 须唯一且非空，未提供时按读取顺序编号。保留重复记录，另报完整副本数。缺组、空值、非法数字、非有限数和已声明缺测码排除并逐条记录。1.5 IQR 围栏只做标记。核对输入数等于保留加排除。
3. 默认描述统计。独立组异方差均值比较用 --test welch，等方差前提成立可用 anova。--pairs 用两两 Welch 和 Holm 校正，区间为各自的边际 95% 区间。kruskal 针对秩分布，不自动解释为中位数差异。查样本量、方差、异常及独立性。假设不清时不作推断结论。
4. 核对 analysis.csv 与源行、analysis.json 的样本量和统计量，以及图中每点、四分位区间、中位数短线和报告整行。垂直抖动仅为展示。解读结果要列出效应方向、单位、区间与设计限制。先保留原始报告，再在副本中写解释，避免污染可复用目录。

## 清洗影响

row-flow.csv 每条源记录一行，record 从 1 起，copy_of 标出完整行首次出现的位置。排除优先级依次为缺组、声明缺测码、空值、非法或非有限数。impact.json 分组核对 input = valid + excluded，附原因计数。缺失组标签另列，整组无有效值仍保留分母。无效值不参与均值，真零保留。

主分析保留完整副本及组内 1.5 IQR 围栏外观测。另算两种诊断均值，一次只变一种口径。without_repeated_rows 只保留完整重复行的首行，without_flagged 暂不计标记值。delta 为对应诊断均值减主均值，单位不变，无有效记录时为 null。它们仅衡量敏感性，不能证明哪条记录错误。存在保留副本或已知组无有效值时，暂停独立组推断并提示复核。整表无有效观测时检查失败目录内的排除表。

## 恢复与交付

目录中含 inputs.json、分析集、统计、图、report.md、process.log、verified.json、recipe.json 和复跑源码。相同输入、参数、环境版本、代码和文件摘要匹配且复核通过才复用。改动后另建目录。把生成的全部 .py 与 recipe.json 一并交付给有原始数据的使用者，用可信代码复跑。若原来提供了 --against，复跑也要传同一内容的对照文件。核对工具版本，再比对统计和报告。未经许可不公开原始数据。

自定义步骤可在独立工作目录用 python "$S/replay.py" plan.json。每一阶段列出脚本、参数、输入依赖与输出，例为

    {"packages":[],"stages":[{"script":"one.py","inputs":["x.txt"],"outputs":["y.txt"]}]}

仅用已审阅的本地脚本。检查 stages.json 和各步日志。失败时先归档残留输出，在修正后重跑。参考 [Snakemake](https://github.com/snakemake/snakemake) 的步骤依赖、[DVC](https://github.com/treeverse/dvc) 的版本追踪与 [Pandera](https://github.com/unionai-oss/pandera) 的校验思路，从原件重建行级去向，再核实组表、图点与报告。
