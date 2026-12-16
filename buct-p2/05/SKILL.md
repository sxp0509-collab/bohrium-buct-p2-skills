---
name: series-asset-map
description: 在科学系列图新增、替换和统一风格时调用可用生图模型，按指定素材绑定对象并核对拓扑，交付可复用配置。
---

# 统一系列图素材

读 /input/case.json、task.md 和真实附件。先执行

```sh
mkdir -p /app/work /app/output
cd /app/work
python "/skills/weekly-skill/caseio.py" probe
```

在 /app/work 中操作。下文文件与列名仅为示例，按实际附件和 output_contract 替换。

## 素材与风格

1. 逐图锁定方向、节点数量、对象 ID、连接端点和原文字。把指定素材与每个实例绑定，固定字体、线宽和配色。可用模型时按要求传原件、参考与局部掩膜，复用已确认素材，恢复掩膜外原图。
2. 现成 SVG 直接在副本中改目标层。简单直连图可用 `python "/skills/weekly-skill/series.py" figures.json .` 从同一母素材合成，沿用配置处理增补图。复杂曲线及位图优先保留原图结构。
3. 用 `python "/skills/weekly-skill/preview.py" panel.svg .` 或原渲染器打开图稿，对照节点、箭头、颜色与遮挡。交付实际系列图、要求的可编辑稿与预览、可复用的映射和样式。缺少模型时说明替代方法和未执行项。

## 交付

把实际产物放入 /app/output，直接写 result.json，原样保留 case_id 的值与类型。逐项填齐约定字段，注明来源、改动、未决项和真实状态。先保存有效部分，工具不适配时换用可用方法，不捏造缺失内容。

执行 `python "/skills/weekly-skill/caseio.py" check`，命令末尾追加必交文件的相对路径。errors 定位明确错误，review 供复核。描述型契约、科学内容与呈现效果另查。详细示例和依赖见同目录 [METHOD.md](METHOD.md)。
