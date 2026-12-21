# 分析与恢复

Python 3.10+。推断用 SciPy，绘图用 Matplotlib、NumPy、Pillow。仅需描述统计可加 --no-plot。每次保留 inputs.json 的输入摘要、参数、脚本摘要及软件版本。

## 分组流程示例

保存 demo.csv。

    sample,arm,y
    01,A,2
    02,A,4
    03,B,7
    04,B,-999

运行 python "$S/pipeline.py" demo.csv --id sample --group arm --value y --missing=-999 --out runs。输入 4 行，保留 3 行，A 均值 3，B 单例 7，样本标准差不可估计。核实 exclusions.csv 的 04。重复或超出四分位围栏仅标记，不能直接删除。重复测量先按工单明确独立统计单元，禁止当作独立组。

有同源副本才加 --against。异名列可映射，对照库用 --other-table 选表。比较所选主键、组别与测量组成的记录及其次数。键和组按文本保留前导零，有限测量按十进制比较，空串与数据库 NULL 有别。先核单位，不自动换算。reconciliation.json 中行号按各自读取顺序从 1 起算，差异列出两侧原值和次数。差异未消除时终止，其他列与单位须单独核对。

按需检验异方差独立组均值。--pairs 配合 --test welch 给出两两 Welch 与 Holm 校正，95% 区间为单项区间。报告注明组序、效应方向、假设与限制。验证过程重读原表，核对分析行、剔除键、组别、均值、样本标准差、四分位数、图点与报告。签名和产物摘要一致且复核通过才复用，异常重跑另建目录。

## 自定义流程

在独立工作区运行 python "$S/replay.py" plan.json。最小计划格式如下。

    {"packages":[],"stages":[{"script":"one.py","inputs":["x.txt"],"outputs":["y.txt"]}]}

示例 one.py 将 x.txt 内容写到 y.txt。真实计划按读取、清洗、分析、绘图和报告串联，每步 inputs 包含上一步产物、字典及辅助代码，args 列参数，packages 列实际依赖。只调用已审阅脚本。检查 stages.json 和日志。失败后归档失效输出，修复首个失败步骤，重跑同一计划，核实数值与口径。复用仅验证文件依赖，科学判断需另审。

参考 [Snakemake](https://github.com/snakemake/snakemake)（调研时 2,919 ★）将代码、输入和依赖变化纳入重跑判断。
