# 方法、参数与最小示例

## 按实际文件运行

PDF 可提供 required_labels 字符串数组和 min_font_size_pt，以真实提取文字与字号对照。TIFF 可用 max_pixels 限制总像素。canvas_text_outside 来自绘图前台画布，PDF 另查实际文本边界，二者都无法单独排除裁切。逐项查成品，核对 measured.sha256 与最终文件一致。未实测项保留原始要求及原因。

## 解析要求

核对原始 JSON 的字段、单位、容差和嵌套结构，逐项列出 file_name、格式、尺寸、分辨率、颜色、压缩、字体、透明度、线宽、字节上限和附加要求。检查平台给出的绘图脚本确实提供 make_figure()，只运行本题可信作图脚本。保留副本。Python 3.10+，Matplotlib 3.7+、Pillow 10+、PyMuPDF 1.24+，可用 pip install matplotlib pillow pymupdf。EPS 渲染需要系统 Ghostscript 10 的 gs 或 gswin64c。

## 导出

在工作区运行 python "/skills/weekly-skill/export_artwork.py" 要求.json 作图脚本.py /app/output。示例要求如下。

    {"file_name":"demo.tiff","format":"TIFF","width_mm":127,"height_mm":76.2,"dpi":300,"color_mode":"CMYK","compression":"LZW"}

示例脚本定义 def make_figure():，函数内 import matplotlib.pyplot as plt，执行 f,ax=plt.subplots()、ax.plot([1,2],[3,4]) 和 return f。对应示例为 demo.tiff（1500×900 px）和 preflight.json。支持扁平字段，另有 embed_fonts、vector、min_linewidth_pt、transparent、max_bytes、tolerance_mm 等。遇到字段别名、嵌套要求或额外指标，把脚本复制到工作区，按原配置扩充解码及实测，再用同一三参数入口运行。保留原键、原要求、测量方法和映射，不能通过删除难测项获得通过。

- 固定画布，用毫米除以 25.4 换英寸。优先调整实际布局和留白，避免 tight 裁切改变物理尺寸。按配置选择背景、字体、线宽，不能改点值或图例意义。
- TIFF 从 Figure 在目标分辨率重绘。回读像素、X/Y 分辨率及单位、色彩模式、通道和压缩标签，由像素和分辨率反推尺寸。要求 ICC 时另查真实配置文件，普通 CMYK 转换不代表有 ICC。内嵌原位图按放置尺寸另算有效分辨率。
- PDF 用页面框测量，读字体资源及字体程序、描边、文字和图像，确认关键数据图元仍为向量。图元存在不保证整图全矢量。检查透明度还要查看 ExtGState、软掩膜、组与图片。不能用保存时设置代替实测。
- EPS 看文件头、HiResBoundingBox、字体资源和图元。用 Ghostscript 安全模式实际解释再渲染。转换得到的 PDF 只作预览，不能替代 EPS 原文件的属性检查。透明度按工单先合成，确认重叠区域没有失真。

## 逐项判定

打开实际渲染图，检查四边、刻度、图例、数学符号及字形，比较原图文字清单与输出。非空像素仅证明能显示。脚本写出 checks 下逐项 required、measured、pass 和顶层 all_pass，按案例要求补充视觉检查和调整字段布局。任何未知、无法测量、单位未核实或超限项保留 false 和原因，取所有单项逻辑与重算 all_pass。小于上限用准确字节数和题定 MB/MiB。若失败，最小修改后重导，并对最后一次成品重新测量、记录哈希及实际工具版本。不要声称未测的软件兼容性。
## 调研与复用

星数为调研时的记录。

[matplotlib/matplotlib](https://github.com/matplotlib/matplotlib)（23,575 ★）、[pymupdf/PyMuPDF](https://github.com/pymupdf/PyMuPDF)（11,331 ★）。Matplotlib 控制输出，PyMuPDF 能回读 PDF 图元与字体。将导出参数与文件实测分离，未知项目保留未通过状态。 依赖以运行环境为准。调整字段或更换材料后先复跑最小示例，再用实际输入验证。
