---
name: measure-artwork
description: 按技术配置调用 make_figure 导出 TIFF、PDF 或 EPS，重新读取文件实测各指标并生成预检报告。
---

# 科研图导出与预检

先读 /input/case.json、task.md 和真实附件。若有 environment/resources.yaml，核对可用工具。执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

下文按真实工单替换路径与参数。

先核对配置的 file_name、单位、容差、格式、色彩、压缩、字体和大小限制。只使用本案可信的 make_figure()，保留原数据、坐标和含义。

1. 运行 `python "/skills/weekly-skill/export_artwork.py" /input/requirements.json /input/figure.py /app/output`。固定画布后重绘。若字段嵌套或存在额外要求，在工作副本里映射并补测，保留原键和要求。
2. 读回文件。TIFF 由像素和双轴分辨率反算尺寸，核实色彩及压缩。PDF 查页面、字体嵌入、线宽、矢量路径和要求的文字。EPS 核对原边框，再用 Ghostscript 渲染。放大检查边缘、符号、图例和内嵌位图。记录实测与画布预警的区别。
3. 核对 preflight.json 与实际文件摘要。每项填 required、measured、pass，无法验证的项说明原因并记为未通过。补齐视觉复核，以各项逻辑与更新 all_pass。修复必须重导、重测。

## 交付检查

将成品和 result.json 写到 /app/output。按原 output_contract 填齐字段，保留 case_id 的值和类型，注明来源、改动、限制与真实状态。运行 `python "/skills/weekly-skill/caseio.py" check`，末尾可追加必交文件相对路径。修复 errors，逐项核实 review 和科学内容。缺工具时先保存有效部分并说明缺口。例子与依赖见 [METHOD.md](METHOD.md)。
