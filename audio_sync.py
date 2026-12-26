from array import array
from dataclasses import dataclass
import math
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame


@dataclass(slots=True)
class AudioTelemetry:
    t_sec: float
    t_ms: int
    duration_sec: float
    rms_l: float
    rms_r: float
    bass_energy: float
    mid_energy: float
    high_energy: float
    kick_pulse: float
    beat_phase: float
    bands: tuple[float, ...]
    peaks: tuple[float, ...]
    waveform: tuple[float, ...]
    lissajous: tuple[tuple[float, float], ...]


class PCMAnalyzer:
    def __init__(self, samples: array, sample_rate: int = 44100, channels: int = 2) -> None:
        self.samples = samples
        self.sample_rate = sample_rate
        self.channels = channels
        self.total_frames = len(samples) // channels
        self.duration_sec = self.total_frames / float(sample_rate)
        self.num_bands = 32
        self._smooth_bands = [0.0] * self.num_bands
        self._peak_bands = [0.0] * self.num_bands
        self._bass_avg = 0.08
        self._kick_env = 0.0
        # 预计算32个对数分布频段的汉宁窗正余弦核以实现亚毫秒级频谱提取
        self._kernels: list[tuple[int, tuple[float, ...], tuple[float, ...], float]] = []
        n_taps = 72
        for b in range(self.num_bands):
            freq = 42.0 * ((13500.0 / 42.0) ** (b / (self.num_bands - 1)))
            stride = 4 if freq < 260.0 else (2 if freq < 1600.0 else 1)
            eff_sr = sample_rate / stride
            omega = 2.0 * math.pi * freq / eff_sr
            cos_w = []
            sin_w = []
            for k in range(n_taps):
                hann = 0.5 * (1.0 - math.cos(2.0 * math.pi * k / (n_taps - 1)))
                cos_w.append(math.cos(omega * k) * hann)
                sin_w.append(math.sin(omega * k) * hann)
            gain = 3.6 + b * 0.22
            self._kernels.append((stride, tuple(cos_w), tuple(sin_w), gain))

    def analyze_at(self, t_sec: float, dt: float = 1.0 / 60.0) -> AudioTelemetry:
        t_clamped = max(0.0, min(self.duration_sec, t_sec))
        frame_idx = int(t_clamped * self.sample_rate)
        ch = self.channels
        smp = self.samples
        n_total = self.total_frames

        # 提取立体声RMS包络、64点波形与40点李萨如相位坐标
        wave_pts: list[float] = []
        lissa_pts: list[tuple[float, float]] = []
        sum_l2 = 0.0
        sum_r2 = 0.0
        win_wave = 64
        wave_step = 10
        start_f = max(0, min(n_total - win_wave * wave_step - 1, frame_idx - (win_wave * wave_step) // 2))
        norm = 1.0 / 32768.0
        for i in range(win_wave):
            idx = (start_f + i * wave_step) * ch
            lv = smp[idx] * norm
            rv = smp[idx + 1] * norm if ch > 1 else lv
            sum_l2 += lv * lv
            sum_r2 += rv * rv
            wave_pts.append(max(-1.0, min(1.0, (lv + rv) * 0.65)))
            if i < 40:
                lissa_pts.append((lv, rv))
        rms_l = min(1.0, math.sqrt(sum_l2 / win_wave) * 2.4)
        rms_r = min(1.0, math.sqrt(sum_r2 / win_wave) * 2.4)

        # 计算32频段对数能量并更新平滑下落与峰值保持
        raw_bands: list[float] = []
        n_taps = 72
        for b, (stride, cos_w, sin_w, gain) in enumerate(self._kernels):
            span = n_taps * stride
            f0 = max(0, min(n_total - span - 1, frame_idx - span // 2))
            re_acc = 0.0
            im_acc = 0.0
            step_ch = stride * ch
            pos = f0 * ch
            for k in range(n_taps):
                mono = (smp[pos] + (smp[pos + 1] if ch > 1 else smp[pos])) * 0.5 * norm
                re_acc += mono * cos_w[k]
                im_acc += mono * sin_w[k]
                pos += step_ch
            mag = math.sqrt(re_acc * re_acc + im_acc * im_acc) / (n_taps * 0.25)
            val = min(1.0, math.pow(mag * gain, 0.72))
            prev = self._smooth_bands[b]
            alpha = 0.62 if val > prev else max(0.08, min(0.45, dt * 11.5))
            cur = prev + (val - prev) * alpha
            self._smooth_bands[b] = cur
            pk = self._peak_bands[b]
            self._peak_bands[b] = cur if cur >= pk else max(0.0, pk - dt * 0.55)
            raw_bands.append(cur)

        bass = sum(raw_bands[:6]) / 6.0
        mid = sum(raw_bands[6:20]) / 14.0
        high = sum(raw_bands[20:]) / 12.0

        # 检测重低音鼓点瞬态冲击并与130BPM节拍相位融合
        flux = max(0.0, bass - self._bass_avg * 1.18)
        self._bass_avg = self._bass_avg * 0.91 + bass * 0.09
        if flux > 0.045:
            self._kick_env = min(1.0, max(self._kick_env, flux * 3.8))
        else:
            self._kick_env = max(0.0, self._kick_env - dt * 5.2)

        bpm_period = 60.0 / 130.0
        beat_phase = ((t_clamped - 0.333) % bpm_period) / bpm_period

        return AudioTelemetry(
            t_sec=t_clamped,
            t_ms=int(round(t_clamped * 1000.0)),
            duration_sec=self.duration_sec,
            rms_l=rms_l,
            rms_r=rms_r,
            bass_energy=bass,
            mid_energy=mid,
            high_energy=high,
            kick_pulse=self._kick_env,
            beat_phase=beat_phase,
            bands=tuple(raw_bands),
            peaks=tuple(self._peak_bands),
            waveform=tuple(wave_pts),
            lissajous=tuple(lissa_pts),
        )


class AudioSyncEngine:
    def __init__(self, ogg_path: str | Path | None, mute: bool = False) -> None:
        self.ogg_path = Path(ogg_path) if ogg_path is not None else None
        self.mute = mute
        self.audio_available = False
        samples = array("h")
        sr = 44100
        ch = 2
        pcm_loaded = False
        if self.ogg_path is not None and self.ogg_path.exists():
            try:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
                init_info = pygame.mixer.get_init()
                if init_info:
                    sr, _, ch = init_info
                try:
                    snd = pygame.mixer.Sound(str(self.ogg_path))
                    raw_pcm = snd.get_raw()
                    if sys.byteorder != "little":
                        samples.frombytes(raw_pcm)
                        samples.byteswap()
                    else:
                        samples.frombytes(raw_pcm)
                    pcm_loaded = len(samples) > 0
                except pygame.error:
                    pcm_loaded = False
                pygame.mixer.music.load(str(self.ogg_path))
                if self.mute:
                    pygame.mixer.music.set_volume(0.0)
                self.audio_available = True
            except pygame.error:
                self.audio_available = False
        if not pcm_loaded:
            # 当无音频预览或特殊编码无法预解码PCM时生成212.3秒130BPM合成节拍包络兜底
            n_frames = int(sr * 212.3)
            bpm_frames = max(1, int(sr * 60.0 / 130.0))
            synth = [0] * (n_frames * ch)
            for f_i in range(0, n_frames, 8):
                beat_pos = (f_i % bpm_frames) / bpm_frames
                amp = int(11000 * math.exp(-beat_pos * 7.5) * math.sin(f_i * 0.08))
                for s_k in range(min(8, n_frames - f_i)):
                    base_i = (f_i + s_k) * ch
                    synth[base_i] = amp
                    if ch > 1:
                        synth[base_i + 1] = amp
            samples.extend(synth)
        self.analyzer = PCMAnalyzer(samples, sample_rate=sr, channels=ch)
        self.duration_sec = self.analyzer.duration_sec
        self.paused = False
        self._seek_base_sec = 0.0
        self._wall_ref = time.perf_counter()
        self._last_hw_ms = -1
        self._last_hw_wall = self._wall_ref
        self._pause_pos_sec = 0.0
        self._last_query_wall = self._wall_ref
        self._started = False

    def start(self, start_sec: float = 0.0) -> None:
        self._seek_base_sec = max(0.0, min(self.duration_sec, start_sec))
        now = time.perf_counter()
        self._wall_ref = now
        self._last_hw_ms = 0
        self._last_hw_wall = now
        self._last_query_wall = now
        self.paused = False
        self._started = True
        if self.audio_available:
            pygame.mixer.music.play(start=self._seek_base_sec)
            if self.mute:
                pygame.mixer.music.set_volume(0.0)

    def toggle_pause(self) -> None:
        if not self._started:
            return
        if not self.paused:
            self._pause_pos_sec = self.current_time_sec()
            self.paused = True
            if self.audio_available:
                pygame.mixer.music.pause()
        else:
            now = time.perf_counter()
            self._wall_ref = now - (self._pause_pos_sec - self._seek_base_sec)
            self._last_hw_wall = now
            self.paused = False
            if self.audio_available:
                pygame.mixer.music.unpause()

    def seek_relative(self, delta_sec: float) -> None:
        target = max(0.0, min(self.duration_sec - 0.05, self.current_time_sec() + delta_sec))
        was_paused = self.paused
        self.start(target)
        if was_paused:
            self.toggle_pause()

    # 直接以声卡硬件播放进度get_pos为权威基准并做帧间亚毫秒插值，确保全程零累积误差
    def current_time_sec(self) -> float:
        if not self._started:
            return 0.0
        if self.paused:
            return self._pause_pos_sec
        now = time.perf_counter()
        if self.audio_available and pygame.mixer.music.get_busy():
            ms_pos = pygame.mixer.music.get_pos()
            if ms_pos >= 0:
                if ms_pos != self._last_hw_ms:
                    self._last_hw_ms = ms_pos
                    self._last_hw_wall = now
                interp = min(0.025, max(0.0, now - self._last_hw_wall))
                pos = self._seek_base_sec + ms_pos * 0.001 + interp
                return min(self.duration_sec, max(0.0, pos))
        wall_pos = self._seek_base_sec + (now - self._wall_ref)
        return min(self.duration_sec, max(0.0, wall_pos))

    def is_finished(self) -> bool:
        return self._started and (not self.paused) and (self.current_time_sec() >= self.duration_sec - 0.02)

    def poll_telemetry(self) -> AudioTelemetry:
        now = time.perf_counter()
        dt = max(1e-4, min(0.1, now - self._last_query_wall))
        self._last_query_wall = now
        t_sec = self.current_time_sec()
        return self.analyzer.analyze_at(t_sec, dt=dt)

    def close(self) -> None:
        if self.audio_available:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
