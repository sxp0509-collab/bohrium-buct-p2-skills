# 接口与测量

Python 3.10+，使用预装的 Matplotlib、NumPy、Pillow 与 PyMuPDF。保存同级模块关系，直接运行。无外部解释器。作图脚本会以本机 Python 权限执行，只接收可信工单。

## 最小示例

在本目录准备 fig_example.py，内容如下。

    import matplotlib.pyplot as plt
    def make_figure():
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot([0, 1, 2], [2, 5, 3], lw=0.2)
        ax.set_xlabel("Time (s)")
        return fig

要求.json 示例

    {"journal":"Example","file_name":"Fig2.pdf","format":"PDF","width_mm":89,"max_height_mm":240,"dpi":300,"color_mode":"RGB","compression":null,"transparency_allowed":false,"fonts":"embed","min_line_width_pt":0.5,"max_file_size_mb":5}

运行 python -X utf8 export_artwork.py 要求.json fig_example.py out。示意输出为 out/Fig2.pdf 和 out/preflight.json。检查 checks.width_mm.measured 是否在 88.5 至 89.5 mm 内。每一项均有布尔 pass，all_pass 为其逻辑与。超过上限时保留失败记录。

## 导出与读回

- 保留数据和面板，限制图幅高度，按实际文本范围调整固定视窗。禁用脚本遗留的自动裁边设置。颜色按白底与原色的透明度加权。线宽下限覆盖坐标轴、网格、标记边缘和图元集合。
- TIFF 用目标 dpi 重新渲染，按 RGB、CMYK 或 Grayscale 输出。按需 LZW 无损压缩。检查单帧、模式、透明通道、压缩标签及两个方向的分辨率，由像素反算物理尺寸。普通 CMYK 转换不含印厂 ICC 校样。
- PDF 读页面、字体程序、可提取文本、实际描边、透明状态与软蒙版。从图像像素和放置矩阵计算最低有效 dpi。嵌入字体用 TrueType，转曲用字形路径。渲染既有热图不会增加原始观测细节。
- EPS 按 Matplotlib 输出结构检查文件头、页面、边框、字体资源、描边和位图放置。大图超限时尝试无损 Flate 压缩，解码需 PostScript Level 3。未在外部排版软件中验证可编辑性。大小按字节除以 1048576。

不更改不合规的目标值。缺字、极密图例、特殊自绘对象和过短图幅须核对最终画面。若输入不合法，先检查脚本返回值、路径与原始字段。若任务还要求 result.json，按真实 case.json 另行组织，不用示例覆盖输入。

参考 [Matplotlib](https://github.com/matplotlib/matplotlib) 的图元与后端分工，结合 [Pillow](https://github.com/python-pillow/Pillow) 的 TIFF 标签和 [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 的页面读取能力，把导出与文件测量分开。
