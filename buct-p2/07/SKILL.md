---
name: measure-artwork
description: 按技术配置调用 make_figure 导出 TIFF、PDF 或 EPS，重新读取文件实测各指标并生成预检报告。
---

# 科研图导出与预检

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 规范导出

按实际路径执行 `python "/skills/weekly-skill/export_artwork.py" /input/requirements.json /input/figure.py /app/output`。只调用本案提供的 make_figure()。按原配置中的 file_name 交付。字段层级不匹配时在工作副本适配，保留原单位、要求及容差。

重开真实成品。TIFF 读像素、分辨率、颜色与压缩；PDF 查页面、字体、矢量路径；EPS 用 Ghostscript 渲染并核对原始边框。放大看裁边、符号与图例。不得用渲染参数冒充实测。

在 preflight.json 逐项写 required、measured、pass，未知项说明原因且不计通过。补齐视觉复核后以所有项目逻辑与更新 all_pass。修复必须重导重测。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
