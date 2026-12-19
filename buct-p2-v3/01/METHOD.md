# 方法与示例

## 分开统计字段空白与字典缺测

在原 rules.json 中增补可选规则。只给确有依据的标识符设 key_rules，先去首尾空白、再折叠大小写、再查 aliases。不会去掉前导零。示例中 ND 与 NA 各有独立原因，十进制逗号仅对指定指标生效。

    {"key":["id","kind"],"metric":"kind","value":"v","unit":"u","drop_exact":false,"key_rules":{"id":{"strip":true,"casefold":true}},"metrics":{"length":{"target":"m","factors":{"m":"1","cm":"0.01"},"decimal_mark":",","missing":{"ND":"低于检出限","NA":"未测","":"空白"}}}}

verify_clean.py 按原始记录重新核对行数、保留记录、排除依据、换算、变更清单与指标汇总。fields.csv 按结果表行数计算空白率，review.csv 按源行记录原因。未知指标和冲突值单列，不直接并入可分析集。包括源列被改写的任务，务必提交原值到新值的映射。

## 按实际文件运行

可在配置顶层放 metric_aliases，如 {"T":"temperature"}。在对应指标内设置 {"target":"K","unit_aliases":{"℃":"C"},"factors":{"C":"1","K":"1"},"offsets":{"C":"273.15"}}。换算规则为原数乘因子再加偏移。先按字典排除哨兵码。检查 changes.csv 的原值、新值和源记录号。qc.csv 的问题列可重叠，按指标核对 input = kept + excluded、kept = no_open_flags + review_rows。quality.json 还记录未改动的行和完全重复的首行。

## 确认分析集

先看字段字典、版本、单位、行粒度和工单。保存输入哈希、原始行号或稳定主键、脚本、实际命令、包版本、随机种子和规则。若有 SQLite，用 sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)，只做查询，检查 sqlite_master、PRAGMA table_info、空值、主键和重复。确认证据要求用哪份数据。表格与数据库同时出现时比较列映射、记录数和带重复次数的行多重集，记录差异，不能拼成双倍样本。连接前后查一对多倍增、漏配及计数。

列出分析集流向，记录每步输入数、排除数及理由、输出数与未决数。同值观测可来自独立单位，保留无证据删除的行。按指标区分未测、低于检测限、无效、零。不要让读取器自动把字符串代码转为空值。以上口径、必要中间表和可复跑命令随结果交付。

## 先分清哪些值允许改动

本题是已发表汇总表转录。一个均值或比例代表一个单元格，不能用行数推断样本量。不要估补缺失或无效值，不进行总体推断。按工单列出每项指标的合法表示、单位转换、上下界是否含端点、缺失码、主键与冲突策略，并附规则来源。先看原始字节、表头、引号、编码和小数分隔符。乱码修复要能回溯原始字节或明确映射，两种解释都合理时隔离复核。保留前导零和原精度。

## 执行

长表用 Python 3.10+ 标准库运行 python "/skills/weekly-skill/clean.py" raw.csv rules.json work。宽表先转长并保留表名、原行列和指标，再按工单复原。示例 rules.json 如下。

    {"metric":"kind","value":"x","unit":"u","key":["batch","id","kind"],"drop_exact":false,"metrics":{"mass":{"target":"mg","factors":{"mg":"1","ug":"0.001"},"missing":["","-999"],"repairs":{"1O":"10"},"min":0,"max":50}}}

示例行 B,01,mass,1000,ug（列顺序 batch,id,kind,x,u）得到 1.000 mg。repairs 仅填有依据的原词和目标，先判缺失再乘十进制因子。非线性换算另写受测函数。脚本保留超界值并标识，缺测、无效、未知单位的数值留空，未知指标保存原行。按工单把不合格记录单列，避免混入有效分析表。仅显式允许时开启 drop_exact，同键不同值全部留给冲突规则处理。

## 交叉复算

从 clean.csv 和 quality.json 的 audit 重算分指标有效数、缺失率分母、单位频数、越界数、完全重复组和冲突组。flags 允许重叠，不应直接相加作为问题行数。对每个转换方向做反算，重放检查顺序、文本 ID 与数值精度。按原 schema 输出最终表和字典，分别列问题发现、实际改动、保留原因、人工复核项及可逆路径。

## 最后一步

在工作目录写入 fields.json。finish 只补原 case_id 和契约明确规定的必填固定路径，其他字段按实际结果填写。若给定 case_id 需要保持值和类型。也可直接写 /app/output/result.json 并运行 check。路径参数放在选项之前，例如 python /skills/weekly-skill/caseio.py finish report.md --fields fields.json。替换为本题文件名。无法解析的描述型约束、科学含义和视觉质量仍须逐项检查。失败时保留可验证产物，标明部分完成和具体原因。

## 方法参考

[unionai-oss/pandera](https://github.com/unionai-oss/pandera)（调研时 4,568 ★）。字段断言和逐行失败记录启发了从原表独立复核的步骤。
