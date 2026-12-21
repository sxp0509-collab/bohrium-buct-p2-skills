---
name: measure-artwork
description: 用期刊要求 JSON 和现有 Matplotlib 作图脚本导出单页 TIFF、PDF 或 EPS，从实际文件读回尺寸、图像和字体等指标。
---

# 科研图规范导出与文件检查

在本目录直接执行。以下为示例，替换为实际路径。仅运行可信的案例脚本。

    python -X utf8 export_artwork.py 要求.json 作图脚本.py out

脚本调用 make_figure()，按要求重排画布并重绘。layout.py 处理图幅、白底拼合和描边。PDF 与 EPS 分别由 pdf_writer.py 和 eps_writer.py 处理。无需网络、外部转码或临时编写程序。

在 out 读取指定文件及 preflight.json。检查 file、每项 required、measured、pass 和 all_pass。未达标时按原要求定位原因，修复后重导并复测。另看四边、图例、符号、面板和科学含义。

自动评测入口只需上面的三参数命令。若上层另有 case.json 与 result.json 契约，核对实测后填 fields.json，用 caseio.py finish 加必交文件名和 --fields fields.json 完成。保留原标识、实际状态与限制。输入示例和测量边界见 [METHOD.md](METHOD.md)。
