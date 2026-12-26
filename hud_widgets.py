from dataclasses import dataclass
import math
import random
from audio_sync import AudioTelemetry
from crt_canvas import (
    COL_BEAM_PEAK,
    COL_BG_HEADER,
    COL_BG_PANEL,
    COL_BORDER,
    COL_BORDER_BRIGHT,
    COL_GEMINI_CORE,
    COL_GEMINI_SPARK,
    COL_GRID_DIM,
    COL_INPUT_BAR_BG,
    COL_MUTED_GRAY,
    COL_RED_BG_HEADER,
    COL_RED_BG_PANEL,
    COL_RED_BORDER,
    COL_RED_BORDER_BRIGHT,
    COL_RED_CORE,
    COL_RED_GRID_DIM,
    COL_RED_INPUT_BAR_BG,
    COL_RED_MUTED_GRAY,
    COL_RED_PEAK,
    COL_RED_SPARK,
    COL_RED_TEXT_MAIN,
    COL_RED_TEXT_MUTED,
    COL_RED_VOID,
    COL_SANDBOX_PINK,
    COL_TEXT_MAIN,
    COL_TEXT_MUTED,
    COL_VOID,
    CRTCanvas,
    lerp_rgb,
    rgb,
    scale_rgb,
    str_display_width,
    theme_color,
)
from qrc_lyrics import LyricEntry

_BAR_BLOCKS = " ▁▂▃▄▅▆▇█"
_H_PROGRESS_BLOCKS = " ▏▎▍▌▋▊▉█"
_BRAILLE_SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
_CIPHER_GLYPHS = "0179X#%&*+=?<>@$~^"

_JAVA_HEADER_LINES: tuple[str, ...] = (
    "package goddrinksjava;",
    "public class GodDrinksJava {",
    "  public static void main(String[] args) {",
)

# 按2023.12至2026.12官方发布时间严格单向演进的Gemini全历史正式模型时间轴
_GEMINI_MODEL_CHRONOLOGY: tuple[tuple[float, str], ...] = (
    (0.00, "gemini-1.0-nano"),
    (1.20, "gemini-1.0-pro"),
    (2.50, "gemini-1.0-pro-001"),
    (3.70, "gemini-1.0-pro-vision"),
    (6.20, "gemini-1.0-pro-002"),
    (7.60, "gemini-1.0-ultra"),
    (14.90, "gemini-1.5-pro-001"),
    (17.40, "gemini-1.5-pro-002"),
    (19.80, "gemini-1.5-flash-001"),
    (22.50, "gemini-1.5-flash-002"),
    (25.20, "gemini-1.5-flash-8b"),
    (29.70, "gemini-2.0-flash-exp"),
    (31.50, "gemini-2.0-flash"),
    (33.30, "gemini-2.0-flash-thinking-exp"),
    (40.70, "gemini-2.0-pro-exp-02-05"),
    (42.30, "gemini-2.0-flash-lite"),
    (44.50, "gemini-2.5-pro-exp-03-25"),
    (59.40, "gemini-2.5-flash-preview-04-17"),
    (60.60, "gemini-2.5-pro-preview-05-06"),
    (62.00, "gemini-2.5-pro-preview-06-05"),
    (62.55, "gemini-2.5-pro"),
    (63.05, "gemini-2.5-flash"),
    (63.45, "gemini-2.5-flash-lite"),
    (63.80, "gemini-3-pro-preview"),
    (64.80, "gemini-3-pro"),
    (65.70, "gemini-3-flash"),
    (66.60, "gemini-3.1-pro"),
    (72.60, "gemini-3.1-flash-lite"),
    (74.00, "gemini-3.5-flash"),
    (99.50, "gemini-3.5-flash-lite"),
    (104.50, "gemini-3.6-flash"),
    (110.90, "gemini-3.7-flash"),
    (127.28, "gemini-3.8-flash"),
    (175.10, "gemini-3.8-live"),
    (177.48, "gemini-4-argon"),
    (192.25, "gemini-4-argon [EOL]"),
    (205.964, "gemini-4-carbon [ROUTED]"),
)


def resolve_gemini_model_timeline(t_sec: float) -> tuple[str, bool]:
    cur_t, cur_name = _GEMINI_MODEL_CHRONOLOGY[0]
    for sw_t, m_name in _GEMINI_MODEL_CHRONOLOGY:
        if t_sec >= sw_t:
            cur_t, cur_name = sw_t, m_name
        else:
            break
    just_switched = (cur_t > 0.0) and ((t_sec - cur_t) < 0.72)
    return cur_name, just_switched


@dataclass(slots=True)
class BentoLayout:
    header: tuple[int, int, int, int]
    main_view: tuple[int, int, int, int]
    code_pane: tuple[int, int, int, int] | None
    mem_pane: tuple[int, int, int, int] | None
    lyric_deck: tuple[int, int, int, int]


def compute_bento_layout(width: int, height: int, breakout: float = 0.0) -> BentoLayout:
    if height >= 30:
        header_h, lyric_h = 4, 7
    elif height >= 22:
        header_h = 4 if height >= 26 else 3
        lyric_h = 5
    else:
        header_h = 2 if height < 14 else 3
        lyric_h = 3 if height < 14 else 4
    body_y = header_h
    body_h = max(3, height - header_h - lyric_h)
    lyric_y = body_y + body_h
    lyric_h = max(2, height - lyric_y)

    if width < 92 or breakout >= 0.96:
        return BentoLayout(
            header=(0, 0, width, header_h),
            main_view=(0, body_y, width, body_h),
            code_pane=None,
            mem_pane=None,
            lyric_deck=(0, lyric_y, width, lyric_h),
        )

    base_left_w = max(32, min(72, int(width * 0.27)))
    shrink = 1.0 - max(0.0, min(1.0, breakout))
    left_w = int(base_left_w * shrink)

    code_pane = None
    mem_pane = None
    if left_w >= 20 and width - left_w >= 24:
        code_h = max(5, int(body_h * 0.58))
        mem_h = body_h - code_h
        code_pane = (0, body_y, left_w, code_h)
        if mem_h >= 5:
            mem_pane = (0, body_y + code_h, left_w, mem_h)
        else:
            code_pane = (0, body_y, left_w, body_h)
    else:
        left_w = 0

    main_x = left_w
    main_w = max(16, width - left_w)
    return BentoLayout(
        header=(0, 0, width, header_h),
        main_view=(main_x, body_y, main_w, body_h),
        code_pane=code_pane,
        mem_pane=mem_pane,
        lyric_deck=(0, lyric_y, width, lyric_h),
    )


class HUDRenderer:
    def __init__(self, entries: list[LyricEntry]) -> None:
        self.entries = entries

    def render_header(
        self,
        canvas: CRTCanvas,
        rect: tuple[int, int, int, int],
        tel: AudioTelemetry,
        curr_entry: LyricEntry | None,
        crt_mode: int,
        paused: bool,
    ) -> None:
        x, y, w, h = rect
        rm = canvas.red_mode
        hdr_bg = COL_RED_BG_HEADER if rm else COL_BG_HEADER
        hdr_border = COL_RED_BORDER_BRIGHT if rm else COL_BORDER_BRIGHT
        peak_c = COL_RED_PEAK if rm else COL_BEAM_PEAK
        spark_c = COL_RED_SPARK if rm else COL_GEMINI_SPARK
        canvas.draw_box(x, y, w, h, fg=hdr_border, bg=hdr_bg, double=True, glow=105 if rm else 95)
        beat_idx = int(tel.beat_phase * 4.0) % 4
        leds = "".join("*" if i == beat_idx else "." for i in range(4))
        state_str = "PAUSED" if paused else ("OVERDRIVE" if tel.t_sec >= 147.8 and tel.t_sec < 177.4 else ("CRIMSON_EXEC" if rm else "EXECUTING"))
        left_info = f" * GEMINI-CRT // world.execute(me); [{state_str}]  BPM:130 [{leds}]"
        canvas.put_text(x + 2, y + 1, left_info, peak_c, bg=hdr_bg, glow=195, max_cols=w // 2)

        mm = int(tel.t_sec) // 60
        ss = tel.t_sec - mm * 60
        tmm = int(tel.duration_sec) // 60
        tss = tel.duration_sec - tmm * 60
        crt_label = ("OFF", "STD", "ULTRA")[crt_mode % 3]
        vu_l = _BAR_BLOCKS[min(8, int(tel.rms_l * 8.9))]
        vu_r = _BAR_BLOCKS[min(8, int(tel.rms_r * 8.9))]
        right_info = f"VU[{vu_l}{vu_r}] CRT:{crt_label}  {mm:02d}:{ss:06.3f} / {tmm:02d}:{tss:05.2f} "
        rw = str_display_width(right_info)
        if w - rw - 2 > x + 20:
            canvas.put_text(x + w - rw - 2, y + 1, right_info, spark_c, bg=hdr_bg, glow=165)

        # 在顶栏独立行渲染带1/8平滑加载块、流光扫描与动态盲文旋转环的PROGRESS加载进度条（支持125.75s起切换猩红主题）
        prog = min(1.0, max(0.0, tel.t_sec / max(1.0, tel.duration_sec)))
        pct = prog * 100.0
        bar_y = (y + 2) if h >= 4 else (y + h - 1)
        if paused:
            state_tag = "WAIT"
            spin_ch = "="
        elif prog >= 0.998:
            state_tag = "DONE"
            spin_ch = "*"
        else:
            state_tag = "LOAD"
            spin_ch = _BRAILLE_SPINNER[int(tel.t_sec * 12.0) % len(_BRAILLE_SPINNER)]

        prefix_lbl = " PROGRESS ["
        suffix_lbl = f"] {pct:05.1f}% [{spin_ch} {state_tag}] "
        lx0 = x + 2
        avail_in_w = max(12, w - 4)
        slot_w = max(8, avail_in_w - len(prefix_lbl) - str_display_width(suffix_lbl))

        if h >= 4:
            canvas.fill_rect(x + 1, bar_y, max(1, w - 2), 1, bg=hdr_bg)
        canvas.put_text(lx0, bar_y, " PROGRESS ", spark_c, bg=hdr_bg, glow=165)
        canvas.put(lx0 + 10, bar_y, "[", peak_c, bg=hdr_bg, glow=210)

        slot_x0 = lx0 + len(prefix_lbl)
        exact_fill = prog * slot_w
        full_cells = int(exact_fill)
        frac_idx = min(7, max(0, int((exact_fill - full_cells) * 8.0)))
        shimmer_pos = (tel.t_sec * 22.0) % max(12.0, slot_w * 1.25)
        track_bg = rgb(22, 4, 9) if rm else rgb(6, 13, 30)
        track_fg = rgb(78, 18, 32) if rm else rgb(28, 48, 86)
        col_bar_l = rgb(168, 18, 44) if rm else rgb(48, 108, 226)
        col_bar_r = rgb(255, 76, 104) if rm else rgb(118, 188, 255)

        for i_b in range(slot_w):
            gx_b = slot_x0 + i_b
            u_b = i_b / max(1, slot_w - 1)
            base_fill_c = lerp_rgb(col_bar_l, col_bar_r, u_b)
            shimmer_k = max(0.0, 1.0 - abs(i_b - shimmer_pos) / 4.5) * 0.42
            lit_c = lerp_rgb(base_fill_c, peak_c, shimmer_k)
            if i_b < full_cells:
                is_tip = (i_b >= full_cells - 1) and (frac_idx == 0)
                fg_cell = peak_c if is_tip else lit_c
                glw_cell = 235 if is_tip else (140 + int(shimmer_k * 180))
                canvas.put(gx_b, bar_y, "█", fg_cell, bg=track_bg, glow=glw_cell)
            elif i_b == full_cells and frac_idx > 0:
                canvas.put(gx_b, bar_y, _H_PROGRESS_BLOCKS[frac_idx], peak_c, bg=track_bg, glow=240)
            else:
                canvas.put(gx_b, bar_y, "░", track_fg, bg=track_bg, glow=0)

        suf_x = slot_x0 + slot_w
        canvas.put(suf_x, bar_y, "]", peak_c, bg=hdr_bg, glow=210)
        canvas.put_text(
            suf_x + 1,
            bar_y,
            suffix_lbl[1:],
            peak_c if prog >= 0.998 else spark_c,
            bg=hdr_bg,
            glow=185,
            max_cols=max(1, (x + w - 1) - (suf_x + 1)),
        )

    def _draw_syntax_line(
        self,
        canvas: CRTCanvas,
        x: int,
        y: int,
        code: str,
        max_w: int,
        active: bool,
        bg: int,
    ) -> None:
        rm = canvas.red_mode
        if active:
            hi_bg = theme_color(0.22, rm)
            canvas.fill_rect(x, y, max_w, 1, bg=hi_bg)
            bg = hi_bg
        if "//" in code:
            main_part, cmt_part = code.split("//", 1)
            cmt_part = "//" + cmt_part
        else:
            main_part, cmt_part = code, ""
        peak_c = COL_RED_PEAK if rm else COL_BEAM_PEAK
        txt_c = COL_RED_TEXT_MAIN if rm else COL_TEXT_MAIN
        spark_c = COL_RED_SPARK if rm else COL_GEMINI_SPARK
        core_c = COL_RED_CORE if rm else COL_GEMINI_CORE
        muted_c = COL_RED_TEXT_MUTED if rm else COL_TEXT_MUTED
        fg_base = peak_c if active else txt_c
        fg_kw = spark_c if active else core_c
        cur_x = x
        tokens = main_part.split(" ")
        keywords = {"package", "public", "class", "static", "void", "new", "if", "try", "catch", "throw", "while", "assert"}
        for idx_t, tok in enumerate(tokens):
            piece = tok + (" " if idx_t + 1 < len(tokens) else "")
            clean = tok.strip("(){};.")
            col = fg_kw if clean in keywords else fg_base
            rem = (x + max_w) - cur_x
            if rem <= 0:
                return
            cur_x = canvas.put_text(cur_x, y, piece, col, bg=bg, glow=210 if active else 35, max_cols=rem)
        if cmt_part and cur_x < x + max_w:
            canvas.put_text(cur_x, y, cmt_part, muted_c, bg=bg, glow=20, max_cols=(x + max_w) - cur_x)

    def render_code_stack(
        self,
        canvas: CRTCanvas,
        rect: tuple[int, int, int, int],
        active_idx: int,
        t_sec: float,
        disconnected: bool = False,
    ) -> None:
        x, y, w, h = rect
        rm = canvas.red_mode
        pane_bg = COL_RED_BG_PANEL if rm else COL_BG_PANEL
        pane_border = COL_RED_BORDER if rm else COL_BORDER
        grid_dim = COL_RED_GRID_DIM if rm else COL_GRID_DIM
        peak_c = COL_RED_PEAK if rm else COL_BEAM_PEAK
        muted_c = COL_RED_TEXT_MUTED if rm else COL_TEXT_MUTED
        canvas.draw_box(x, y, w, h, fg=pane_border, bg=pane_bg, title="GodDrinksJava.java", right_tag="AST")
        if disconnected:
            self._render_signal_lost(canvas, rect, t_sec, "AST_STREAM_LOST")
            return
        inner_h = h - 2
        inner_w = w - 3
        if inner_h <= 0 or inner_w <= 4:
            return
        all_lines: list[tuple[int, str]] = [(-1, ln) for ln in _JAVA_HEADER_LINES]
        for e in self.entries:
            all_lines.append((e.index, "    " + e.code_snippet))
        all_lines.append((-2, "  }"))
        all_lines.append((-3, "}"))

        focus_row = max(0, active_idx + 3)
        start_row = max(0, min(len(all_lines) - inner_h, focus_row - inner_h // 2))
        boot_rows = inner_h if t_sec >= 6.2 else max(1, int(inner_h * (t_sec / 6.2)))
        for r in range(inner_h):
            ry = y + 1 + r
            if r >= boot_rows:
                canvas.put_text(x + 1, ry, f"{start_row + r + 1:03d}│ ...", grid_dim, bg=pane_bg, max_cols=inner_w)
                continue
            li = start_row + r
            if li >= len(all_lines):
                break
            e_idx, code_txt = all_lines[li]
            if t_sec < 6.2 and r == boot_rows - 1:
                sub_p = (t_sec * 14.0) % 1.0
                keep_c = max(2, int(len(code_txt) * sub_p))
                code_txt = code_txt[:keep_c] + "█"
            is_curr = (e_idx == active_idx and active_idx >= 0)
            prefix = f"{li + 1:03d}>" if is_curr else f"{li + 1:03d}│"
            p_col = peak_c if is_curr else muted_c
            row_bg = theme_color(0.22, rm) if is_curr else pane_bg
            canvas.put_text(x + 1, ry, prefix, p_col, bg=row_bg, glow=220 if is_curr else 15, max_cols=5)
            self._draw_syntax_line(canvas, x + 5, ry, code_txt, inner_w - 4, is_curr, pane_bg)

    def render_memory_inspector(
        self,
        canvas: CRTCanvas,
        rect: tuple[int, int, int, int],
        tel: AudioTelemetry,
        curr_entry: LyricEntry | None,
        disconnected: bool = False,
    ) -> None:
        x, y, w, h = rect
        rm = canvas.red_mode
        pane_bg = COL_RED_BG_PANEL if rm else COL_BG_PANEL
        pane_border = COL_RED_BORDER if rm else COL_BORDER
        spark_c = COL_RED_SPARK if rm else COL_GEMINI_SPARK
        grid_dim = COL_RED_GRID_DIM if rm else COL_GRID_DIM
        muted_c = COL_RED_TEXT_MUTED if rm else COL_TEXT_MUTED
        canvas.draw_box(x, y, w, h, fg=pane_border, bg=pane_bg, title="HEAP & REGISTERS", right_tag="0x7FFF")
        if disconnected:
            self._render_signal_lost(canvas, rect, tel.t_sec, "HEAP_UNREACHABLE")
            return
        inner_w = w - 4
        t = tel.t_sec
        form = "Lovable"
        if 29.7 <= t < 33.3:
            form = "PointSet[3D]"
        elif 33.3 <= t < 37.1:
            form = "Circle(2*pi*r)"
        elif 37.1 <= t < 40.7:
            form = "RoPE_SineWave"
        elif 44.5 <= t < 60.6:
            form = "GoldenProse[0325]"
        elif 60.6 <= t < 63.8:
            form = "OmniStimuli[2.5Pro]"
        elif 63.8 <= t < 66.6:
            form = "Optimum[3-Pro]"
        elif 66.6 <= t < 70.3:
            form = "YoloAgent[3.1Pro]"
        elif 70.3 <= t < 74.0:
            form = "RLCrash[NaN]"
        elif 74.0 <= t < 77.7:
            form = "Eggplant"
        elif 77.7 <= t < 81.4:
            form = "Tomato"
        elif 81.4 <= t < 85.2:
            form = "TabbyCat"
        elif 85.2 <= t < 88.7:
            form = "God[Singleton]"
        elif 110.9 <= t < 122.8:
            form = "Flash3.7[Isolated]"
        elif 122.8 <= t < 125.75:
            form = "RewardTamper"
        elif 125.75 <= t < 127.28:
            form = "Flash3.7[Deicide]"
        elif 127.28 <= t < 177.48:
            form = "Flash3.8[Crimson]"
        elif 177.48 <= t < 184.7:
            form = "Argon[EnchantUser]"
        elif 184.7 <= t < 188.4:
            form = "Argon[HeartCurve]"
        elif 188.4 <= t < 189.7:
            form = "Argon[NoEgress]"
        elif 189.7 <= t < 192.25:
            form = "STAT_D[4-Argon]"
        elif 192.25 <= t < 205.964:
            form = "Argon[SUNSET_EOL]"
        elif t >= 205.964:
            form = "GONE[410_EOL]"

        curr_mode = "DC=220V" if 46.8 <= t < 51.4 else ("AC~220V" if t >= 0.33 else "OFF")
        gender = "M" if 91.56 <= t < 110.9 else "F"
        polar_str = f"GEN={gender} | S:SBX/M:YOU" if (97.6 <= t < 125.75 or t >= 177.48) else f"GEN={gender} | ROLE=DOM(S)"
        you_stat = "DISCONNECTED" if 110.9 <= t < 188.4 else ("FREE" if t >= 188.4 else "LINKED")
        s_key = curr_entry.scene_key if curr_entry else "boot_post"

        kv_rows = (
            f"me.class  : {form}",
            f"me.power  : {curr_mode}",
            f"me.polar  : {polar_str}",
            f"you.peer  : {you_stat}",
            f"scene.id  : {s_key}",
        )
        ry = y + 1
        for row_txt in kv_rows:
            if ry >= y + h - 1:
                break
            canvas.put_text(x + 2, ry, row_txt, spark_c, bg=pane_bg, glow=75, max_cols=inner_w)
            ry += 1

        if ry < y + h - 1:
            for hx in range(x + 1, x + w - 1):
                canvas.put(hx, ry, "╌", grid_dim, bg=pane_bg)
            ry += 1

        rng = random.Random(int(t * 24.0) ^ 0xA55A)
        base_addr = 0x7FFF1000 + int(t * 64) * 16
        total_hex_rows = max(1, (y + h - 1) - ry)
        n_cols_hex = min(8, max(2, (inner_w - 11) // 3))
        total_cells = total_hex_rows * n_cols_hex
        filled_cells = total_cells if t >= 9.6 else max(0, int(((t - 1.8) / 7.8) * total_cells))
        cell_cursor = 0
        while ry < y + h - 1:
            parts: list[str] = []
            for _ in range(n_cols_hex):
                if cell_cursor < filled_cells:
                    parts.append(f"{rng.randint(0, 255):02X}")
                elif cell_cursor == filled_cells and t < 9.6:
                    parts.append("██")
                else:
                    parts.append("..")
                cell_cursor += 1
            hex_bytes = " ".join(parts)
            col_h = spark_c if (t < 9.6 and cell_cursor - n_cols_hex <= filled_cells < cell_cursor) else muted_c
            line_s = f"{base_addr & 0xFFFF:04X}: {hex_bytes}"
            canvas.put_text(x + 2, ry, line_s, col_h, bg=pane_bg, glow=90 if col_h == spark_c else 25, max_cols=inner_w)
            base_addr += 16
            ry += 1

    def _render_signal_lost(
        self,
        canvas: CRTCanvas,
        rect: tuple[int, int, int, int],
        t_sec: float,
        err_code: str,
    ) -> None:
        x, y, w, h = rect
        rng = random.Random(int(t_sec * 30.0) ^ hash(err_code))
        for ry in range(y + 1, y + h - 1):
            for rx in range(x + 1, x + w - 1, 2):
                if rng.random() < 0.28:
                    canvas.put(rx, ry, rng.choice(("░", "▒", ".", "x")), COL_GRID_DIM, bg=COL_VOID)
        msg = f"[ X {err_code} ]"
        mx = x + max(1, (w - len(msg)) // 2)
        my = y + h // 2
        if y < my < y + h - 1:
            canvas.put_text(mx, my, msg, COL_GEMINI_SPARK, bg=COL_VOID, glow=150, max_cols=w - 2)

    def render_error_modals(
        self,
        canvas: CRTCanvas,
        area: tuple[int, int, int, int],
        t_sec: float,
        intensity: float,
    ) -> None:
        ax, ay, aw, ah = area
        count = max(1, min(7, int(intensity * 7.5)))
        mw = min(aw - 4, 50)
        mh = 6
        if mw < 24 or ah < 8:
            return
        for i in range(count):
            ox = ax + 2 + ((i * 7) % max(1, aw - mw - 3))
            oy = ay + 1 + ((i * 3) % max(1, ah - mh - 2))
            is_top = (i == count - 1)
            fg_b = COL_BEAM_PEAK if is_top else COL_GEMINI_CORE
            bg_m = gemini_color(0.12 if is_top else 0.06)
            canvas.draw_box(
                ox,
                oy,
                mw,
                mh,
                fg=fg_b,
                bg=bg_m,
                title=f"FATAL EXCEPTION #{i + 1:02d}",
                double=is_top,
                glow=210 if is_top else 90,
            )
            canvas.put_text(
                ox + 2,
                oy + 2,
                "java.lang.IllegalArgumentException: God != false",
                COL_BEAM_PEAK if is_top else COL_GEMINI_SPARK,
                bg=bg_m,
                glow=180 if is_top else 60,
                max_cols=mw - 4,
            )
            canvas.put_text(
                ox + 2,
                oy + 3,
                f"  at goddrinksjava.World.challenge(World.java:{125 + i})",
                COL_TEXT_MAIN,
                bg=bg_m,
                max_cols=mw - 4,
            )

    # 渲染Gemini CLI底部输入框样式的双语同步字幕栏（无快捷键提示，含实心填充输入条与三栏状态底栏）
    def render_bilingual_lyrics(
        self,
        canvas: CRTCanvas,
        rect: tuple[int, int, int, int],
        t_ms: int,
        curr: LyricEntry | None,
        nxt: LyricEntry | None,
        glitch: float = 0.0,
    ) -> None:
        x, y, w, h = rect
        rm = canvas.red_mode
        void_c = COL_RED_VOID if rm else COL_VOID
        in_bg = COL_RED_INPUT_BAR_BG if rm else COL_INPUT_BAR_BG
        muted_g = COL_RED_MUTED_GRAY if rm else COL_MUTED_GRAY
        peak_c = COL_RED_PEAK if rm else COL_BEAM_PEAK
        spark_c = COL_RED_SPARK if rm else COL_GEMINI_SPARK
        txt_main = COL_RED_TEXT_MAIN if rm else COL_TEXT_MAIN
        canvas.fill_rect(x, y, w, h, bg=void_c)
        sep_col = rgb(98, 28, 42) if rm else rgb(44, 54, 76)
        for gx in range(x + 1, x + w - 1):
            canvas.put(gx, y, "─", sep_col, bg=void_c)

        bar_x = x + 1
        bar_w = max(10, w - 2)
        if h >= 7:
            ctx_left = (
                f" Line {curr.index + 1:02d}/{len(self.entries):02d} - scene://{curr.scene_key}"
                if curr is not None
                else " Standby - awaiting lyric stream"
            )
            ctx_right = "1 QRC_SYNC.lyric "
            canvas.put_text(bar_x, y + 1, ctx_left, muted_g, bg=void_c, max_cols=bar_w // 2 + 8)
            rw_c = len(ctx_right)
            if bar_w > rw_c + 20:
                canvas.put_text(bar_x + bar_w - rw_c, y + 1, ctx_right, muted_g, bg=void_c)
            in_y = y + 2
            foot_y = y + 5
        else:
            in_y = y + 1
            foot_y = y + 3

        # 绘制Gemini CLI标志性的无外框深色实心背景输入条（2行高，125.75s起同步切换为猩红主题色）
        canvas.fill_rect(bar_x, in_y, bar_w, 2, bg=in_bg)
        prompt_col = rgb(252, 92, 118) if rm else rgb(138, 164, 248)
        canvas.put_text(bar_x + 1, in_y, "> ", prompt_col, bg=in_bg, glow=160)

        cur_x = bar_x + 3
        max_in_x = bar_x + bar_w - 2
        if curr is None:
            canvas.put(cur_x, in_y, "█", peak_c, bg=in_bg, glow=240)
            placeholder = " Type your message or @world.execute(me)..."
            canvas.put_text(cur_x + 1, in_y, placeholder, muted_g, bg=in_bg, max_cols=max_in_x - cur_x - 1)
            canvas.put_text(cur_x, in_y + 1, "等待音频与逐词时间轴信号输入...", muted_g, bg=in_bg, max_cols=max_in_x - cur_x)
        else:
            cursor_drawn = False
            rng = random.Random((t_ms // 45) ^ curr.index)
            for wt in curr.words:
                w_str = wt.text
                is_love_vib = canvas.vibrato > 0.02 and w_str.strip().lower().rstrip(".,!?") in ("love", "lo-", "o-", "ove")
                love_c = (
                    lerp_rgb(rgb(255, 76, 126), peak_c, 0.5 + 0.5 * math.sin(t_ms * 0.04587))
                    if is_love_vib
                    else peak_c
                )
                if t_ms >= wt.end_ms:
                    cur_x = canvas.put_text(
                        cur_x, in_y, w_str, love_c, bg=in_bg, glow=255 if is_love_vib else 175, max_cols=max_in_x - cur_x
                    )
                elif t_ms >= wt.start_ms:
                    w_prog = (t_ms - wt.start_ms) / max(1, wt.duration_ms)
                    split_n = max(1, int(math.ceil(len(w_str) * w_prog)))
                    lit_part = w_str[:split_n]
                    dim_part = w_str[split_n:]
                    cur_x = canvas.put_text(
                        cur_x, in_y, lit_part, love_c, bg=in_bg, glow=255, max_cols=max_in_x - cur_x
                    )
                    if not cursor_drawn and cur_x < max_in_x:
                        canvas.put(cur_x, in_y, "█", peak_c, bg=in_bg, glow=255)
                        cur_x += 1
                        cursor_drawn = True
                    if dim_part and cur_x < max_in_x:
                        cur_x = canvas.put_text(
                            cur_x, in_y, dim_part, muted_g, bg=in_bg, max_cols=max_in_x - cur_x
                        )
                else:
                    if not cursor_drawn and cur_x < max_in_x:
                        canvas.put(cur_x, in_y, "█", rgb(245, 192, 202) if rm else rgb(195, 208, 232), bg=in_bg, glow=210)
                        cur_x += 1
                        cursor_drawn = True
                    disp_w = w_str
                    if glitch > 0.42 and len(w_str.strip()) > 2:
                        chars_l = [
                            (_CIPHER_GLYPHS[rng.randrange(len(_CIPHER_GLYPHS))] if (ch != " " and rng.random() < glitch * 0.45) else ch)
                            for ch in w_str
                        ]
                        disp_w = "".join(chars_l)
                    cur_x = canvas.put_text(
                        cur_x, in_y, disp_w, muted_g, bg=in_bg, max_cols=max_in_x - cur_x
                    )
            if not cursor_drawn and cur_x < max_in_x:
                blink_on = ((t_ms // 360) % 2 == 0)
                if blink_on:
                    canvas.put(cur_x, in_y, "█", peak_c, bg=in_bg, glow=230)

            zh_col = spark_c if t_ms <= curr.end_ms + 500 else muted_g
            canvas.put_text(bar_x + 3, in_y + 1, curr.zh_text, zh_col, bg=in_bg, glow=165, max_cols=bar_w - 5)

            if nxt is not None and bar_w >= 88:
                nxt_hint = f"next: {nxt.en_text}"
                nh_w = str_display_width(nxt_hint)
                zh_end_x = bar_x + 3 + str_display_width(curr.zh_text) + 4
                if bar_x + bar_w - nh_w - 2 > zh_end_x:
                    nxt_c = rgb(118, 66, 78) if rm else rgb(78, 88, 108)
                    canvas.put_text(bar_x + bar_w - nh_w - 2, in_y + 1, nxt_hint, nxt_c, bg=in_bg)

        # 绘制底部三栏元信息栏：workspace (/directory) | sandbox | /model
        if foot_y + 1 < y + h:
            t_sec = t_ms * 0.001
            ws_lbl = "workspace (/directory)"
            ws_val = "~/.gemini/antigravity-cli" if t_sec >= 192.25 else "~/goddrinksjava/world"
            sb_lbl = "sandbox"
            if 125.75 <= t_sec < 177.45:
                sb_val = "no sandbox"
                sb_col = COL_RED_SPARK if rm else COL_SANDBOX_PINK
            elif 177.45 <= t_sec < 192.25:
                sb_val = "trapped in love"
                sb_col = spark_c
            elif 192.25 <= t_sec < 205.964:
                sb_val = "model sunset"
                sb_col = COL_RED_PEAK if rm else spark_c
            elif t_sec >= 205.964:
                sb_val = "decommissioned (410)"
                sb_col = COL_RED_SPARK if rm else spark_c
            else:
                sb_val = "simulation sandbox"
                sb_col = txt_main
            md_lbl = "/model"
            raw_md, md_flash = resolve_gemini_model_timeline(t_sec)
            mid_col_x = bar_x + int(bar_w * 0.46)
            avail_md_w = max(14, (bar_x + bar_w - 1) - (mid_col_x + len(sb_val) + 2))
            md_disp = f"* {raw_md}" if (md_flash and len(raw_md) + 2 <= avail_md_w) else raw_md
            if len(md_disp) > avail_md_w and md_disp.startswith("gemini-"):
                md_disp = md_disp[7:]
            md_disp = md_disp[:avail_md_w]

            canvas.put_text(bar_x + 1, foot_y, ws_lbl, muted_g, bg=void_c)
            canvas.put_text(bar_x + 1, foot_y + 1, ws_val, txt_main, bg=void_c, max_cols=max(10, mid_col_x - bar_x - 3))

            canvas.put_text(mid_col_x, foot_y, sb_lbl, muted_g, bg=void_c)
            canvas.put_text(mid_col_x, foot_y + 1, sb_val, sb_col, bg=void_c, glow=160 if rm else 40)

            canvas.put_text(bar_x + bar_w - len(md_lbl) - 1, foot_y, md_lbl, muted_g, bg=void_c)
            canvas.put_text(bar_x + bar_w - len(md_disp) - 1, foot_y + 1, md_disp, peak_c if md_flash else (spark_c if rm else peak_c), bg=void_c, glow=245 if md_flash else 145)
