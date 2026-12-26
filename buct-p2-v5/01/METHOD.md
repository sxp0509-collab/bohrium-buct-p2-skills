# 逐指标工单

Python 3.10+ 标准库。只按题面和字典指定的列、单位、合法区间与修复表操作。示例值不带入实际任务。记录规则出处，保留原文件、实际命令和版本。输入含多个表时先核对权威版本和连接键，核算漏配、重复和一对多倍增。

## 一次执行和重放

在 SKILL.md 的工作目录运行 python "$S/prepare.py" /input/raw.csv rules.json checked。输入以第一行作表头，输出目录须为空或尚不存在。存在 fields 时按宽表展开再复原，其他情况按长表执行。程序先在临时目录验收，最后写 manifest.json。重跑核对时在原命令末尾加 --verify，源文件、规则与已交付表都要与重放结果一致。

duplicates.csv 按规范化键列出完全重复、换算后读数相同、冲突或无法判断。读数相同仍可能是独立重复，禁止据此删行。宽表先按授权去完整行副本，清单见 wide-qc.json，其余按原列分别复查。denominators.csv 按保留测量计数，数值加字典缺测加未解值等于保留数。零和越界值都在数值内。review 为需复核的记录数，可能与其他列重叠。多列对应同一指标时分母是单元格数。来源、方法、批次及含义不清时先标注限制，禁止将记录计数等同于独立样本量。

## 按原列展开与复原

宽表 rules.json 示例

    {"encoding":"utf-16","delimiter":";","key":["id"],"drop_exact":false,"fields":[{"column":"len_cm","metric":"length","unit":"cm","output":"len_m"},{"column":"mass","metric":"mass","unit_column":"u"}],"metrics":{"length":{"target":"m","factors":{"cm":"0.01"},"decimal_mark":",","missing":{"ND":"低于检出限"}},"mass":{"target":"mg","factors":{"mg":"1","ug":"0.001"},"unit_aliases":{"µg":"ug","μg":"ug"},"repairs":{"1O":"10"},"missing":{"NA":"未测"}}}}

先核对字节序标记、编码和引号规则。解码不确定时保留字节，列出候选和疑点，不用替换字符吞掉错误。每列指定固定 unit 或专用 unit_column。固定单位改变时必须改 output 列名。上例 10,5 cm 得 0.105 m，授权将 1O 修成 10 后，10 μg 得 0.010 mg。无依据的拼写相似值留待核对。

宽表内部用 wide.py 处理分隔文本。逐项展开到 source-long.csv，清洗后按原记录和列复原为 UTF-8 的 wide.csv。cells.csv 的源号和目标号均按数据记录从 1 数，引号内换行不增加记录号。未映射列保持文本与顺序。wide-qc.json 列出哈希、原始与输出空白数、单位和排除对照。仅工单明确允许才启用 drop_exact，按原始整行相同且键齐全判定。核对原行数等于输出加排除，复核格数等于输出行数乘映射列数。--verify 从原件和配置重放，并逐文件核对。编码、顺序、单位或字段另有约定时按契约另存并重新读回核实。

## 长表与共用规则

UTF-8 长表 rules.json 示例

    {"metric":"kind","value":"x","unit":"u","key":["batch","id","kind"],"drop_exact":false,"metrics":{"mass":{"target":"mg","factors":{"mg":"1","ug":"0.001"},"missing":{"":"空白","-999":"未测"},"min":0,"max":50}}}

授权去除标识符首尾空白、统一大小写时才在顶层加 key_rules，如 {"id":{"strip":true,"casefold":true}}。保持前导零。缺测码与真零分开。按原单位查因子，以十进制乘因子再加 offsets 偏移。无效数值和未知单位留空并标注，超界值保留待审。非线性变换或特殊开区间须另写受测规则。

内部用 clean.py 清洗，verify_clean.py 从 clean.csv、quality.json 和原表复算 qc.csv 各指标分母，核对保留等于无待审加待审。不同问题可重叠。fields.csv 统计输出字段空白，不能代替字典规定的缺测率。宽表内的这些文件描述排除整行副本后的展开记录。原件、键值变化及排除清单一并保存，以便按原坐标恢复。按工单区分已修复、隔离、未决和保留依据。

参考 [pandera](https://github.com/unionai-oss/pandera) 的字段约束和失败定位，把问题落到具体指标和源记录。
