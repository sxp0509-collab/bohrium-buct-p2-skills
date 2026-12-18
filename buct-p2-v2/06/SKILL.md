---
name: label-proof
description: 对照确认的单语或中英标签表修改科研图，测量字形和换行，返还指定版本与核对记录。
---

# 科研双语标签修订

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先读 capability_scope.json、font_rules.json、任务和可用的 terms.json。查看原图，用 OCR 辅助定位，再逐一核对原字、确认词、语言、单位、公式和允许编辑区。重复短词按位置区分。

1. 对 PNG 用原图像素标注安全框，保留边线和底图。按任务调用可用图像编辑模型，只修复掩膜内背景，复原框外原像素。纯色区可按核实的底色排字。底图含科学曲线时先找原层或可靠底图，禁止猜测补画。
2. 依 METHOD.md 写 labels.json。`python "/skills/weekly-skill/raster.py" /input/original.png labels.json /app/output` 生成 figure.png、labels_check.json。删除须显式授权。可编辑 SVG 改用 labels.py，必要时按指定尺寸渲染。
3. 逐字回读 μ、±、上下标、科学限定词与断行，检查框外像素差、缺字、遮挡和原分辨率。按契约在结果中填写 figure 和 labels_check 的实际路径。记录每项证据、工具使用及未解决项。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
