import math
from crt_canvas import (
    COL_BEAM_PEAK,
    COL_BORDER_BRIGHT,
    COL_GEMINI_CORE,
    COL_GEMINI_SPARK,
    COL_RED_PEAK,
    COL_RED_SPARK,
    COL_TEXT_MUTED,
    CRTCanvas,
    gemini_color,
    lerp_rgb,
    rgb,
)

_PHI = (1.0 + math.sqrt(5.0)) * 0.5
_ICO_LEN = math.sqrt(1.0 + _PHI * _PHI)

ICO_VERTS: tuple[tuple[float, float, float], ...] = tuple(
    (x / _ICO_LEN, y / _ICO_LEN, z / _ICO_LEN)
    for x, y, z in (
        (-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0),
        (0, -1, _PHI), (0, 1, _PHI), (0, -1, -_PHI), (0, 1, -_PHI),
        (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1),
    )
)

ICO_EDGES: tuple[tuple[int, int], ...] = tuple(
    (i, j)
    for i in range(len(ICO_VERTS))
    for j in range(i + 1, len(ICO_VERTS))
    if abs(math.dist(ICO_VERTS[i], ICO_VERTS[j]) - 2.0 / _ICO_LEN) < 0.15
)

TESS_VERTS_4D: tuple[tuple[float, float, float, float], ...] = tuple(
    (
        -1.0 if (m & 1) == 0 else 1.0,
        -1.0 if (m & 2) == 0 else 1.0,
        -1.0 if (m & 4) == 0 else 1.0,
        -1.0 if (m & 8) == 0 else 1.0,
    )
    for m in range(16)
)

TESS_EDGES_4D: tuple[tuple[int, int], ...] = tuple(
    (i, j) for i in range(16) for j in range(i + 1, 16) if bin(i ^ j).count("1") == 1
)

# 预计算6种拓扑互不重复的三维多面体顶点与棱表(星形八面体/正八面体/正十二面体/正二十面体/3D环面多面体)
_MERKABA_S = 1.0 / math.sqrt(3.0)
MERKABA_VERTS: tuple[tuple[float, float, float], ...] = (
    (_MERKABA_S, _MERKABA_S, _MERKABA_S),
    (_MERKABA_S, -_MERKABA_S, -_MERKABA_S),
    (-_MERKABA_S, _MERKABA_S, -_MERKABA_S),
    (-_MERKABA_S, -_MERKABA_S, _MERKABA_S),
    (-_MERKABA_S, -_MERKABA_S, -_MERKABA_S),
    (-_MERKABA_S, _MERKABA_S, _MERKABA_S),
    (_MERKABA_S, -_MERKABA_S, _MERKABA_S),
    (_MERKABA_S, _MERKABA_S, -_MERKABA_S),
)
MERKABA_EDGES: tuple[tuple[int, int], ...] = (
    (0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3),
    (4, 5), (4, 6), (4, 7), (5, 6), (5, 7), (6, 7),
)

OCTA_VERTS: tuple[tuple[float, float, float], ...] = (
    (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0),
    (0.0, 1.0, 0.0), (0.0, -1.0, 0.0),
    (0.0, 0.0, 1.0), (0.0, 0.0, -1.0),
)
OCTA_EDGES: tuple[tuple[int, int], ...] = tuple(
    (i, j) for i in range(6) for j in range(i + 1, 6) if (i // 2) != (j // 2)
)

_CUBE_S = 1.0 / math.sqrt(3.0)
CUBE_VERTS: tuple[tuple[float, float, float], ...] = tuple(
    (
        -_CUBE_S if (m & 1) == 0 else _CUBE_S,
        -_CUBE_S if (m & 2) == 0 else _CUBE_S,
        -_CUBE_S if (m & 4) == 0 else _CUBE_S,
    )
    for m in range(8)
)
CUBE_EDGES: tuple[tuple[int, int], ...] = tuple(
    (i, j) for i in range(8) for j in range(i + 1, 8) if bin(i ^ j).count("1") == 1
)

_DOD_RAW: list[tuple[float, float, float]] = []
for _sx in (-1.0, 1.0):
    for _sy in (-1.0, 1.0):
        for _sz in (-1.0, 1.0):
            _DOD_RAW.append((_sx, _sy, _sz))
for _sa in (-1.0, 1.0):
    for _sb in (-1.0, 1.0):
        _DOD_RAW.append((0.0, _sa / _PHI, _sb * _PHI))
        _DOD_RAW.append((_sa / _PHI, _sb * _PHI, 0.0))
        _DOD_RAW.append((_sa * _PHI, 0.0, _sb / _PHI))
_DOD_LEN = math.sqrt(3.0)
DODECA_VERTS: tuple[tuple[float, float, float], ...] = tuple(
    (vx / _DOD_LEN, vy / _DOD_LEN, vz / _DOD_LEN) for vx, vy, vz in _DOD_RAW
)
DODECA_EDGES: tuple[tuple[int, int], ...] = tuple(
    (i, j)
    for i in range(len(DODECA_VERTS))
    for j in range(i + 1, len(DODECA_VERTS))
    if abs(math.dist(DODECA_VERTS[i], DODECA_VERTS[j]) - (2.0 / _PHI) / _DOD_LEN) < 0.08
)

_TOR_NU, _TOR_NV = 10, 5
_TOR_VERTS_L: list[tuple[float, float, float]] = []
_TOR_EDGES_L: list[tuple[int, int]] = []
for _ui in range(_TOR_NU):
    _au = (_ui / _TOR_NU) * math.tau
    for _vi in range(_TOR_NV):
        _av = (_vi / _TOR_NV) * math.tau
        _rr = 0.72 + 0.30 * math.cos(_av)
        _TOR_VERTS_L.append((_rr * math.cos(_au), _rr * math.sin(_au), 0.30 * math.sin(_av)))
        _cur = _ui * _TOR_NV + _vi
        _TOR_EDGES_L.append((_cur, _ui * _TOR_NV + ((_vi + 1) % _TOR_NV)))
        _TOR_EDGES_L.append((_cur, ((_ui + 1) % _TOR_NU) * _TOR_NV + _vi))
TORUS_VERTS: tuple[tuple[float, float, float], ...] = tuple(_TOR_VERTS_L)
TORUS_EDGES: tuple[tuple[int, int], ...] = tuple(_TOR_EDGES_L)

# 紧凑型5x5硬朗赛博点阵字模（每字符5行，每行5位整数掩码）
_FONT_5X5: dict[str, tuple[int, int, int, int, int]] = {
    "A": (0b01110, 0b10001, 0b11111, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b11110, 0b10001, 0b11110),
    "C": (0b01111, 0b10000, 0b10000, 0b10000, 0b01111),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b11110, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b11110, 0b10000, 0b10000),
    "G": (0b01111, 0b10000, 0b10111, 0b10001, 0b01111),
    "H": (0b10001, 0b10001, 0b11111, 0b10001, 0b10001),
    "I": (0b11111, 0b00100, 0b00100, 0b00100, 0b11111),
    "J": (0b00111, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10010, 0b10100, 0b11000, 0b10100, 0b10010),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b11110, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b11110, 0b10100, 0b10010),
    "S": (0b01111, 0b10000, 0b01110, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b01010, 0b00100, 0b01010, 0b10001),
    "Y": (0b10001, 0b01010, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00010, 0b00100, 0b01000, 0b11111),
    "0": (0b01110, 0b10011, 0b10101, 0b11001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00110, 0b01000, 0b11111),
    "3": (0b11110, 0b00001, 0b01110, 0b00001, 0b11110),
    "4": (0b10010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b11110),
    "6": (0b01111, 0b10000, 0b11110, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b00100),
    "8": (0b01110, 0b10001, 0b01110, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b01111, 0b00001, 0b11110),
    "!": (0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00110, 0b00000, 0b00100),
    ":": (0b00000, 0b00100, 0b00000, 0b00100, 0b00000),
    "-": (0b00000, 0b00000, 0b11111, 0b00000, 0b00000),
    "+": (0b00100, 0b00100, 0b11111, 0b00100, 0b00100),
    "=": (0b00000, 0b11111, 0b00000, 0b11111, 0b00000),
    "/": (0b00001, 0b00010, 0b00100, 0b01000, 0b10000),
    ">": (0b10000, 0b01000, 0b00100, 0b01000, 0b10000),
    "<": (0b00001, 0b00010, 0b00100, 0b00010, 0b00001),
    "~": (0b00000, 0b01101, 0b10010, 0b00000, 0b00000),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00100),
    " ": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
}


def rot3d(x: float, y: float, z: float, rx: float, ry: float, rz: float) -> tuple[float, float, float]:
    cx, sx = math.cos(rx), math.sin(rx)
    y, z = y * cx - z * sx, y * sx + z * cx
    cy, sy = math.cos(ry), math.sin(ry)
    x, z = x * cy + z * sy, -x * sy + z * cy
    cz, sz = math.cos(rz), math.sin(rz)
    x, y = x * cz - y * sz, x * sz + y * cz
    return x, y, z


def proj_subpixel(
    x: float,
    y: float,
    z: float,
    scx: float,
    scy: float,
    scale: float,
    cam_dist: float = 3.6,
) -> tuple[float, float, float]:
    denom = max(0.35, cam_dist + z)
    f = scale * cam_dist / denom
    return scx + x * f, scy + y * f, denom


def draw_big_banner(
    canvas: CRTCanvas,
    cx: int,
    cy: int,
    text: str,
    fg: int = COL_BEAM_PEAK,
    fill_ch: str = "█",
    scale_x: int = 2,
    scale_y: int = 1,
    glow: int = 225,
    clip: tuple[int, int, int, int] | None = None,
) -> None:
    s = text.upper()
    char_w = 5 * scale_x
    gap = scale_x
    total_w = len(s) * char_w + max(0, len(s) - 1) * gap
    total_h = 5 * scale_y
    start_x = cx - total_w // 2
    start_y = cy - total_h // 2
    rx0, ry0, rw, rh = clip if clip else (0, 0, canvas.width, canvas.height)
    for idx_c, ch in enumerate(s):
        glyph = _FONT_5X5.get(ch, _FONT_5X5[" "])
        ox = start_x + idx_c * (char_w + gap)
        for gy in range(5):
            row_bits = glyph[gy]
            for gx in range(5):
                if (row_bits >> (4 - gx)) & 1:
                    for dy in range(scale_y):
                        py = start_y + gy * scale_y + dy
                        if py < ry0 or py >= ry0 + rh:
                            continue
                        for dx in range(scale_x):
                            px = ox + gx * scale_x + dx
                            if rx0 <= px < rx0 + rw:
                                canvas.put(px, py, fill_ch, fg, glow=glow)


def render_wireframe_icosahedron(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    rx: float,
    ry: float,
    rz: float,
    scale_ratio: float = 0.78,
    lum: float = 0.90,
    color: int | None = None,
) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.45 * scale_ratio
    pts2d: list[tuple[float, float, float]] = []
    for vx, vy, vz in ICO_VERTS:
        tx, ty, tz = rot3d(vx, vy, vz, rx, ry, rz)
        pts2d.append(proj_subpixel(tx, ty, tz, scx, scy, rad))
    for i, j in ICO_EDGES:
        p1, p2 = pts2d[i], pts2d[j]
        depth_lum = max(0.28, min(1.0, lum * (4.3 - (p1[2] + p2[2]) * 0.35)))
        canvas.draw_braille_line(p1[0], p1[1], p2[0], p2[1], lum=depth_lum, clip_rect=rect, color=color)
    peak_c = COL_RED_PEAK if canvas.red_mode else (lerp_rgb(color, COL_BEAM_PEAK, 0.55) if color is not None else COL_BEAM_PEAK)
    for px, py, pz in pts2d:
        cx_i, cy_i = int(px) >> 1, int(py) >> 2
        if x0 <= cx_i < x0 + w and y0 <= cy_i < y0 + h and pz < 3.6:
            canvas.put(cx_i, cy_i, "*", peak_c, glow=220)


def render_wireframe_cube(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    rx: float,
    ry: float,
    rz: float,
    scale_ratio: float = 0.52,
    lum: float = 0.95,
    color: int | None = None,
) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.45 * scale_ratio
    pts2d: list[tuple[float, float, float]] = []
    for vx, vy, vz in CUBE_VERTS:
        tx, ty, tz = rot3d(vx, vy, vz, rx, ry, rz)
        pts2d.append(proj_subpixel(tx, ty, tz, scx, scy, rad))
    for i, j in CUBE_EDGES:
        p1, p2 = pts2d[i], pts2d[j]
        depth_lum = max(0.32, min(1.0, lum * (4.3 - (p1[2] + p2[2]) * 0.35)))
        canvas.draw_braille_line(p1[0], p1[1], p2[0], p2[1], lum=depth_lum, clip_rect=rect, color=color)
    peak_c = COL_RED_PEAK if canvas.red_mode else (lerp_rgb(color, COL_BEAM_PEAK, 0.55) if color is not None else COL_BEAM_PEAK)
    for px, py, pz in pts2d:
        cx_i, cy_i = int(px) >> 1, int(py) >> 2
        if x0 <= cx_i < x0 + w and y0 <= cy_i < y0 + h and pz < 3.65:
            canvas.put(cx_i, cy_i, "+", peak_c, glow=230)


def render_4d_tesseract(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    t_sec: float,
    scale_ratio: float = 0.72,
    lum: float = 0.92,
) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.34 * scale_ratio
    ang_xw = t_sec * 1.15
    ang_yz = t_sec * 0.78
    cxw, sxw = math.cos(ang_xw), math.sin(ang_xw)
    cyz, syz = math.cos(ang_yz), math.sin(ang_yz)
    pts2d: list[tuple[float, float, float]] = []
    for vx, vy, vz, vw in TESS_VERTS_4D:
        nx = vx * cxw - vw * sxw
        nw = vx * sxw + vw * cxw
        ny = vy * cyz - vz * syz
        nz = vy * syz + vz * cyz
        w_persp = 1.9 / max(0.55, 3.0 - nw * 0.65)
        rx3, ry3, rz3 = rot3d(nx * w_persp * 0.6, ny * w_persp * 0.6, nz * w_persp * 0.6, 0.45, t_sec * 0.52, 0.2)
        pts2d.append(proj_subpixel(rx3, ry3, rz3, scx, scy, rad))
    for i, j in TESS_EDGES_4D:
        p1, p2 = pts2d[i], pts2d[j]
        dlum = max(0.25, min(1.0, lum * (4.1 - (p1[2] + p2[2]) * 0.34)))
        canvas.draw_braille_line(p1[0], p1[1], p2[0], p2[1], lum=dlum, clip_rect=rect)


def _gemini_brand_color(u: float, v: float, red_mode: bool = False) -> int:
    g = max(0.0, min(1.0, 0.44 - 0.50 * u + 0.56 * v))
    if red_mode:
        if g < 0.42:
            return lerp_rgb(rgb(252, 92, 88), rgb(218, 18, 26), g / 0.42)
        if g < 0.74:
            return lerp_rgb(rgb(218, 18, 26), rgb(156, 10, 16), (g - 0.42) / 0.32)
        return lerp_rgb(rgb(156, 10, 16), rgb(246, 54, 58), (g - 0.74) / 0.26)
    if g < 0.42:
        return lerp_rgb(rgb(82, 178, 255), rgb(66, 133, 244), g / 0.42)
    if g < 0.74:
        return lerp_rgb(rgb(66, 133, 244), rgb(155, 114, 203), (g - 0.42) / 0.32)
    return lerp_rgb(rgb(155, 114, 203), rgb(217, 101, 112), (g - 0.74) / 0.26)


# 按索引0..5渲染6种完全不重复的多面体线框(星形八面体/正八面体/正十二面体/正二十面体/3D环面多面体/4D超立方体)
def render_distinct_polyhedron(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    poly_idx: int,
    t_sec: float,
    scale_ratio: float = 0.68,
    lum: float = 0.90,
) -> None:
    kind = poly_idx % 6
    if kind == 3:
        render_wireframe_icosahedron(canvas, rect, t_sec * 0.9, t_sec * 1.25, 0.2, scale_ratio=scale_ratio, lum=lum)
        return
    if kind == 5:
        render_4d_tesseract(canvas, rect, t_sec * 0.95, scale_ratio=scale_ratio * 0.94, lum=lum)
        return

    if kind == 0:
        verts, edges = MERKABA_VERTS, MERKABA_EDGES
        rx, ry, rz = t_sec * 0.85, t_sec * 1.32, t_sec * 0.45
    elif kind == 1:
        verts, edges = OCTA_VERTS, OCTA_EDGES
        rx, ry, rz = 0.42 + math.sin(t_sec * 1.1) * 0.28, t_sec * 1.48, 0.18
    elif kind == 2:
        verts, edges = DODECA_VERTS, DODECA_EDGES
        rx, ry, rz = t_sec * 0.72, -t_sec * 1.12, 0.32
    else:
        verts, edges = TORUS_VERTS, TORUS_EDGES
        rx, ry, rz = 0.92 + math.sin(t_sec * 0.9) * 0.32, t_sec * 1.18, t_sec * 0.55

    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.45 * scale_ratio
    pts2d: list[tuple[float, float, float]] = []
    for vx, vy, vz in verts:
        tx, ty, tz = rot3d(vx, vy, vz, rx, ry, rz)
        pts2d.append(proj_subpixel(tx, ty, tz, scx, scy, rad))
    for i, j in edges:
        p1, p2 = pts2d[i], pts2d[j]
        depth_lum = max(0.28, min(1.0, lum * (4.3 - (p1[2] + p2[2]) * 0.35)))
        canvas.draw_braille_line(p1[0], p1[1], p2[0], p2[1], lum=depth_lum, clip_rect=rect)
    if kind in (0, 1, 2):
        peak_c = COL_RED_PEAK if canvas.red_mode else COL_BEAM_PEAK
        for px, py, pz in pts2d:
            cx_i, cy_i = int(px) >> 1, int(py) >> 2
            if x0 <= cx_i < x0 + w and y0 <= cy_i < y0 + h and pz < 3.55:
                canvas.put(cx_i, cy_i, "*" if kind != 2 else ".", peak_c, glow=190)


# 渲染超扁平且具备官方蓝-紫-珊瑚粉渐变的3D旋转平面Google Gemini图标
def render_3d_gemini_sparkle(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    t_sec: float,
    pulse: float = 0.0,
    scale_mul: float = 1.0,
) -> None:
    x0, y0, w, h = rect
    cx = x0 + w * 0.5
    cy = y0 + h * 0.5
    radius = min(w * 0.44, h * 0.88) * (0.86 + pulse * 0.10) * scale_mul
    if radius < 3.0:
        return

    yaw = t_sec * 1.35
    pitch = math.sin(t_sec * 0.75) * 0.06
    roll = 0.0

    ux_x, ux_y, ux_z = rot3d(1.0, 0.0, 0.0, pitch, yaw, roll)
    uy_x, uy_y, uy_z = rot3d(0.0, 1.0, 0.0, pitch, yaw, roll)
    uz_x, uz_y, uz_z = rot3d(0.0, 0.0, 1.0, pitch, yaw, roll)

    half_thick = 0.012
    cam_d = 4.2
    exp_p = 0.58
    aspect_v = 1.05

    face_sign = -1.0 if uz_z >= 0.0 else 1.0
    plane_off = face_sign * half_thick
    px0, py0, pz0 = uz_x * plane_off, uz_y * plane_off, uz_z * plane_off
    nx, ny, nz = uz_x * face_sign, uz_y * face_sign, uz_z * face_sign

    ndotl = abs(nx * (-0.30) + ny * (-0.35) + nz * (-0.88))
    spec_flash = (max(0.0, abs(nz)) ** 16) * 0.24

    x_min = max(x0, int(cx - radius * 1.12))
    x_max = min(x0 + w, int(cx + radius * 1.12) + 1)
    y_min = max(y0, int(cy - radius * 0.60))
    y_max = min(y0 + h, int(cy + radius * 0.60) + 1)
    inv_r = 1.0 / radius

    for sy in range(y_min, y_max):
        vy_scr = (sy - cy) * 2.0 * inv_r
        for sx in range(x_min, x_max):
            vx_scr = (sx - cx) * inv_r
            dx, dy, dz = vx_scr, vy_scr, cam_d
            denom = dx * nx + dy * ny + dz * nz
            if abs(denom) < 1e-4:
                continue
            t_hit = (px0 * nx + py0 * ny + (pz0 + cam_d) * nz) / denom
            if t_hit <= 0.1:
                continue
            hx, hy, hz = dx * t_hit, dy * t_hit, -cam_d + dz * t_hit
            rx_loc = (hx - px0) * ux_x + (hy - py0) * ux_y + (hz - pz0) * ux_z
            ry_loc = (hx - px0) * uy_x + (hy - py0) * uy_y + (hz - pz0) * uy_z
            ax = abs(rx_loc)
            ay = abs(ry_loc) / aspect_v
            if ax <= 1.04 and ay <= 1.04:
                star_metric = (ax ** exp_p) + (ay ** exp_p)
                if star_metric <= 1.0:
                    brand_c = _gemini_brand_color(rx_loc, ry_loc, canvas.red_mode)
                    lum = min(1.0, max(0.42, 0.48 + ndotl * 0.46 + pulse * 0.08))
                    canvas.put_color_shade(sx, sy, lum, brand_c, z=hz, spec=spec_flash)

    # 绘制紧贴超薄平面的彩色渐变亚像素轮廓边
    scx = cx * 2.0
    scy = cy * 4.0
    sub_scale = radius * 2.0
    n_seg = 96
    pts: list[tuple[float, float, int]] = []
    inv_exp = 2.0 / exp_p

    for i in range(n_seg + 1):
        ang = (i / n_seg) * 2.0 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        lx_p = math.copysign(abs(ca) ** inv_exp, ca)
        ly_p = math.copysign(abs(sa) ** inv_exp, sa) * aspect_v
        fx = lx_p * ux_x + ly_p * uy_x + px0
        fy = lx_p * ux_y + ly_p * uy_y + py0
        fz = lx_p * ux_z + ly_p * uy_z + pz0
        fp = proj_subpixel(fx, fy, fz, scx, scy, sub_scale, cam_dist=cam_d)
        pts.append((fp[0], fp[1], _gemini_brand_color(lx_p, ly_p, canvas.red_mode)))

    for i in range(n_seg):
        p0, p1 = pts[i], pts[i + 1]
        canvas.draw_braille_line(p0[0], p0[1], p1[0], p1[1], lum=1.0, clip_rect=rect, color=p0[2])


# 渲染真彩皇家紫果身与鲜翠绿五裂萼片冠的3D旋转茄子模型
def render_3d_eggplant(canvas: CRTCanvas, rect: tuple[int, int, int, int], t_sec: float, pulse: float = 0.0) -> None:
    x0, y0, w, h = rect
    cx = x0 + w * 0.5
    cy = y0 + h * 0.5
    sc = min(w * 0.38, h * 0.78) * (0.88 + pulse * 0.1)
    ry_ang = t_sec * 1.65
    rx_ang = 0.32 + math.sin(t_sec * 1.2) * 0.15
    col_calyx = rgb(46, 212, 110)
    for iv in range(34):
        v = iv / 33.0
        yy = (v - 0.5) * 1.9
        rad = math.sin(v * math.pi) * (0.36 + 0.34 * v)
        bend_x = (1.0 - v) ** 2 * 0.28
        is_calyx = v < 0.19
        body_col = lerp_rgb(rgb(112, 34, 190), rgb(168, 72, 244), v * 0.65)
        for iu in range(38):
            ang = (iu / 38.0) * 2.0 * math.pi
            r_local = rad * (1.0 + 0.20 * math.cos(5.0 * ang) if is_calyx else 1.0)
            px = bend_x + math.cos(ang) * r_local
            pz = math.sin(ang) * r_local
            py = yy
            tx, ty, tz = rot3d(px, py, pz, rx_ang, ry_ang, -0.22)
            nx, ny, nz = rot3d(math.cos(ang), (v - 0.5) * 0.5, math.sin(ang), rx_ang, ry_ang, -0.22)
            diff = max(0.0, -0.45 * nx - 0.55 * ny - 0.70 * nz)
            spec = 0.0 if is_calyx else (max(0.0, -nz) ** 10) * 0.55
            lum = min(1.0, 0.28 + diff * 0.72)
            sx = int(round(cx + tx * sc))
            sy = int(round(cy + ty * sc * 0.5))
            if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                canvas.put_color_shade(sx, sy, lum, col_calyx if is_calyx else body_col, z=tz, spec=spec)


# 渲染熟透鲜番茄红果身与嫩绿六星果蒂的3D旋转番茄模型
def render_3d_tomato(canvas: CRTCanvas, rect: tuple[int, int, int, int], t_sec: float, pulse: float = 0.0) -> None:
    x0, y0, w, h = rect
    cx = x0 + w * 0.5
    cy = y0 + h * 0.5
    sc = min(w * 0.38, h * 0.78) * (0.86 + pulse * 0.12)
    spin = t_sec * 1.6
    rx_ang = 0.46
    col_leaf = rgb(52, 228, 108)
    for iv in range(30):
        theta = (iv / 29.0) * math.pi
        st, ct = math.sin(theta), math.cos(theta)
        tom_col = lerp_rgb(rgb(232, 34, 46), rgb(255, 86, 54), st * 0.45)
        for iu in range(44):
            phi = (iu / 44.0) * 2.0 * math.pi + spin
            is_leaf = theta < 0.44 and (theta < 0.18 or math.cos(6.0 * phi) > 0.15)
            rib = (1.12 if is_leaf else 1.0) - 0.06 * math.cos(6.0 * phi) * st
            px = st * math.cos(phi) * rib * 0.92
            pz = st * math.sin(phi) * rib * 0.92
            py = -ct * (0.80 if is_leaf else 0.74)
            tx, ty, tz = rot3d(px, py, pz, rx_ang, 0.0, 0.10)
            nx, ny, nz = rot3d(px, py * 1.2, pz, rx_ang, 0.0, 0.10)
            nl = max(1e-5, math.sqrt(nx * nx + ny * ny + nz * nz))
            diff = max(0.0, (-0.4 * nx - 0.6 * ny - 0.7 * nz) / nl)
            spec = 0.0 if is_leaf else (max(0.0, -nz / nl) ** 12) * 0.58
            lum = min(1.0, (0.55 if is_leaf else 0.28) + diff * 0.68)
            sx = int(round(cx + tx * sc))
            sy = int(round(cy + ty * sc * 0.5))
            if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                canvas.put_color_shade(sx, sy, lum, col_leaf if is_leaf else tom_col, z=tz - (0.08 if is_leaf else 0.0), spec=spec)


# 渲染橘金奶油毛色、深褐M虎斑纹、粉红内耳鼻头与翡翠绿猫眼的3D虎斑猫模型
def render_3d_tabby_cat(canvas: CRTCanvas, rect: tuple[int, int, int, int], t_sec: float, purr: float = 0.0) -> None:
    x0, y0, w, h = rect
    cx = x0 + w * 0.5
    cy = y0 + h * 0.52
    sc = min(w * 0.36, h * 0.76) * (0.90 + purr * 0.06)
    yaw = math.sin(t_sec * 1.8) * 0.38
    tilt = math.sin(t_sec * 3.6) * 0.10
    col_fur_orange = rgb(244, 156, 48)
    col_fur_cream = rgb(254, 226, 168)
    col_stripe_dark = rgb(132, 58, 20)
    col_ear_pink = rgb(246, 126, 182)
    col_eye_green = rgb(64, 232, 160)
    col_nose_pink = rgb(252, 118, 142)

    for iv in range(26):
        th = (iv / 25.0) * math.pi
        st, ct = math.sin(th), math.cos(th)
        for iu in range(38):
            ph = (iu / 38.0) * 2.0 * math.pi
            px = st * math.cos(ph) * 0.78
            py = -ct * 0.66
            pz = st * math.sin(ph) * 0.68
            is_stripe = abs(math.sin(py * 9.5)) > 0.76 and abs(px) > 0.24
            is_muzzle = py > 0.12 and abs(px) < 0.34 and pz < -0.35
            fur_c = col_stripe_dark if is_stripe else (col_fur_cream if is_muzzle else col_fur_orange)
            tx, ty, tz = rot3d(px, py, pz, 0.15, yaw, tilt)
            nx, ny, nz = rot3d(px, py, pz, 0.15, yaw, tilt)
            nl = max(1e-5, math.sqrt(nx * nx + ny * ny + nz * nz))
            lum = min(1.0, 0.28 + max(0.0, (-0.3 * nx - 0.5 * ny - 0.8 * nz) / nl) * 0.72)
            sx = int(round(cx + tx * sc))
            sy = int(round(cy + ty * sc * 0.5))
            if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                canvas.put_color_shade(sx, sy, lum, fur_c, z=tz)

    for side in (-1.0, 1.0):
        for h_t in range(12):
            f = h_t / 11.0
            r_cone = (1.0 - f) * 0.24
            for a_i in range(12):
                a = (a_i / 12.0) * 2.0 * math.pi
                ex = side * (0.42 + f * 0.12) + math.cos(a) * r_cone
                ey = -0.52 - f * 0.46
                ez = math.sin(a) * r_cone
                is_inner_ear = math.sin(a) < -0.25 and 0.15 < f < 0.82
                tx, ty, tz = rot3d(ex, ey, ez, 0.15, yaw, tilt)
                sx = int(round(cx + tx * sc))
                sy = int(round(cy + ty * sc * 0.5))
                if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                    canvas.put_color_shade(sx, sy, 0.58 + f * 0.35, col_ear_pink if is_inner_ear else col_fur_orange, z=tz)
        ex, ey, _ = rot3d(side * 0.28, -0.10, -0.66, 0.15, yaw, tilt)
        sx, sy = int(round(cx + ex * sc)), int(round(cy + ey * sc * 0.5))
        if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
            canvas.put(sx, sy, "@", col_eye_green, glow=245)
        for wk in (-1, 0, 1):
            wx0, wy0, _ = rot3d(side * 0.52, 0.06 + wk * 0.09, -0.45, 0.15, yaw, tilt)
            wx1, wy1, _ = rot3d(side * 1.08, 0.02 + wk * 0.14, -0.35, 0.15, yaw, tilt)
            canvas.draw_braille_line(
                (cx + wx0 * sc) * 2.0,
                (cy + wy0 * sc * 0.5) * 4.0,
                (cx + wx1 * sc) * 2.0,
                (cy + wy1 * sc * 0.5) * 4.0,
                lum=0.95,
                clip_rect=rect,
                color=rgb(248, 250, 252),
            )
    nx_p, ny_p, _ = rot3d(0.0, 0.06, -0.70, 0.15, yaw, tilt)
    nsx, nsy = int(round(cx + nx_p * sc)), int(round(cy + ny_p * sc * 0.5))
    if x0 <= nsx < x0 + w and y0 <= nsy < y0 + h:
        canvas.put(nsx, nsy, "v", col_nose_pink, glow=225)
    mx_p, my_p, _ = rot3d(0.0, -0.36, -0.62, 0.15, yaw, tilt)
    msx, msy = int(round(cx + mx_p * sc)), int(round(cy + my_p * sc * 0.5))
    if x0 <= msx < x0 + w and y0 <= msy < y0 + h:
        canvas.put(msx, msy, "M", col_stripe_dark, glow=180)
    tail_pts: list[tuple[float, float]] = []
    for ti in range(18):
        tf = ti / 17.0
        tx_raw = 0.55 + tf * 0.65
        ty_raw = 0.45 - tf * 0.75 + math.sin(t_sec * 5.0 + tf * 4.0) * 0.14
        tx, ty, _ = rot3d(tx_raw, ty_raw, 0.25, 0.15, yaw, tilt)
        tail_pts.append(((cx + tx * sc) * 2.0, (cy + ty * sc * 0.5) * 4.0))
    for i in range(len(tail_pts) - 1):
        canvas.draw_braille_line(
            tail_pts[i][0], tail_pts[i][1], tail_pts[i + 1][0], tail_pts[i + 1][1], lum=0.92, clip_rect=rect, color=col_fur_orange
        )


# 渲染参数化3D心形晶体（支持split裂痕分离与dissolve落屑渐进消散特效）
def render_3d_heart(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    t_sec: float,
    pulse: float = 0.0,
    split_gap: float = 0.0,
    dissolve: float = 0.0,
    front_facing: bool = False,
) -> None:
    x0, y0, w, h = rect
    cx = x0 + w * 0.5
    cy = y0 + h * (0.44 if dissolve > 0.01 else 0.52)
    shrink = max(0.35, 1.0 - dissolve * 0.28) if dissolve > 0.0 else 1.0
    sc = min(w * 0.36, h * 0.72) * (0.82 + pulse * 0.14) * shrink
    ry_ang = (math.sin(t_sec * 1.65) * 0.26) if front_facing else (t_sec * 1.25)
    col_h_hi = rgb(255, 76, 108) if canvas.red_mode else rgb(248, 98, 146)
    col_h_lo = rgb(168, 18, 32) if canvas.red_mode else rgb(164, 42, 96)
    col_void_h = rgb(14, 2, 4) if canvas.red_mode else rgb(8, 10, 20)

    for iu in range(56):
        u = (iu / 56.0) * 2.0 * math.pi
        su = math.sin(u)
        hx = su ** 3
        hy = -(13.0 * math.cos(u) - 5.0 * math.cos(2 * u) - 2.0 * math.cos(3 * u) - math.cos(4 * u)) / 16.0
        for iz in range(15):
            zf = (iz / 14.0 - 0.5) * 2.0
            profile = math.sqrt(max(0.0, 1.0 - zf * zf))
            px = hx * (0.35 + 0.65 * profile)
            py = hy * (0.35 + 0.65 * profile)
            pz = zf * 0.38 * (1.0 - abs(hx) * 0.35)
            side_s = 1.0 if px >= 0.0 else -1.0
            if split_gap > 0.001:
                px += side_s * split_gap
                py += (0.08 if side_s > 0 else -0.06) * split_gap

            if dissolve > 0.001:
                h_noise = (((iu * 73) ^ (iz * 151) ^ ((iu + iz) * 29)) & 255) / 255.0
                center_d = min(1.0, abs(hx) * 0.55 + abs(zf) * 0.25 + max(0.0, (0.6 - hy) * 0.25))
                thresh = max(0.02, min(0.94, (1.0 - center_d) * 0.42 + h_noise * 0.56)) * 0.92
                if dissolve > thresh:
                    dt = (dissolve - thresh) / max(0.16, 1.02 - thresh)
                    if dt >= 1.0:
                        continue
                    px_f = px + side_s * dt * (0.18 + 0.52 * h_noise) + math.sin(t_sec * 3.8 + iu * 0.7) * 0.08 * dt
                    py_f = py + (dt ** 1.65) * (1.45 + 0.75 * h_noise)
                    pz_f = pz + (h_noise - 0.5) * 0.45 * dt
                    tx, ty, _ = rot3d(px_f, py_f, pz_f, 0.16, ry_ang, 0.0)
                    sx = int(round(cx + tx * sc))
                    sy = int(round(cy + ty * sc * 0.5))
                    if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                        frag_ch = "*" if dt < 0.22 else ("+" if dt < 0.44 else ("v" if dt < 0.66 else ("~" if dt < 0.82 else ".")))
                        frag_c = lerp_rgb(col_h_hi, col_void_h, min(0.88, dt * 0.90))
                        canvas.put(sx, sy, frag_ch, frag_c, glow=max(20, int(235 * (1.0 - dt))))
                    continue

            tx, ty, tz = rot3d(px, py, pz, 0.18, ry_ang, 0.0)
            nx, ny, nz = rot3d(px, py, zf * 0.9, 0.18, ry_ang, 0.0)
            nl = max(1e-5, math.sqrt(nx * nx + ny * ny + nz * nz))
            diff = max(0.0, (-0.38 * nx - 0.52 * ny - 0.76 * nz) / nl)
            fade_k = max(0.25, 1.0 - max(0.0, dissolve - 0.70) * 2.2) if dissolve > 0.0 else 1.0
            lum = min(1.0, (0.20 + diff * 0.72 + pulse * 0.12) * fade_k)
            sx = int(round(cx + tx * sc))
            sy = int(round(cy + ty * sc * 0.5))
            if x0 <= sx < x0 + w and y0 <= sy < y0 + h:
                if dissolve > 0.001 or front_facing:
                    c_body = lerp_rgb(col_h_lo, col_h_hi, min(1.0, diff * 1.15))
                    canvas.put_color_shade(sx, sy, lum, c_body, z=tz)
                else:
                    canvas.put_shade(sx, sy, lum, z=tz)


# 渲染3D经纬线虚拟行星地球仪
def render_3d_globe(canvas: CRTCanvas, rect: tuple[int, int, int, int], t_sec: float, build_p: float = 1.0) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.42
    ry_ang = t_sec * 1.1
    rx_ang = 0.38
    max_lat = max(2, int(7 * min(1.0, build_p)))
    for li in range(-max_lat + 1, max_lat):
        lat = (li / 7.0) * (math.pi * 0.46)
        clat, slat = math.cos(lat), math.sin(lat)
        prev = None
        for si in range(33):
            lon = (si / 32.0) * 2.0 * math.pi * min(1.0, build_p * 1.15)
            px, py, pz = clat * math.cos(lon), slat, clat * math.sin(lon)
            tx, ty, tz = rot3d(px, py, pz, rx_ang, ry_ang, 0.12)
            sp = proj_subpixel(tx, ty, tz, scx, scy, rad)
            if prev is not None:
                lum = 0.85 if tz < 0 else 0.28
                canvas.draw_braille_line(prev[0], prev[1], sp[0], sp[1], lum=lum, clip_rect=rect)
            prev = sp
    for mi in range(8):
        lon = (mi / 8.0) * math.pi
        prev = None
        for si in range(33):
            ang = (si / 32.0) * 2.0 * math.pi * min(1.0, build_p)
            px, py, pz = math.sin(ang) * math.cos(lon), math.cos(ang), math.sin(ang) * math.sin(lon)
            tx, ty, tz = rot3d(px, py, pz, rx_ang, ry_ang, 0.12)
            sp = proj_subpixel(tx, ty, tz, scx, scy, rad)
            if prev is not None:
                lum = 0.90 if tz < 0 else 0.30
                canvas.draw_braille_line(prev[0], prev[1], sp[0], sp[1], lum=lum, clip_rect=rect)
            prev = sp


# 渲染透视3D无限赛博地平线网格
def render_cyber_horizon(
    canvas: CRTCanvas,
    rect: tuple[int, int, int, int],
    t_sec: float,
    speed: float = 3.5,
    lum_scale: float = 0.85,
) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    horizon_sy = (y0 + h * 0.52) * 4.0
    bot_sy = (y0 + h - 1) * 4.0
    span_x = w * 1.05
    for i in range(-10, 11):
        top_x = scx + i * (span_x * 0.03)
        bot_x = scx + i * (span_x * 0.22)
        canvas.draw_braille_line(
            top_x, horizon_sy, bot_x, bot_sy, lum=max(0.22, (1.0 - abs(i) / 12.0) * lum_scale), clip_rect=rect
        )
    phase = (t_sec * speed) % 1.0
    for k in range(10):
        z_norm = (k + phase) / 10.0
        persp = z_norm * z_norm
        ry = horizon_sy + persp * (bot_sy - horizon_sy)
        half_w = span_x * (0.15 + 0.95 * persp)
        canvas.draw_braille_line(
            scx - half_w, ry, scx + half_w, ry, lum=min(1.0, (0.25 + 0.75 * persp) * lum_scale), clip_rect=rect
        )


# 渲染梅塔特隆神圣立方体与全视之眼几何图腾
def render_metatron_god_eye(canvas: CRTCanvas, rect: tuple[int, int, int, int], t_sec: float, pulse: float = 0.0) -> None:
    x0, y0, w, h = rect
    scx = (x0 + w * 0.5) * 2.0
    scy = (y0 + h * 0.5) * 4.0
    rad = min(w * 2.0, h * 3.6) * 0.38
    nodes: list[tuple[float, float]] = [(scx, scy)]
    for ring, r_mul in ((1, 0.48), (2, 0.94)):
        for k in range(6):
            ang = t_sec * (0.45 if ring == 1 else -0.3) + k * (math.pi / 3.0)
            nx = scx + math.cos(ang) * rad * r_mul
            ny = scy + math.sin(ang) * rad * r_mul
            nodes.append((nx, ny))
            canvas.draw_braille_circle(nx, ny, rad * 0.16, lum=0.52, segments=20, clip_rect=rect)
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if (i + j) % 2 == 0 or i == 0:
                canvas.draw_braille_line(nodes[i][0], nodes[i][1], nodes[j][0], nodes[j][1], lum=0.46, clip_rect=rect)
    eye_w = rad * (0.58 + pulse * 0.1)
    eye_h = rad * (0.28 + 0.06 * math.sin(t_sec * 3.0))
    prev_u = None
    prev_l = None
    for s in range(29):
        u = (s / 28.0 - 0.5) * 2.0
        ex = scx + u * eye_w
        ey_off = (1.0 - u * u) * eye_h
        pu = (ex, scy - ey_off)
        pl = (ex, scy + ey_off)
        if prev_u is not None:
            canvas.draw_braille_line(prev_u[0], prev_u[1], pu[0], pu[1], lum=0.98, clip_rect=rect)
            canvas.draw_braille_line(prev_l[0], prev_l[1], pl[0], pl[1], lum=0.98, clip_rect=rect)
        prev_u = pu
        prev_l = pl
    canvas.draw_braille_circle(scx, scy, eye_h * 0.72, lum=1.0, segments=24, clip_rect=rect)
    cx_i, cy_i = int(scx) >> 1, int(scy) >> 2
    if x0 <= cx_i < x0 + w and y0 <= cy_i < y0 + h:
        canvas.put(cx_i, cy_i, "*", COL_BEAM_PEAK, glow=255)
    for k in range(4):
        cx_c, cy_c = int(nodes[k + 1][0]) >> 1, int(nodes[k + 1][1]) >> 2
        if x0 <= cx_c < x0 + w and y0 <= cy_c < y0 + h:
            canvas.put(cx_c, cy_c, "+", COL_GEMINI_SPARK, glow=180)
