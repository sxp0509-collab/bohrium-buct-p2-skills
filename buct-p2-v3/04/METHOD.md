# 方法与示例

## 有输入差异时暂停引用

pipeline.py 的 --against 仅检查分组、指标及可选 ID 多重集。列名不同先核对含义、做字段映射再运行。未提供唯一 ID 时按同次读取顺序编号。不提供 --against 时不声称做过跨源验证。支持 --missing、--no-plot、--test、--pairs 等选项。示例按字典排除一个明确的缺测码。

    python /skills/weekly-skill/pipeline.py table.csv --group cohort --value mass --id sample --unit mg --missing=-999 --out work

返回 directory 所指目录有 inputs.json、process.log、分析集、统计、图和报告。成功时另有 verified.json。重新读取原始数据，逐组核对样本、均值、报告和图元。相同输入、参数、脚本、环境与产物摘要才复用。日志或已交付文件改变时写入新目录，旧版保留。失败目录不可拿来当最终结果。独立多阶段脚本用 replay.py。

## 按实际文件运行

分组命令接收 UTF-8 CSV、TSV 或只读 SQLite。--table 为实际表名，--other-table 指另一数据库表名，--against 只比较所选 ID、分组和测量列，保留重复次数与文本前导零，其他列另核。查看 analysis.csv 和 analysis.json 中的原值、排除原因、单位、输入摘要与分母。字典中的非空缺测码须预先处理。每次使用新的 --out 目录。数据集版本以实际附件为准，不按名称写死行数、阈值或组别。

Python 3.10+。描述统计只需标准库，推断依赖 SciPy，画图用 Matplotlib、NumPy 与 Pillow。--test welch 是独立组异方差均值比较，--pairs 仅配合均值检验，给出两两 Welch 检验及 Holm 校正，95% 区间是各自的边际区间。--plot 按组绘制原始点和四分位区间，多组共用量轴分面。分组报告是草稿，最终按工单补齐解释和复核。

## 确认分析集

先看字段字典、版本、单位、行粒度和工单。保存输入哈希、原始行号或稳定主键、脚本、实际命令、包版本、随机种子和规则。若有 SQLite，用 sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)，只做查询，检查 sqlite_master、PRAGMA table_info、空值、主键和重复。确认证据要求用哪份数据。表格与数据库同时出现时比较列映射、记录数和带重复次数的行多重集，记录差异，不能拼成双倍样本。连接前后查一对多倍增、漏配及计数。

列出分析集流向，记录每步输入数、排除数及理由、输出数与未决数。同值观测可来自独立单位，保留无证据删除的行。按指标区分未测、低于检测限、无效、零。不要让读取器自动把字符串代码转为空值。以上口径、必要中间表和可复跑命令随结果交付。

## 让每个环节消费真实的上一步产物

如有多次复跑需求，可按附件写五个短 Python 脚本，分别负责以下产物。不要只交计划。

1. ingest 从权威来源读取，输出可追溯行键、原值、字段类型、哈希及另一来源的差异表。
2. clean 按工单生成唯一分析表和逐行决策表，验证原始数等于保留加剔除。异常和重复优先标记，区分缺失语义和无效测量。
3. analyse 从分析表按设计计算每组 n、中心与离散、指定效应与区间，记录独立性、配对、分布假设及多重比较策略。保存未舍入数值和统计单元 ID。
4. draw 从同一分析表与统计 JSON 作图，保留坐标和误差线来源。实际重开图件检查单位、图例、裁边与像素。
5. report 由脚本读取上述文件插入数字、图注及证据锚点，写结论、限制和未决项。核对图中分母、报告数字、统计表及记录键，误差超过显示舍入就停止发布。

## 运行与恢复

在独立的 /app/work 子目录调用 Python 3.10+ 标准库 python "/skills/weekly-skill/replay.py" plan.json。仅调用本次编写并检查的脚本，每步将数据、辅助代码、配置和字典列入 inputs。示例为最小单步格式，实际串联五段。

    {"packages":[],"stages":[{"script":"one.py","inputs":["x.txt"],"outputs":["y.txt"]}]}

示例 one.py 用 from pathlib import Path 引入 Path 后执行 Path('y.txt').write_bytes(Path('x.txt').read_bytes())。x.txt 含 a 时 y.txt 也含 a。首次显示 run，原样再跑为 reuse。正式计划把实际依赖包名列入 packages，命令参数放 args 数组。脚本检查环境、输入、代码和上游签名以及文件内容，不验证科学含义。保存 stages.json、step-序号.log 和执行清单。

失败时核对首个报错步骤和残留产物，将该步及后续旧输出移到带版本号的归档目录，修正后重跑同一计划。日志不替代输出，失败期间不要引用旧版下游。最后在干净工作区复跑关键计算并对比结构化数值，交付分析表、统计、图、报告、脚本和计划。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[snakemake/snakemake](https://github.com/snakemake/snakemake)（调研时 2,919 ★）。借鉴工作流中输入、代码、依赖和输出的关联，决定是否复用上次结果。
