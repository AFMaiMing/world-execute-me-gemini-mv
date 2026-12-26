import ctypes
from ctypes import wintypes
import math
import os
import random
import sys
import time
import unicodedata


def rgb(r: int, g: int, b: int) -> int:
    return ((r & 0xFF) << 16) | ((g & 0xFF) << 8) | (b & 0xFF)


def unpack_rgb(c: int) -> tuple[int, int, int]:
    return (c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF


def lerp_rgb(c1: int, c2: int, t: float) -> int:
    if t <= 0.0:
        return c1
    if t >= 1.0:
        return c2
    r1, g1, b1 = (c1 >> 16) & 0xFF, (c1 >> 8) & 0xFF, c1 & 0xFF
    r2, g2, b2 = (c2 >> 16) & 0xFF, (c2 >> 8) & 0xFF, c2 & 0xFF
    return (int(r1 + (r2 - r1) * t) << 16) | (int(g1 + (g2 - g1) * t) << 8) | int(b1 + (b2 - b1) * t)


def scale_rgb(c: int, k: float) -> int:
    if k <= 0.0:
        return 0
    r = min(255, int(((c >> 16) & 0xFF) * k))
    g = min(255, int(((c >> 8) & 0xFF) * k))
    b = min(255, int((c & 0xFF) * k))
    return (r << 16) | (g << 8) | b


def add_rgb(c1: int, c2: int) -> int:
    r = min(255, ((c1 >> 16) & 0xFF) + ((c2 >> 16) & 0xFF))
    g = min(255, ((c1 >> 8) & 0xFF) + ((c2 >> 8) & 0xFF))
    b = min(255, (c1 & 0xFF) + (c2 & 0xFF))
    return (r << 16) | (g << 8) | b


# 严格贴合Google Gemini图标视觉美学的星芒蓝磷光控制点色阶
_GEMINI_STOPS: tuple[tuple[float, int], ...] = (
    (0.00, rgb(3, 7, 18)),
    (0.14, rgb(10, 24, 54)),
    (0.30, rgb(24, 62, 134)),
    (0.52, rgb(66, 133, 244)),
    (0.74, rgb(126, 176, 250)),
    (0.90, rgb(206, 228, 254)),
    (1.00, rgb(246, 251, 255)),
)

# Challenging your god手臂挥落瞬间起接管全局的纯正深邃血红色(Blood Red)磷光控制点色阶
_CRIMSON_STOPS: tuple[tuple[float, int], ...] = (
    (0.00, rgb(9, 1, 2)),
    (0.14, rgb(40, 3, 6)),
    (0.30, rgb(116, 8, 14)),
    (0.52, rgb(206, 16, 24)),
    (0.74, rgb(246, 44, 48)),
    (0.90, rgb(255, 134, 130)),
    (1.00, rgb(255, 226, 222)),
)


def _build_lut_from_stops(stops: tuple[tuple[float, int], ...]) -> tuple[int, ...]:
    lut: list[int] = []
    for i in range(256):
        v = i / 255.0
        col = stops[-1][1]
        for s_idx in range(len(stops) - 1):
            t0, c0 = stops[s_idx]
            t1, c1 = stops[s_idx + 1]
            if v <= t1:
                local_t = (v - t0) / max(1e-6, t1 - t0)
                col = lerp_rgb(c0, c1, local_t)
                break
        lut.append(col)
    return tuple(lut)


GEMINI_LUT: tuple[int, ...] = _build_lut_from_stops(_GEMINI_STOPS)
CRIMSON_LUT: tuple[int, ...] = _build_lut_from_stops(_CRIMSON_STOPS)

# 统一导出的Gemini星芒蓝与猩红审判双主题语义色常量
COL_VOID = GEMINI_LUT[0]
COL_RED_VOID = CRIMSON_LUT[0]
COL_BG_PANEL = rgb(5, 12, 28)
COL_RED_BG_PANEL = rgb(16, 2, 4)
COL_BG_HEADER = rgb(9, 22, 50)
COL_RED_BG_HEADER = rgb(34, 4, 7)
COL_GRID_DIM = GEMINI_LUT[32]
COL_RED_GRID_DIM = CRIMSON_LUT[36]
COL_BORDER = GEMINI_LUT[78]
COL_RED_BORDER = CRIMSON_LUT[86]
COL_BORDER_BRIGHT = GEMINI_LUT[142]
COL_RED_BORDER_BRIGHT = CRIMSON_LUT[152]
COL_TEXT_MUTED = GEMINI_LUT[88]
COL_RED_TEXT_MUTED = CRIMSON_LUT[98]
COL_TEXT_MAIN = GEMINI_LUT[168]
COL_RED_TEXT_MAIN = CRIMSON_LUT[176]
COL_GEMINI_CORE = GEMINI_LUT[136]
COL_RED_CORE = CRIMSON_LUT[144]
COL_GEMINI_SPARK = GEMINI_LUT[198]
COL_RED_SPARK = CRIMSON_LUT[204]
COL_BEAM_PEAK = GEMINI_LUT[252]
COL_RED_PEAK = CRIMSON_LUT[252]
COL_FRINGE_INDIGO = rgb(92, 108, 248)
COL_FRINGE_CYAN = rgb(56, 198, 255)
COL_CRIMSON = rgb(224, 16, 24)
COL_CRIMSON_PEAK = rgb(255, 72, 74)
COL_CRIMSON_MID = rgb(152, 10, 16)
COL_CRIMSON_BG = rgb(44, 4, 7)
COL_INPUT_BAR_BG = rgb(26, 31, 42)
COL_RED_INPUT_BAR_BG = rgb(32, 7, 9)
COL_MUTED_GRAY = rgb(118, 128, 148)
COL_RED_MUTED_GRAY = rgb(148, 86, 86)
COL_SANDBOX_PINK = rgb(238, 108, 154)

ASCII_SHADE_RAMP = " .,:;~+=*x#%@$"
_SHADE_LEN = len(ASCII_SHADE_RAMP) - 1
_BRAILLE_BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))
_DEC_TABLE = tuple(str(i) for i in range(256))
_CHAR_WIDTH_CACHE: dict[str, int] = {}
_FG_ANSI_CACHE: dict[int, str] = {}
_BG_ANSI_CACHE: dict[int, str] = {}


def gemini_color(lum: float) -> int:
    if lum <= 0.0:
        return GEMINI_LUT[0]
    if lum >= 1.0:
        return GEMINI_LUT[255]
    return GEMINI_LUT[int(lum * 255.0)]


def crimson_color(lum: float) -> int:
    if lum <= 0.0:
        return CRIMSON_LUT[0]
    if lum >= 1.0:
        return CRIMSON_LUT[255]
    return CRIMSON_LUT[int(lum * 255.0)]


def theme_color(lum: float, red_mode: bool = False) -> int:
    return crimson_color(lum) if red_mode else gemini_color(lum)


def char_display_width(ch: str) -> int:
    w = _CHAR_WIDTH_CACHE.get(ch)
    if w is not None:
        return w
    if not ch:
        return 0
    code = ord(ch)
    if code < 0x7F or (0x2500 <= code <= 0x259F) or (0x2800 <= code <= 0x28FF):
        w = 1
    else:
        eaw = unicodedata.east_asian_width(ch)
        w = 2 if eaw in ("W", "F") else 1
    _CHAR_WIDTH_CACHE[ch] = w
    return w


def str_display_width(text: str) -> int:
    return sum(char_display_width(c) for c in text)


class CRTCanvas:
    def __init__(self, width: int, height: int) -> None:
        self.width = max(24, width)
        self.height = max(10, height)
        n = self.width * self.height
        self.chars: list[str] = [" "] * n
        self.fg: list[int] = [COL_TEXT_MAIN] * n
        self.bg: list[int] = [COL_VOID] * n
        self.energy: list[int] = [0] * n
        self.zbuf: list[float] = [1e9] * n
        self.braille_mask: list[int] = [0] * n
        self.braille_lum: list[float] = [0.0] * n
        self.braille_col: list[int] = [0] * n
        self.afterglow: list[int] = [0] * n
        self.red_mode: bool = False
        self.vibrato: float = 0.0
        self._vignette_mask: list[int] = [256] * n
        self._prev_rows: list[str] = [""] * self.height
        self._needs_full_clear: bool = True
        self._settle_frames: int = 6
        self._frame_seq: int = 0
        self._osc_bg_mode: int = -1
        self._rebuild_vignette()

    def resize(self, width: int, height: int) -> None:
        w = max(24, width)
        h = max(10, height)
        if w == self.width and h == self.height:
            return
        self.width = w
        self.height = h
        n = w * h
        self.chars = [" "] * n
        self.fg = [COL_TEXT_MAIN] * n
        self.bg = [COL_VOID] * n
        self.energy = [0] * n
        self.zbuf = [1e9] * n
        self.braille_mask = [0] * n
        self.braille_lum = [0.0] * n
        self.braille_col = [0] * n
        self.afterglow = [0] * n
        self._vignette_mask = [256] * n
        self._prev_rows = [""] * h
        self._needs_full_clear = True
        self._settle_frames = 8
        self._osc_bg_mode = -1
        self._rebuild_vignette()

    def _rebuild_vignette(self) -> None:
        w, h = self.width, self.height
        cx = (w - 1) * 0.5
        cy = (h - 1) * 0.5
        inv_x = 1.0 / max(1.0, cx)
        inv_y = 1.0 / max(1.0, cy)
        for y in range(h):
            ny = (y - cy) * inv_y
            ny4 = (ny * ny) ** 2
            row_off = y * w
            for x in range(w):
                nx = (x - cx) * inv_x
                dist = (nx * nx) ** 2 + ny4
                self._vignette_mask[row_off + x] = int(max(0.36, 1.0 - dist * 0.34) * 256)

    def clear(self, bg_color: int = COL_VOID) -> None:
        n = self.width * self.height
        self.chars[:] = [" "] * n
        self.fg[:] = [COL_TEXT_MAIN] * n
        self.bg[:] = [bg_color] * n
        self.energy[:] = [0] * n
        self.zbuf[:] = [1e9] * n
        self.braille_mask[:] = [0] * n
        self.braille_lum[:] = [0.0] * n
        self.braille_col[:] = [0] * n
        self.vibrato = 0.0

    def _clean_wide_overlap(self, idx: int, x: int) -> None:
        cur = self.chars[idx]
        if cur == "" and x > 0:
            self.chars[idx - 1] = " "
        elif cur and char_display_width(cur) == 2 and x + 1 < self.width:
            self.chars[idx + 1] = " "

    def put(self, x: int, y: int, ch: str, fg: int, bg: int | None = None, glow: int = 0) -> None:
        w = self.width
        if x < 0 or y < 0 or x >= w or y >= self.height or not ch:
            return
        cw = char_display_width(ch)
        if cw == 2 and x + 1 >= w:
            return
        idx = y * w + x
        self._clean_wide_overlap(idx, x)
        self.chars[idx] = ch
        self.fg[idx] = fg
        if bg is not None:
            self.bg[idx] = bg
        if ch != " " and glow > self.energy[idx]:
            self.energy[idx] = min(255, glow)
        self.braille_mask[idx] = 0
        if cw == 2:
            self._clean_wide_overlap(idx + 1, x + 1)
            self.chars[idx + 1] = ""
            self.fg[idx + 1] = fg
            if bg is not None:
                self.bg[idx + 1] = bg
            if glow > self.energy[idx + 1]:
                self.energy[idx + 1] = min(255, glow)
            self.braille_mask[idx + 1] = 0

    def put_text(
        self,
        x: int,
        y: int,
        text: str,
        fg: int,
        bg: int | None = None,
        glow: int = 0,
        max_cols: int | None = None,
    ) -> int:
        if y < 0 or y >= self.height:
            return x
        cur_x = x
        limit_x = self.width if max_cols is None else min(self.width, x + max_cols)
        for ch in text:
            cw = char_display_width(ch)
            if cur_x + cw > limit_x:
                break
            if cur_x >= 0:
                self.put(cur_x, y, ch, fg, bg=bg, glow=glow)
            cur_x += cw
        return cur_x

    def put_shade(self, x: int, y: int, lum: float, z: float = 0.0) -> None:
        if x < 0 or y < 0 or x >= self.width or y >= self.height or lum <= 0.02:
            return
        idx = y * self.width + x
        if z > self.zbuf[idx]:
            return
        self.zbuf[idx] = z
        v = min(1.0, lum)
        ch = ASCII_SHADE_RAMP[int(v * _SHADE_LEN)]
        self._clean_wide_overlap(idx, x)
        self.chars[idx] = ch
        self.fg[idx] = theme_color(0.22 + v * 0.78, self.red_mode)
        self.braille_mask[idx] = 0
        e = int(v * 235)
        if e > self.energy[idx]:
            self.energy[idx] = e

    def put_color_shade(self, x: int, y: int, lum: float, base_col: int, z: float = 0.0, spec: float = 0.0) -> None:
        if x < 0 or y < 0 or x >= self.width or y >= self.height or lum <= 0.02:
            return
        idx = y * self.width + x
        if z > self.zbuf[idx]:
            return
        self.zbuf[idx] = z
        v = min(1.0, lum)
        ch = ASCII_SHADE_RAMP[int(v * _SHADE_LEN)]
        self._clean_wide_overlap(idx, x)
        self.chars[idx] = ch
        shaded = scale_rgb(base_col, 0.22 + v * 0.88)
        if spec > 0.02:
            shaded = lerp_rgb(shaded, 0xFFF8FA, min(0.85, spec))
        self.fg[idx] = shaded
        self.braille_mask[idx] = 0
        e = int(min(1.0, v + spec * 0.5) * 235)
        if e > self.energy[idx]:
            self.energy[idx] = e

    def fill_rect(self, x: int, y: int, w: int, h: int, bg: int, ch: str = " ", fg: int = COL_GRID_DIM) -> None:
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        cw = self.width
        for ry in range(y0, y1):
            base = ry * cw
            for rx in range(x0, x1):
                idx = base + rx
                self._clean_wide_overlap(idx, rx)
                self.chars[idx] = ch
                self.fg[idx] = fg
                self.bg[idx] = bg
                self.braille_mask[idx] = 0

    def draw_box(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fg: int = COL_BORDER,
        bg: int | None = COL_BG_PANEL,
        title: str = "",
        right_tag: str = "",
        double: bool = False,
        glow: int = 45,
    ) -> None:
        if w < 3 or h < 2:
            return
        if bg is not None:
            self.fill_rect(x, y, w, h, bg=bg)
        tl, tr, bl, br, hz, vt = ("╔", "╗", "╚", "╝", "═", "║") if double else ("╭", "╮", "╰", "╯", "─", "│")
        x1 = x + w - 1
        y1 = y + h - 1
        self.put(x, y, tl, fg, bg=bg, glow=glow)
        self.put(x1, y, tr, fg, bg=bg, glow=glow)
        self.put(x, y1, bl, fg, bg=bg, glow=glow)
        self.put(x1, y1, br, fg, bg=bg, glow=glow)
        for rx in range(x + 1, x1):
            self.put(rx, y, hz, fg, bg=bg, glow=glow // 2)
            self.put(rx, y1, hz, fg, bg=bg, glow=glow // 2)
        for ry in range(y + 1, y1):
            self.put(x, ry, vt, fg, bg=bg, glow=glow // 2)
            self.put(x1, ry, vt, fg, bg=bg, glow=glow // 2)
        if title and w > 8:
            badge = f"╡ {title} ╞"
            t_col = COL_RED_SPARK if self.red_mode else COL_GEMINI_SPARK
            self.put_text(x + 2, y, badge, t_col, bg=bg, glow=min(255, glow + 85), max_cols=w - 4)
        if right_tag and w > 16:
            tw = str_display_width(right_tag)
            rx = x1 - tw - 2
            if rx > x + str_display_width(title) + 6:
                r_col = COL_RED_TEXT_MUTED if self.red_mode else COL_TEXT_MUTED
                self.put_text(rx, y, right_tag, r_col, bg=bg, glow=glow)

    def plot_braille(
        self,
        sx: int,
        sy: int,
        lum: float = 0.85,
        clip_rect: tuple[int, int, int, int] | None = None,
        color: int = 0,
    ) -> None:
        cx = sx >> 1
        cy = sy >> 2
        if clip_rect is not None:
            rx, ry, rw, rh = clip_rect
            if cx < rx or cy < ry or cx >= rx + rw or cy >= ry + rh:
                return
        if cx < 0 or cy < 0 or cx >= self.width or cy >= self.height or lum <= 0.02:
            return
        idx = cy * self.width + cx
        cur_ch = self.chars[idx]
        if cur_ch == "" or (cur_ch != " " and not (0x2800 <= ord(cur_ch) <= 0x28FF)):
            return
        bit = _BRAILLE_BITS[sy & 3][sx & 1]
        self.braille_mask[idx] |= bit
        if lum >= self.braille_lum[idx]:
            self.braille_lum[idx] = min(1.0, lum)
            if color:
                self.braille_col[idx] = color
        e = int(min(1.0, lum) * 220)
        if e > self.energy[idx]:
            self.energy[idx] = e

    def draw_braille_line(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        lum: float = 0.85,
        clip_rect: tuple[int, int, int, int] | None = None,
        color: int = 0,
    ) -> None:
        ix0, iy0 = int(round(x0)), int(round(y0))
        ix1, iy1 = int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = -abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx + dy
        steps = 0
        max_steps = (self.width + self.height) * 5
        while steps < max_steps:
            self.plot_braille(ix0, iy0, lum=lum, clip_rect=clip_rect, color=color)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ix0 += sx
            if e2 <= dx:
                err += dx
                iy0 += sy
            steps += 1

    def draw_braille_circle(
        self,
        cx: float,
        cy: float,
        radius: float,
        lum: float = 0.85,
        segments: int = 48,
        clip_rect: tuple[int, int, int, int] | None = None,
        color: int = 0,
    ) -> None:
        if radius <= 0.5:
            return
        prev_x = cx + radius
        prev_y = cy
        for i in range(1, segments + 1):
            ang = 2.0 * math.pi * i / segments
            nx = cx + math.cos(ang) * radius
            ny = cy + math.sin(ang) * radius
            self.draw_braille_line(prev_x, prev_y, nx, ny, lum=lum, clip_rect=clip_rect, color=color)
            prev_x, prev_y = nx, ny

    def _resolve_braille_layer(self) -> None:
        n = self.width * self.height
        bmask = self.braille_mask
        blum = self.braille_lum
        bcol = self.braille_col
        chars = self.chars
        fg = self.fg
        for i in range(n):
            m = bmask[i]
            if m:
                chars[i] = chr(0x2800 | m)
                c_custom = bcol[i]
                fg[i] = scale_rgb(c_custom, 0.35 + blum[i] * 0.65) if c_custom else theme_color(0.28 + blum[i] * 0.72, self.red_mode)

    # 执行5层软件CRT显像管光学后处理管线（余晖、背景辉光、扫描线暗角、电子束色散与开关机坍缩）
    def apply_crt_pipeline(
        self,
        t_sec: float,
        bass: float,
        kick: float,
        glitch: float = 0.0,
        crt_mode: int = 2,
    ) -> None:
        self._resolve_braille_layer()
        if crt_mode == 0:
            return
        w, h = self.width, self.height
        n = w * h
        chars = self.chars
        fg = self.fg
        bg = self.bg
        energy = self.energy
        aglow = self.afterglow
        vig = self._vignette_mask

        # 第1层：磷光余晖指数衰减，仅在发光笔画刚离开的空域显影纯ASCII残影轨迹
        lut = CRIMSON_LUT if self.red_mode else GEMINI_LUT
        void_c = COL_RED_VOID if self.red_mode else COL_VOID
        main_txt_c = COL_RED_TEXT_MAIN if self.red_mode else COL_TEXT_MAIN
        peak_c = COL_RED_PEAK if self.red_mode else COL_BEAM_PEAK
        spark_c = COL_RED_SPARK if self.red_mode else COL_GEMINI_SPARK
        decay = 208 if crt_mode == 2 else 180
        for i in range(n):
            prev_a = (aglow[i] * decay) >> 8
            cur_e = energy[i]
            aglow[i] = cur_e if cur_e > prev_a else prev_a
            if cur_e == 0 and chars[i] == " " and prev_a > 34:
                chars[i] = "." if prev_a < 95 else ":"
                fg[i] = lut[min(140, prev_a // 2 + 14)]

        # 第2层：24-bit背景色十字扩散辉光晕染（自适应跟随前景彩色磷光色相）
        bloom_gain = int((0.20 + bass * 0.08) * 128) if crt_mode == 2 else 14
        for y in range(1, h - 1):
            row = y * w
            for x in range(1, w - 1):
                idx = row + x
                e_nb = aglow[idx] * 2 + aglow[idx - 1] + aglow[idx + 1] + aglow[idx - w] + aglow[idx + w]
                if e_nb > 48:
                    halo_idx = (e_nb * bloom_gain) >> 10
                    if halo_idx > 4:
                        src_fg = fg[idx]
                        if chars[idx] == " ":
                            if aglow[idx - 1] > aglow[idx + 1]:
                                src_fg = fg[idx - 1]
                            elif aglow[idx + 1] > 0:
                                src_fg = fg[idx + 1]
                        if src_fg and src_fg != main_txt_c:
                            hk = min(88, halo_idx)
                            r = ((bg[idx] >> 16) & 0xFF) + ((((src_fg >> 16) & 0xFF) * hk) >> 9)
                            g = ((bg[idx] >> 8) & 0xFF) + ((((src_fg >> 8) & 0xFF) * hk) >> 9)
                            b = (bg[idx] & 0xFF) + (((src_fg & 0xFF) * hk) >> 9)
                        else:
                            gc = lut[115 if halo_idx > 115 else halo_idx]
                            r = ((bg[idx] >> 16) & 0xFF) + (((gc >> 16) & 0xFF) >> 1)
                            g = ((bg[idx] >> 8) & 0xFF) + (((gc >> 8) & 0xFF) >> 1)
                            b = (bg[idx] & 0xFF) + ((gc & 0xFF) >> 1)
                        bg[idx] = ((255 if r > 255 else r) << 16) | ((255 if g > 255 else g) << 8) | (255 if b > 255 else b)

        # 第3层：电子束横向色散错位（自动跟随蓝/红双主色调折射对应光谱边缘）
        disp_shift = 0
        if crt_mode == 2 and (kick > 0.36 or glitch > 0.18):
            disp_shift = 2 if (glitch > 0.55 or kick > 0.82) else 1
        if disp_shift > 0:
            fringe_l = 0x54121E if self.red_mode else 0x1F2454
            fringe_r = 0x460D24 if self.red_mode else 0x134357
            row_fg = fg[:]
            for y in range(h):
                row = y * w
                for x in range(disp_shift, w - disp_shift):
                    idx = row + x
                    e_l = energy[idx - disp_shift]
                    e_r = energy[idx + disp_shift]
                    if e_l > 150 or e_r > 150:
                        if chars[idx] == " ":
                            mix = row_fg[idx]
                            if e_l > 150:
                                mix = add_rgb(mix, fringe_l)
                            if e_r > 150:
                                mix = add_rgb(mix, fringe_r)
                            chars[idx] = "░"
                            fg[idx] = mix

        # 第4层：模拟信号H-Sync水平失步撕裂与射频雪花扫描带
        if glitch > 0.12:
            rng = random.Random(int(t_sec * 60.0) ^ 0x5F3759DF)
            num_tears = int(1 + glitch * (8 if crt_mode == 2 else 4))
            for _ in range(num_tears):
                ty = rng.randrange(0, h)
                shift = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4)) * (2 if glitch > 0.6 else 1)
                row = ty * w
                if shift > 0:
                    for x in range(w - 1, shift - 1, -1):
                        if chars[row + x] != "" and chars[row + x - shift] != "":
                            chars[row + x] = chars[row + x - shift]
                            fg[row + x] = fg[row + x - shift]
                else:
                    s = -shift
                    for x in range(0, w - s):
                        if chars[row + x] != "" and chars[row + x + s] != "":
                            chars[row + x] = chars[row + x + s]
                            fg[row + x] = fg[row + x + s]
            if glitch > 0.35:
                band_y = int((t_sec * 38.0) % h)
                row = band_y * w
                for x in range(0, w, 3):
                    idx = row + x
                    if chars[idx] == " ":
                        chars[idx] = rng.choice((".", "░", "▒", "-"))
                        fg[idx] = lut[rng.randint(60, 145)]

        # 第5层：奇偶扫描线调制、球面暗角内联定点乘法与过曝瞬态
        scan_odd_i = int((0.76 + bass * 0.06) * 256) if crt_mode == 2 else 220
        flash_boost = 0.0
        if 205.964 <= t_sec < 206.36:
            flash_boost = 1.0 - (t_sec - 205.964) / 0.396

        for y in range(h):
            s_mult = 256 if (y & 1) == 0 else scan_odd_i
            s_mult_blk = 256 if (y & 1) == 0 else max(scan_odd_i, 240)
            row = y * w
            for x in range(w):
                idx = row + x
                is_hblk = chars[idx] in ("▀", "▄")
                m = ((vig[idx] * (s_mult_blk if is_hblk else s_mult)) >> 8)
                fc = fg[idx]
                if fc:
                    fg[idx] = ((((fc >> 16) & 0xFF) * m >> 8) << 16) | ((((fc >> 8) & 0xFF) * m >> 8) << 8) | (((fc & 0xFF) * m) >> 8)
                bc = bg[idx]
                if bc != void_c and bc != COL_VOID:
                    bm = m if is_hblk else ((m * 235) >> 8)
                    bg[idx] = ((((bc >> 16) & 0xFF) * bm >> 8) << 16) | ((((bc >> 8) & 0xFF) * bm >> 8) << 8) | (((bc & 0xFF) * bm) >> 8)
                if flash_boost > 0.01:
                    fg[idx] = lerp_rgb(fg[idx], peak_c, flash_boost * 0.85)
                    bg[idx] = lerp_rgb(bg[idx], spark_c, flash_boost * 0.55)

        # 开机0.0~0.70秒高压电子束横线拉开与终局207.80秒后垂直场扫描坍缩关机
        if t_sec < 0.70:
            self._apply_cathode_beam_mask(progress=t_sec / 0.70, closing=False, t_sec=t_sec)
        elif t_sec >= 207.80:
            collapse_p = min(1.0, (t_sec - 207.80) / 3.8)
            self._apply_cathode_beam_mask(progress=1.0 - collapse_p, closing=True, t_sec=t_sec)

    def _apply_cathode_beam_mask(self, progress: float, closing: bool, t_sec: float) -> None:
        w, h = self.width, self.height
        mid_y = h // 2
        mid_x = w // 2
        lut = CRIMSON_LUT if self.red_mode else GEMINI_LUT
        void_c = COL_RED_VOID if self.red_mode else COL_VOID
        peak_c = COL_RED_PEAK if self.red_mode else COL_BEAM_PEAK
        if progress <= 0.32:
            span_x = int((progress / 0.32) * (w * 0.5))
            for y in range(h):
                row = y * w
                for x in range(w):
                    idx = row + x
                    if y == mid_y and abs(x - mid_x) <= span_x:
                        self.chars[idx] = "═" if span_x > 2 else "*"
                        self.fg[idx] = peak_c
                        self.bg[idx] = lut[90]
                    else:
                        self.chars[idx] = " "
                        self.fg[idx] = void_c
                        self.bg[idx] = void_c
            if closing and progress <= 0.05 and t_sec >= 210.45:
                for idx_clr in range(w * h):
                    self.chars[idx_clr] = " "
                    self.fg[idx_clr] = COL_VOID
                    self.bg[idx_clr] = COL_VOID
                fade = min(1.0, (t_sec - 210.45) / 0.30) * max(0.0, min(1.0, (212.28 - t_sec) / 0.55))
                if fade > 0.02:
                    gemini_art = (
                        "██      ████  █████ █   █ ███ █   █ ███",
                        " ██    █      █     ██ ██  █  ██  █  █ ",
                        "  ██   █  ███ ████  █ █ █  █  █ █ █  █ ",
                        " ██    █    █ █     █   █  █  █  ██  █ ",
                        "██      ████  █████ █   █ ███ █   █ ███",
                    )
                    grad_stops = (
                        rgb(72, 168, 250),
                        rgb(112, 148, 242),
                        rgb(142, 134, 232),
                        rgb(168, 122, 216),
                        rgb(188, 114, 188),
                        rgb(206, 108, 156),
                        rgb(220, 102, 126),
                    )
                    art_w = len(gemini_art[0])
                    art_x0 = max(1, (w - art_w) // 2)
                    art_y0 = max(1, mid_y - 5)

                    def _cli_grad(col_idx: int) -> int:
                        u_g = max(0.0, min(1.0, col_idx / max(1, art_w - 1)))
                        pos_g = u_g * (len(grad_stops) - 1)
                        i_g = min(len(grad_stops) - 2, int(pos_g))
                        return lerp_rgb(grad_stops[i_g], grad_stops[i_g + 1], pos_g - i_g)

                    for r_i, row_s in enumerate(gemini_art):
                        gy_sh = art_y0 + r_i + 1
                        if 0 <= gy_sh < h:
                            for c_i, ch_g in enumerate(row_s):
                                if ch_g != " ":
                                    gx_sh = art_x0 + c_i - 1
                                    if 0 <= gx_sh < w:
                                        self.put(gx_sh, gy_sh, "█", scale_rgb(_cli_grad(c_i), 0.25 * fade), bg=COL_VOID)
                    for r_i, row_s in enumerate(gemini_art):
                        gy_fg = art_y0 + r_i
                        if 0 <= gy_fg < h:
                            for c_i, ch_g in enumerate(row_s):
                                if ch_g != " ":
                                    gx_fg = art_x0 + c_i
                                    if 0 <= gx_fg < w:
                                        self.put(gx_fg, gy_fg, ch_g, scale_rgb(_cli_grad(c_i), fade), bg=COL_VOID)
                    if 0 <= mid_y + 2 < h:
                        star_c = scale_rgb(COL_BEAM_PEAK, fade * 0.94)
                        self.put(mid_x, mid_y + 2, "*", star_c, bg=scale_rgb(rgb(26, 44, 88), fade))
                    sig = "[ GEMINI // world.execute(me) -> EXIT 0 | love.persisted = true ]"
                    sx = max(0, (w - len(sig)) // 2)
                    sy_sig = min(h - 2, mid_y + 4)
                    for s_i, s_ch in enumerate(sig):
                        if sx + s_i < w:
                            u_s = s_i / max(1, len(sig) - 1)
                            s_col = scale_rgb(lerp_rgb(rgb(112, 174, 252), rgb(222, 118, 162), u_s), fade * 0.90)
                            self.put(sx + s_i, sy_sig, s_ch, s_col, bg=COL_VOID)
        else:
            open_v = (progress - 0.32) / 0.68
            half_h = max(1, int((open_v * open_v) * (h * 0.52)))
            for y in range(h):
                dist_y = abs(y - mid_y)
                row = y * w
                if dist_y > half_h:
                    for x in range(w):
                        idx = row + x
                        self.chars[idx] = " "
                        self.fg[idx] = void_c
                        self.bg[idx] = void_c
                elif dist_y == half_h:
                    for x in range(w):
                        idx = row + x
                        if self.chars[idx] != "":
                            self.fg[idx] = peak_c
                            self.bg[idx] = lut[72]

    # 采用每行绝对光标定位、全列铺满与OSC边缘底色同步机制，消除右侧黑边及缩放残影
    def encode_ansi_frame(self) -> bytes:
        w, h = self.width, self.height
        chars = self.chars
        fg = self.fg
        bg = self.bg
        fg_cache = _FG_ANSI_CACHE
        bg_cache = _BG_ANSI_CACHE
        prev_rows = self._prev_rows
        self._frame_seq += 1
        out: list[str] = ["\x1b[?2026h"]
        want_osc = 1 if self.red_mode else 0
        if want_osc != self._osc_bg_mode:
            out.append("\x1b]11;#090102\x07" if want_osc else "\x1b]11;#030712\x07")
            self._osc_bg_mode = want_osc
        force_all = (self._settle_frames > 0) or (self._frame_seq % 60 == 0)
        if self._settle_frames > 0:
            out.append("\x1b[?25l\x1b[?7l")
            if self._settle_frames == 1:
                self._needs_full_clear = True
            self._settle_frames -= 1
        if self._needs_full_clear:
            out.append("\x1b[?25l\x1b[?7l\x1b[0m\x1b[2J\x1b[H")
            self._needs_full_clear = False
            force_all = True
        out_append = out.append

        for y in range(h):
            row = y * w
            row_buf: list[str] = [f"\x1b[{y + 1};1H"]
            r_append = row_buf.append
            last_fg = -1
            last_bg = -1
            col_used = 0
            for x in range(w):
                idx = row + x
                ch = chars[idx]
                if ch == "":
                    continue
                cw = char_display_width(ch)
                if col_used + cw > w:
                    break
                col_used += cw
                q_bg = bg[idx] & 0xF0F0F0
                if q_bg != last_bg:
                    s_bg = bg_cache.get(q_bg)
                    if s_bg is None:
                        s_bg = f"\x1b[48;2;{(q_bg >> 16) & 0xFF};{(q_bg >> 8) & 0xFF};{q_bg & 0xFF}m"
                        bg_cache[q_bg] = s_bg
                    r_append(s_bg)
                    last_bg = q_bg
                if ch != " ":
                    q_fg = fg[idx] & 0xF8F8F8
                    if q_fg != last_fg:
                        s_fg = fg_cache.get(q_fg)
                        if s_fg is None:
                            s_fg = f"\x1b[38;2;{(q_fg >> 16) & 0xFF};{(q_fg >> 8) & 0xFF};{q_fg & 0xFF}m"
                            fg_cache[q_fg] = s_fg
                        r_append(s_fg)
                        last_fg = q_fg
                r_append(ch)
            while col_used < w:
                pad_bg = bg[row + min(w - 1, col_used)] & 0xF0F0F0
                if pad_bg != last_bg:
                    s_bg = bg_cache.get(pad_bg)
                    if s_bg is None:
                        s_bg = f"\x1b[48;2;{(pad_bg >> 16) & 0xFF};{(pad_bg >> 8) & 0xFF};{pad_bg & 0xFF}m"
                        bg_cache[pad_bg] = s_bg
                    r_append(s_bg)
                    last_bg = pad_bg
                r_append(" ")
                col_used += 1
            r_append("\x1b[0m")
            row_str = "".join(row_buf)
            if force_all or row_str != prev_rows[y]:
                prev_rows[y] = row_str
                out_append(row_str)

        out_append("\x1b[?2026l")
        return "".join(out).encode("utf-8")


if os.name == "nt":
    class _COORD(ctypes.Structure):
        _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

    class _SMALL_RECT(ctypes.Structure):
        _fields_ = [("Left", ctypes.c_short), ("Top", ctypes.c_short), ("Right", ctypes.c_short), ("Bottom", ctypes.c_short)]

    class _CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
        _fields_ = [
            ("dwSize", _COORD),
            ("dwCursorPosition", _COORD),
            ("wAttributes", ctypes.c_ushort),
            ("srWindow", _SMALL_RECT),
            ("dwMaximumWindowSize", _COORD),
        ]


class TerminalHost:
    def __init__(self, auto_fullscreen: bool = True, wt_fullscreen_hint: bool = False) -> None:
        self._orig_out_mode = ctypes.c_uint32()
        self._orig_cp = 0
        self._active = False
        self._auto_fullscreen = auto_fullscreen
        self._wt_fullscreen_hint = wt_fullscreen_hint
        self._toggled_f11 = False

    @staticmethod
    def _is_foreground_fullscreen() -> bool:
        if os.name != "nt":
            return True
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return True
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        win_w = rect.right - rect.left
        win_h = rect.bottom - rect.top
        return win_w >= sw - 4 and win_h >= sh - 4

    @staticmethod
    def _send_f11() -> None:
        if os.name == "nt":
            user32 = ctypes.windll.user32
            user32.keybd_event(0x7A, 0, 0, 0)
            user32.keybd_event(0x7A, 0, 0x0002, 0)

    @staticmethod
    def _sync_conhost_fullscreen_buffer(h_out: int) -> None:
        if os.name != "nt" or os.environ.get("WT_SESSION"):
            return
        kernel32 = ctypes.windll.kernel32
        csbi = _CONSOLE_SCREEN_BUFFER_INFO()
        if not kernel32.GetConsoleScreenBufferInfo(h_out, ctypes.byref(csbi)):
            return
        kernel32.GetLargestConsoleWindowSize.restype = _COORD
        max_sz = kernel32.GetLargestConsoleWindowSize(h_out)
        if max_sz.X <= 0 or max_sz.Y <= 0:
            return
        cur_w = csbi.srWindow.Right - csbi.srWindow.Left + 1
        cur_h = csbi.srWindow.Bottom - csbi.srWindow.Top + 1
        if cur_w < max_sz.X or cur_h < max_sz.Y:
            new_buf = _COORD(max(csbi.dwSize.X, max_sz.X), max(csbi.dwSize.Y, max_sz.Y))
            kernel32.SetConsoleScreenBufferSize(h_out, new_buf)
            win_rect = _SMALL_RECT(0, 0, max_sz.X - 1, max_sz.Y - 1)
            kernel32.SetConsoleWindowInfo(h_out, True, ctypes.byref(win_rect))
            kernel32.SetConsoleScreenBufferSize(h_out, max_sz)

    def __enter__(self) -> "TerminalHost":
        if os.name == "nt":
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
            kernel32 = ctypes.windll.kernel32
            self._orig_cp = kernel32.GetConsoleOutputCP()
            kernel32.SetConsoleOutputCP(65001)
            h_out = kernel32.GetStdHandle(-11)
            if kernel32.GetConsoleMode(h_out, ctypes.byref(self._orig_out_mode)):
                out_mode = (self._orig_out_mode.value | 0x0004 | 0x0001) & ~0x0002
                kernel32.SetConsoleMode(h_out, out_mode)
            if self._wt_fullscreen_hint:
                deadline = time.perf_counter() + 0.35
                while not self._is_foreground_fullscreen() and time.perf_counter() < deadline:
                    time.sleep(0.03)
            elif self._auto_fullscreen and not self._is_foreground_fullscreen():
                self._send_f11()
                self._toggled_f11 = True
                deadline = time.perf_counter() + 0.35
                while not self._is_foreground_fullscreen() and time.perf_counter() < deadline:
                    time.sleep(0.03)
        os.write(1, b"\x1b[?1049h\x1b]11;#030712\x07\x1b[?25l\x1b[?7l\x1b[2J\x1b[H")
        if os.name == "nt" and self._auto_fullscreen and self._is_foreground_fullscreen():
            self._sync_conhost_fullscreen_buffer(ctypes.windll.kernel32.GetStdHandle(-11))
        self._active = True
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._active:
            os.write(1, b"\x1b[?2026l\x1b]111\x07\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
            if self._toggled_f11 and self._is_foreground_fullscreen():
                self._send_f11()
            if os.name == "nt" and self._orig_cp:
                kernel32 = ctypes.windll.kernel32
                h_out = kernel32.GetStdHandle(-11)
                if self._orig_out_mode.value:
                    kernel32.SetConsoleMode(h_out, self._orig_out_mode.value)
                kernel32.SetConsoleOutputCP(self._orig_cp)
            self._active = False

    @staticmethod
    def query_size() -> tuple[int, int]:
        if os.name == "nt":
            kernel32 = ctypes.windll.kernel32
            h_out = kernel32.GetStdHandle(-11)
            csbi = _CONSOLE_SCREEN_BUFFER_INFO()
            if h_out and h_out != -1 and kernel32.GetConsoleScreenBufferInfo(h_out, ctypes.byref(csbi)):
                cols = csbi.srWindow.Right - csbi.srWindow.Left + 1
                rows = csbi.srWindow.Bottom - csbi.srWindow.Top + 1
                if cols > 0 and rows > 0:
                    return max(24, cols), max(10, rows)
        try:
            sz = os.get_terminal_size(1)
            return max(24, sz.columns), max(10, sz.lines)
        except OSError:
            return 160, 48
