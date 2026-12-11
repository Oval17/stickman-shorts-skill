"""Procedural studio-grade SFX and subtle background pulse synthesizer.

Generates clean, non-harsh 48kHz stereo WAV effects tailored for witty
stickman CS explainer videos (pops, swooshes, fast CPU ticks, dings, buzzes)
plus an unobtrusive warm lo-fi rhythmic bed mixed quietly under narration.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path
import numpy as np

SR = 48000


def _env_ad(n: int, attack_s: float, decay_curve: float = 3.0) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    a_samples = max(1, int(attack_s * SR))
    env = np.ones(n, dtype=np.float64)
    if a_samples < n:
        env[:a_samples] = np.linspace(0.0, 1.0, a_samples)
    decay = np.exp(-decay_curve * t)
    return env * decay


def _lowpass_simple(x: np.ndarray, alpha: float) -> np.ndarray:
    out = np.empty_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = prev + alpha * (x[i] - prev)
        out[i] = prev
    return out


def make_sfx(kind: str, seed: int = 42) -> np.ndarray:
    """Return mono float64 audio array in [-1, 1] at 48kHz."""
    rng = np.random.default_rng(seed)

    if kind == "pop":
        dur = 0.11
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        freq = 280.0 + 520.0 * np.exp(-t * 36.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        sig = np.sin(phase) * _env_ad(n, 0.004, 8.5)
        return 0.55 * sig

    if kind == "whoosh":
        dur = 0.24
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        # Soft swept filtered noise
        smooth = _lowpass_simple(noise, 0.14)
        env = np.sin(np.pi * (t / dur)) ** 1.6
        tone = np.sin(2 * np.pi * (160 + 260 * (t / dur)) * t) * 0.15
        return 0.42 * (smooth * 2.2 + tone) * env

    if kind == "switch":
        dur = 0.085
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        # Crisp mechanical click + tiny pitch up
        click = np.sin(2 * np.pi * 1450 * t) * np.exp(-t * 95)
        body = np.sin(2 * np.pi * 620 * t) * np.exp(-t * 55)
        return 0.48 * (0.6 * click + 0.5 * body)

    if kind == "tick_fast":
        # Burst of rapid CPU context-switch clicks (8 ticks over 1.1s)
        dur = 1.15
        n = int(SR * dur)
        out = np.zeros(n, dtype=np.float64)
        tick = make_sfx("switch", seed=seed)
        positions = [0.02, 0.14, 0.25, 0.35, 0.44, 0.52, 0.59, 0.65, 0.71, 0.77, 0.84, 0.92]
        for idx, pos in enumerate(positions):
            start = int(pos * SR)
            end = min(n, start + len(tick))
            gain = 0.45 + 0.25 * (idx / len(positions))
            out[start:end] += tick[: end - start] * gain
        return np.clip(out, -0.8, 0.8)

    if kind == "ding":
        dur = 0.45
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        sig = (
            0.7 * np.sin(2 * np.pi * 880 * t)
            + 0.35 * np.sin(2 * np.pi * 1318.5 * t)
            + 0.18 * np.sin(2 * np.pi * 1760 * t)
        )
        return 0.38 * sig * _env_ad(n, 0.004, 6.0)

    if kind == "buzz":
        dur = 0.28
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        # Comedic low saw-ish error buzz (softened)
        f = 135.0
        sig = (
            np.sin(2 * np.pi * f * t)
            + 0.45 * np.sin(2 * np.pi * 2 * f * t)
            + 0.25 * np.sin(2 * np.pi * 3 * f * t)
            + 0.15 * np.sin(2 * np.pi * 141.0 * t)
        )
        env = np.minimum(1.0, t / 0.015) * np.exp(-t * 5.0)
        return 0.32 * sig * env

    if kind == "thud":
        dur = 0.22
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, endpoint=False)
        freq = 55.0 + 130.0 * np.exp(-t * 28.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        sig = np.sin(phase) * _env_ad(n, 0.003, 9.0)
        return 0.65 * sig

    return np.zeros(int(SR * 0.05), dtype=np.float64)


def make_bg_bed(duration_sec: float) -> np.ndarray:
    """Create a warm, minimal lo-fi synth pluck bed that never fights narration."""
    n = int(SR * duration_sec)
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    out = np.zeros(n, dtype=np.float64)

    # Subtle 108 BPM warm chord/pluck progression (Cmaj7 -> Am7 -> Fmaj7 -> G6)
    bpm = 108.0
    beat_dur = 60.0 / bpm
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    bass_notes = [130.81, 110.00, 87.31, 98.00]

    total_beats = int(math.ceil(duration_sec / beat_dur))
    for b in range(total_beats):
        bar = (b // 4) % len(chords)
        step = b % 4
        start = int(b * beat_dur * SR)

        # Warm sub-bass pulse on beats 0 and 2
        if step in (0, 2):
            dur_n = int(min(beat_dur * 1.4, duration_sec - b * beat_dur) * SR)
            if dur_n > 10:
                tb = np.linspace(0.0, dur_n / SR, dur_n, endpoint=False)
                bf = bass_notes[bar]
                bass = np.sin(2 * np.pi * bf * tb) * np.minimum(1.0, tb / 0.02) * np.exp(-tb * 3.2)
                end = min(n, start + dur_n)
                out[start:end] += 0.22 * bass[: end - start]

        # Soft muted Rhodes-like chord on beat 0 and upbeat pluck on beat 2.5
        if step == 0:
            dur_n = int(min(beat_dur * 3.6, duration_sec - b * beat_dur) * SR)
            if dur_n > 10:
                tc = np.linspace(0.0, dur_n / SR, dur_n, endpoint=False)
                chord_sig = np.zeros(dur_n)
                for freq in chords[bar]:
                    chord_sig += np.sin(2 * np.pi * freq * tc) * 0.22
                env = np.minimum(1.0, tc / 0.04) * np.exp(-tc * 1.4)
                end = min(n, start + dur_n)
                out[start:end] += 0.16 * chord_sig[: end - start] * env[: end - start]

        # Tiny muted percussive tick on offbeats for momentum
        if step in (1, 3):
            dur_n = int(0.045 * SR)
            if start + dur_n < n:
                tt = np.linspace(0.0, dur_n / SR, dur_n, endpoint=False)
                hat = np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt * 70)
                out[start : start + dur_n] += 0.06 * hat

    # Smooth fade-in and fade-out
    fade_in = min(n, int(0.4 * SR))
    fade_out = min(n, int(1.0 * SR))
    out[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    # Normalize gently
    peak = np.max(np.abs(out)) + 1e-9
    return 0.55 * (out / peak)


def write_wav_mono(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
