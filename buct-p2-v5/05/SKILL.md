---
name: series-asset-map
description: 在科学系列图新增、替换和统一风格时，按指定素材、阶段与参考样式局部处理，核对数量和连接并保留可复用配置。
---

# 系列图素材与风格统一

先读 /input/case.json、task.md、原稿与资源说明。按实际路径替换下列示例，在同一 shell 运行。

    mkdir -p /app/work /app/output && cd /app/work
    S=/skills/weekly-skill
    F=/input/inputs/series
    python "$S/caseio.py" probe
    python "$S/sync.py" "$F" > inventory.json

从 style.json、参考图、素材映射与词表确认各阶段的原形、数量、朝向、连线、固定文字与可变边界。按任务调用可用生图模型，提供原件、指定素材、参考与局部掩膜。核准一幅后跨图复用母素材。还原掩膜外原图，记录实际调用。不可用时列明限制和可完成部分。

按 [METHOD.md](METHOD.md) 写 plan.json。以下示例同时生成 PNG 预览，无需预览时删去两处 --png-scale 2。

    python "$S/compose.py" "$F" plan.json work --png-scale 2
    python "$S/compose.py" "$F" plan.json work --png-scale 2 --verify

逐图核对图例、对象、色彩、箭头、遮挡和文字。按 output_contract 将指定图稿、来源映射、样式配置及允许交付的母素材放入 /app/output。用实际字段写 fields.json，注明状态、证据和未决项。执行 python "$S/caseio.py" finish --fields fields.json，再用 check 加必交文件相对路径核对成品与 result.json。
