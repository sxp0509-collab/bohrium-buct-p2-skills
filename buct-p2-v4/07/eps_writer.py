"""Single-page EPS via Matplotlib. Inspect the subset of PS emitted here, never run input PS."""
import io
import math
import re
import zlib
from pathlib import Path
from unittest.mock import patch

import matplotlib as mpl
import numpy as np
from matplotlib.backend_bases import RendererBase
from matplotlib.backends.backend_ps import RendererPS

_NUM = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
_PEN = re.compile(r'(?<!\S)(' + _NUM + r')\s+setlinewidth\b')
_PLACE = re.compile(
    r'\[([0-9+.\-eE\s]+)\]\s+concat\s+(' + _NUM + r')\s+(' + _NUM +
    r')\s+scale\s+/DataString\s+\d+\s+string\s+def\s+(\d+)\s+(\d+)\s+8\s+\[')


def _paths(self, gc, x, y, s, prop, angle, ismath=False, mtext=None):
    if not s.strip() or self._is_transparent(gc.get_rgb()):
        return
    # Use the base path renderer, including mathtext, keeping clipping and rotation.
    clone = self.new_gc()
    clone.copy_properties(gc)
    RendererBase.draw_text(self, clone, x, y, s, prop, angle, ismath, mtext)


def _image_writer(original):
    def draw_image(self, gc, x, y, im, transform=None):
        # The PS image operator discards alpha. Composite even transparent edge pixels.
        if im.shape[2] == 4 and np.any(im[..., 3] < 255):
            im = im.copy()
            a = im[:, :, 3:].astype(np.uint16)
            im[..., :3] = 255 - (((255 - im[..., :3]) * a + 127) // 255).astype(np.uint8)
            im[..., 3] = 255
        return original(self, gc, x, y, im, transform)
    return draw_image


def _inspect_eps(path):
    text = Path(path).read_bytes().decode('latin1')
    header, sep, body = text.partition('%%EndProlog')
    if (not sep or not header.startswith('%!PS-Adobe-') or 'EPSF-' not in header.splitlines()[0]
            or len(re.findall(r'(?m)^showpage\s*$', body)) != 1):
        raise ValueError('expected a single EPS figure')
    box = re.search(r'(?m)^%%HiResBoundingBox:\s*(.*)$', header)
    if not box:
        raise ValueError('no physical bounding box')
    x0, y0, x1, y1 = map(float, box[1].split())
    types = re.findall(r'/FontType\s+(\d+)\b', header)
    streams = re.findall(r'/sfnts\s*\[\s*<\s*[0-9A-Fa-f]{8}', header)
    show = re.search(r'\b(?:glyphshow|show|ashow|xshow|yshow|xyshow)\b', body)
    fonts = 'unknown'
    if (types and set(types) == {'42'} and len(streams) == len(types) and show
            and re.search(r'\bselectfont\b', body)):
        fonts = 'TrueType'
    elif not types and not show and not re.search(r'\b(?:findfont|selectfont|setfont)\b', body):
        fonts = 'outline'
    widths = list(map(float, _PEN.findall(body)))
    result = dict(width_mm=(x1-x0)*25.4/72, height_mm=(y1-y0)*25.4/72,
                  min_line_width_pt=min(widths, default=None), fonts=fonts,
                  transparency='unknown' if re.search(r'(?i)\.set\w*alpha\b|/SMask\b', body) else 'none')
    # Read the actual transform and pixel dimensions, including native unscaled images.
    count = len(re.findall(r'\bcolorimage\b', body))
    if count:
        dpis = []
        for mat, sx, sy, w, h in _PLACE.findall(body):
            a, b, c, d, _, _ = map(float, mat.split())
            dx, dy = abs(float(sx))*math.hypot(a, b), abs(float(sy))*math.hypot(c, d)
            if dx and dy:
                dpis.append(min(72*int(w)/dx, 72*int(h)/dy))
        # Older backends position the image with translate, without an affine concat.
        if not dpis:
            old=re.compile(r'translate\s+('+_NUM+r')\s+('+_NUM+r')\s+scale\s+/DataString\s+\d+\s+string\s+def\s+(\d+)\s+(\d+)\s+8\s+\[')
            for sx,sy,w,h in old.findall(body):
                if float(sx) and float(sy):
                    dpis.append(min(72*int(w)/abs(float(sx)),72*int(h)/abs(float(sy))))
        result['dpi'] = min(dpis) if len(dpis) == count else None
    return result


_HEX_BITMAP = re.compile(
    r'\{\s*currentfile DataString readhexstring pop\s*\}\s*bind false 3 colorimage\s*\n'
    r'([0-9A-Fa-f\s]+?)\s*grestore')


def _compress_bitmap(match):
    """For oversized images keep RGB samples exact via a Level 3 FlateDecode source."""
    raw = bytes.fromhex(match[1])
    packed = zlib.compress(raw, 9)
    if len(packed)+500 >= len(raw):
        return match[0]
    # Data strings have a 65535-byte limit. Split the *compressed* stream.
    blocks = '\n'.join('<'+packed[i:i+32000].hex('\n', -56)+'>'
                       for i in range(0, len(packed), 32000))
    return ('5 dict begin\n/Zblocks [\n'+blocks+'\n<> ] def\n/Zindex 0 def\n'
            '/Zimage { Zblocks Zindex get /Zindex Zindex 1 add def } /FlateDecode filter def\n'
            '{ Zimage DataString readstring pop } bind false 3 colorimage\n'
            'Zimage closefile\nend\ngrestore')


def export_eps(fig, path, req):
    """Save adjusted Matplotlib artwork and measure the final file. No distiller."""
    style = {'ps.fonttype': 42, 'ps.useafm': False, 'ps.usedistiller': False,
             'text.usetex': False, 'savefig.bbox': None, 'savefig.transparent': False}
    draw_text = _paths if req['fonts'] == 'outline' else RendererPS.draw_text
    buf = io.BytesIO()
    with mpl.rc_context(style), patch.object(RendererPS, 'draw_text', draw_text), \
            patch.object(RendererPS, 'draw_image', _image_writer(RendererPS.draw_image)):
        fig.savefig(buf, format='eps', dpi=math.ceil(float(req['dpi']))+1,
                    facecolor='white', transparent=False, orientation='portrait',
                    bbox_inches=getattr(fig, '_journal_box', None), pad_inches=0)
    head, mark, body = buf.getvalue().decode('latin1').partition('%%EndProlog')
    if not mark:
        raise ValueError('missing EPS prolog')
    # Marker pens can be rounded to a tenth of a point by the PS backend.
    floor = float(req['min_line_width_pt'] or 0)
    def enforce(match):
        return match[0] if float(match[1]) >= floor else f'{floor:.9f} setlinewidth'
    body = _PEN.sub(enforce, body)
    limit = float(req.get('max_file_size_mb') or math.inf)*1048576
    if len(head)+len(mark)+len(body) > limit and 'colorimage' in body:
        body = _HEX_BITMAP.sub(_compress_bitmap, body)
    Path(path).write_bytes((head+mark+body).encode('latin1'))
    return _inspect_eps(path)
