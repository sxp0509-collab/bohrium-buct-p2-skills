# 北化分站赛第二期 · 科研工作流

[第二版](buct-p2-v2/) · [第一版归档](buct-p2/)

十个可独立使用的 Skill。每个目录包含调用入口、方法示例、辅助脚本和本地验证说明。

|题号|用途|入口|使用示例|验证范围|
|---|---|---|---|---|
|01|[清洗汇总指标](https://play.bohrium.com/challenge/challenge-a0e888fa/guide)|[Skill](buct-p2-v2/01/SKILL.md)|[方法](buct-p2-v2/01/METHOD.md)|[实测](buct-p2-v2/01/SUBMISSION.md)|
|02|[统计推断与解读](https://play.bohrium.com/challenge/challenge-c0e1e220/guide)|[Skill](buct-p2-v2/02/SKILL.md)|[方法](buct-p2-v2/02/METHOD.md)|[实测](buct-p2-v2/02/SUBMISSION.md)|
|03|[科研数据可视化](https://play.bohrium.com/challenge/challenge-9562cc8d/guide)|[Skill](buct-p2-v2/03/SKILL.md)|[方法](buct-p2-v2/03/METHOD.md)|[实测](buct-p2-v2/03/SUBMISSION.md)|
|04|[多步骤数据分析](https://play.bohrium.com/challenge/agent-6aefb2fd/guide)|[Skill](buct-p2-v2/04/SKILL.md)|[方法](buct-p2-v2/04/METHOD.md)|[实测](buct-p2-v2/04/SUBMISSION.md)|
|05|[统一系列图素材](https://play.bohrium.com/challenge/challenge-c6011c12/guide)|[Skill](buct-p2-v2/05/SKILL.md)|[方法](buct-p2-v2/05/METHOD.md)|[实测](buct-p2-v2/05/SUBMISSION.md)|
|06|[科研双语标签修订](https://play.bohrium.com/challenge/challenge-f2630d48/guide)|[Skill](buct-p2-v2/06/SKILL.md)|[方法](buct-p2-v2/06/METHOD.md)|[实测](buct-p2-v2/06/SUBMISSION.md)|
|07|[科研图导出与预检](https://play.bohrium.com/challenge/challenge-aa714625/guide)|[Skill](buct-p2-v2/07/SKILL.md)|[方法](buct-p2-v2/07/METHOD.md)|[实测](buct-p2-v2/07/SUBMISSION.md)|
|08|[论文转学术演示](https://play.bohrium.com/challenge/ppt-c7b80f0d/guide)|[Skill](buct-p2-v2/08/SKILL.md)|[方法](buct-p2-v2/08/METHOD.md)|[实测](buct-p2-v2/08/SUBMISSION.md)|
|09|[学术演示生成与局部编辑](https://play.bohrium.com/challenge/ppt-6ad93034/guide)|[Skill](buct-p2-v2/09/SKILL.md)|[方法](buct-p2-v2/09/METHOD.md)|[实测](buct-p2-v2/09/SUBMISSION.md)|
|10|[演示模板适配](https://play.bohrium.com/challenge/ppt-710fbc72/guide)|[Skill](buct-p2-v2/10/SKILL.md)|[方法](buct-p2-v2/10/METHOD.md)|[实测](buct-p2-v2/10/SUBMISSION.md)|

## 第二版改动

- 数据处理新增逐格变更表、跨表对账、独立多组比较和分面分布图。
- 科研图稿支持按角色修改已有 SVG、在 PNG 指定区域排字、导出后复测尺寸与字形。
- 演示稿按实际工单检查页数、来源、时长、修改范围和模板继承。

## 使用

选取一个目录，读取 SKILL.md。平台将该目录挂载在 /skills/weekly-skill，案例从 /input 读取，结果写入 /app/output。其他环境把命令中的脚本路径换成本地目录。Python 3.10 以上，按各题 METHOD.md 准备依赖。

可单独运行以下两条命令。第一条列出输入文件、依赖和输出要求。第二条检查已有的 result.json，可以在 check 后列出必须存在的相对文件名。

~~~sh
python buct-p2-v2/01/caseio.py probe --input ./input
python buct-p2-v2/01/caseio.py check --input ./input --out ./output
~~~

各题使用实际材料完成任务。辅助程序只检查能确定的结构和文件属性，语义、图形质量、科学结论等还需复核。仓库不含正式案例、预制结果或评测成绩。
