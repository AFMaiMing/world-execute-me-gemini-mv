import argparse
import os
from pathlib import Path
import sys
import time

if os.name == "nt":
    import msvcrt

from audio_sync import AudioSyncEngine
from choreography import MVDirector
from crt_canvas import CRTCanvas, TerminalHost
from qrc_lyrics import load_qrc_timeline


def _write_frame_bytes(payload: bytes) -> None:
    view = memoryview(payload)
    sent = 0
    total = len(view)
    while sent < total:
        n = os.write(1, view[sent:])
        if n <= 0:
            break
        sent += n


_AUDIO_EXTS = (".ogg", ".flac", ".wav", ".mp3")


def _find_default_assets() -> tuple[Path | None, Path | None]:
    here = Path(__file__).resolve().parent
    parent = here.parent
    search_dirs = [here, here / "audio", here / "assets", parent]
    preferred_stems = (
        "Mili - World_execute (me)_H",
        "audio",
        "world.execute(me);",
        "world.execute(me)",
        "world_execute_me",
        "Mili - world.execute(me);",
    )

    audio_p: Path | None = None
    for d in (parent, here, here / "audio", here / "assets"):
        cand = d / "Mili - World_execute (me)_H.ogg"
        if cand.exists():
            audio_p = cand
            break

    if audio_p is None:
        for d in search_dirs:
            if not d.is_dir():
                continue
            for stem in preferred_stems:
                for ext in _AUDIO_EXTS:
                    cand = d / f"{stem}{ext}"
                    if cand.exists():
                        audio_p = cand
                        break
                if audio_p is not None:
                    break
            if audio_p is not None:
                break

    if audio_p is None:
        for d in (here, here / "audio", here / "assets"):
            if not d.is_dir():
                continue
            found = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in _AUDIO_EXTS)
            matched = [p for p in found if "world" in p.stem.lower() and "execute" in p.stem.lower()]
            if matched:
                audio_p = matched[0]
                break
            if len(found) == 1:
                audio_p = found[0]
                break

    qrc_candidates = [
        parent / "Mili - world_execute(me); - 211 - Miracle Milk_qm.qrc",
        here / "Mili - world_execute(me); - 211 - Miracle Milk_qm.qrc",
        here / "audio" / "Mili - world_execute(me); - 211 - Miracle Milk_qm.qrc",
        parent / "Mili - World_execute (me) - 212 - _qm.qrc",
        here / "Mili - World_execute (me) - 212 - _qm.qrc",
    ]
    qrc_p = next((p for p in qrc_candidates if p.exists()), None)
    return audio_p, qrc_p


def _poll_command() -> str | None:
    if os.name != "nt" or not msvcrt.kbhit():
        return None
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):
        ext = msvcrt.getwch()
        if ext == "K":
            return "left"
        if ext == "M":
            return "right"
        return None
    low = ch.lower()
    if low in ("q", "\x1b"):
        return "quit"
    if low == " ":
        return "pause"
    if low == "a":
        return "left"
    if low == "d":
        return "right"
    if low == "c":
        return "crt"
    if low == "r":
        return "replay"
    if low == "f":
        return "fullscreen"
    return None


def run_mv(
    ogg_path: Path | None,
    qrc_path: Path | None = None,
    start_sec: float = 0.0,
    max_run_sec: float = 0.0,
    fps: int = 60,
    mute: bool = False,
    crt_mode: int = 2,
    windowed: bool = False,
    wt_fullscreen: bool = False,
) -> None:
    if (ogg_path is None or not ogg_path.exists()) and not mute:
        here = Path(__file__).resolve().parent
        msg = (
            "\n[GEMINI-CRT] 未检测到音乐文件 / Audio file not found.\n"
            f"请将正版《world.execute(me);》(Mili) 音频文件放入项目根目录: {here}\n"
            "  - 支持格式 / Formats : .ogg (推荐) / .flac / .wav / .mp3\n"
            "  - 推荐命名 / Filename: audio.ogg (或 world.execute(me);.mp3 等任意含 world_execute 的文件名)\n"
            "  - 指定路径 / CLI Path: python main.py --audio \"path/to/world.execute(me);.ogg\"\n"
            "  - 静音预览 / Mute Run: python main.py --mute\n"
        )
        print(msg, file=sys.stderr)
        sys.exit(1)

    entries = load_qrc_timeline(qrc_path)
    audio = AudioSyncEngine(ogg_path, mute=mute)
    director = MVDirector(entries)
    frame_interval = 1.0 / max(15, min(120, fps))
    boot_wall = time.perf_counter()

    try:
        with TerminalHost(auto_fullscreen=(not mute and not windowed), wt_fullscreen_hint=wt_fullscreen) as host:
            cols, rows = host.query_size()
            canvas = CRTCanvas(cols, rows)
            audio.start(start_sec=start_sec)
            next_tick = time.perf_counter()

            while True:
                cmd = _poll_command()
                if cmd == "quit":
                    break
                if cmd == "pause":
                    audio.toggle_pause()
                elif cmd == "left":
                    audio.seek_relative(-5.0)
                elif cmd == "right":
                    audio.seek_relative(5.0)
                elif cmd == "crt":
                    crt_mode = (crt_mode + 1) % 3
                elif cmd == "replay":
                    audio.start(0.0)
                elif cmd == "fullscreen":
                    host._send_f11()

                cols, rows = host.query_size()
                canvas.resize(cols, rows)

                tel = audio.poll_telemetry()
                glitch = director.render_frame(canvas, tel, crt_mode=crt_mode, paused=audio.paused)
                canvas.apply_crt_pipeline(
                    t_sec=tel.t_sec,
                    bass=tel.bass_energy,
                    kick=tel.kick_pulse,
                    glitch=glitch,
                    crt_mode=crt_mode,
                )
                _write_frame_bytes(canvas.encode_ansi_frame())

                if audio.is_finished():
                    break
                if max_run_sec > 0.0 and (time.perf_counter() - boot_wall) >= max_run_sec:
                    break

                next_tick += frame_interval
                sleep_dur = next_tick - time.perf_counter()
                if sleep_dur > 0.001:
                    time.sleep(sleep_dur)
                elif sleep_dur < -0.1:
                    next_tick = time.perf_counter()
    finally:
        audio.close()


def main() -> None:
    def_ogg, def_qrc = _find_default_assets()
    parser = argparse.ArgumentParser(description="Mili world.execute(me); Gemini-CRT Terminal MV")
    parser.add_argument("--audio", type=Path, default=None, help="Path to audio file (.ogg/.flac/.wav/.mp3)")
    parser.add_argument("--ogg", type=Path, default=None, help="Alias for --audio")
    parser.add_argument("--qrc", type=Path, default=def_qrc, help="Optional QQ Music .qrc lyric file")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--duration", type=float, default=0.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--mute", action="store_true")
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--wt-fullscreen", action="store_true")
    parser.add_argument("--crt", type=int, choices=(0, 1, 2), default=2)
    args = parser.parse_args()
    chosen_audio = args.audio or args.ogg or def_ogg
    run_mv(
        ogg_path=chosen_audio,
        qrc_path=args.qrc,
        start_sec=args.start,
        max_run_sec=args.duration,
        fps=args.fps,
        mute=args.mute,
        crt_mode=args.crt,
        windowed=args.windowed,
        wt_fullscreen=args.wt_fullscreen,
    )


if __name__ == "__main__":
    main()
