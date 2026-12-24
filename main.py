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


def _find_default_assets() -> tuple[Path, Path]:
    here = Path(__file__).resolve().parent
    parent = here.parent
    ogg_candidates = [
        parent / "Mili - World_execute (me)_H.ogg",
        here / "Mili - World_execute (me)_H.ogg",
    ]
    qrc_candidates = [
        parent / "Mili - World_execute (me) - 212 - _qm.qrc",
        here / "Mili - World_execute (me) - 212 - _qm.qrc",
    ]
    ogg_p = next((p for p in ogg_candidates if p.exists()), ogg_candidates[0])
    qrc_p = next((p for p in qrc_candidates if p.exists()), qrc_candidates[0])
    return ogg_p, qrc_p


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
    return None


def run_mv(
    ogg_path: Path,
    qrc_path: Path,
    start_sec: float = 0.0,
    max_run_sec: float = 0.0,
    fps: int = 60,
    mute: bool = False,
    crt_mode: int = 2,
) -> None:
    if not ogg_path.exists():
        raise FileNotFoundError(f"Audio file not found: {ogg_path}")
    if not qrc_path.exists():
        raise FileNotFoundError(f"QRC file not found: {qrc_path}")

    entries = load_qrc_timeline(qrc_path)
    audio = AudioSyncEngine(ogg_path, mute=mute)
    director = MVDirector(entries)
    frame_interval = 1.0 / max(15, min(120, fps))
    boot_wall = time.perf_counter()

    try:
        with TerminalHost(auto_fullscreen=(not mute)) as host:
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
    parser.add_argument("--ogg", type=Path, default=def_ogg)
    parser.add_argument("--qrc", type=Path, default=def_qrc)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--duration", type=float, default=0.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--mute", action="store_true")
    parser.add_argument("--crt", type=int, choices=(0, 1, 2), default=2)
    args = parser.parse_args()
    run_mv(
        ogg_path=args.ogg,
        qrc_path=args.qrc,
        start_sec=args.start,
        max_run_sec=args.duration,
        fps=args.fps,
        mute=args.mute,
        crt_mode=args.crt,
    )


if __name__ == "__main__":
    main()
