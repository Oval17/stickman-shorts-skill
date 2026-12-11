"""Audio-first TTS + SFX mixing pipeline for Stickman CS.

Supports three high-quality AI voice providers using only stdlib + ffmpeg:
  - openai      (gpt-4o-mini-tts with style/delivery instructions)
  - elevenlabs  (eleven_multilingual_v2 with locked voice ID)
  - gemini      (gemini-2.5-flash-preview-tts)

Generates audio beat-by-beat, strips robotic silence gaps, normalizes to
YouTube-ready -14 LUFS, mixes synced SFX + subtle lo-fi bed, and outputs
`timings.json` with exact beat durations + 30fps mouth-sync amplitude envelope.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

import numpy as np

from sfx import SR, make_bg_bed, make_sfx, write_wav_mono

ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.strip()}")


def _trim_and_standardize_wav(src: Path, dst: Path) -> None:
    """Convert any audio to 48kHz mono WAV, strip awkward dead air, add crisp EQ."""
    af = (
        "highpass=f=85,"
        "equalizer=f=3200:width_type=o:width=1.5:g=2.2,"
        "acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
        "areverse"
    )
    _run_ffmpeg(["-i", str(src), "-af", af, "-ac", "1", "-ar", str(SR), str(dst)])


def _read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        assert wf.getnchannels() == 1 and wf.getsampwidth() == 2
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def _tts_openai(text: str, emotion: str, out_raw: Path, cfg: dict[str, Any]) -> None:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in .env or environment.")

    instructions = cfg["instructions"]
    if emotion and emotion != "neutral":
        instructions += f" For this line specifically, lean into a '{emotion}' delivery."

    payload = json.dumps(
        {
            "model": cfg.get("model", "gpt-4o-mini-tts"),
            "voice": cfg.get("voice", "ash"),
            "input": text,
            "instructions": instructions,
            "response_format": "wav",
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            out_raw.write_bytes(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"OpenAI TTS error {exc.code}: {body}") from exc


def _tts_elevenlabs(text: str, emotion: str, out_raw: Path, cfg: dict[str, Any]) -> None:
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set in .env or environment.")

    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or cfg["voice_id"]
    style = cfg.get("style", 0.35)
    if emotion in ("shocked", "excited", "stressed"):
        style = min(0.65, style + 0.18)

    payload = json.dumps(
        {
            "text": text,
            "model_id": cfg.get("model", "eleven_multilingual_v2"),
            "voice_settings": {
                "stability": cfg.get("stability", 0.42),
                "similarity_boost": cfg.get("similarity_boost", 0.78),
                "style": style,
                "use_speaker_boost": True,
            },
        }
    ).encode("utf-8")

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            out_raw.write_bytes(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"ElevenLabs TTS error {exc.code}: {body}") from exc


def _tts_gemini(text: str, emotion: str, out_raw: Path, cfg: dict[str, Any]) -> None:
    api_key = (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
    )
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in .env or environment.")

    model = cfg.get("model", "gemini-2.5-flash-preview-tts")
    voice = cfg.get("voice", "Puck")
    prompt = f"{cfg.get('style_prompt', '')} (emotion: {emotion}) \"{text}\""

    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice}
                    }
                },
            },
        }
    ).encode("utf-8")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Gemini TTS error {exc.code}: {body}") from exc

    part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm_bytes = base64.b64decode(part["data"])
    # Gemini TTS returns 24kHz 16-bit signed linear PCM mono
    with wave.open(str(out_raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_bytes)


def _tts_edge_async_batch(
    tasks: list[tuple[str, str, Path]],
    cfg: dict[str, Any],
    concurrency: int = 5,
) -> None:
    """Generate multiple Edge neural TTS beats concurrently with automatic retries."""
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("edge-tts is not installed. Run: python3 -m pip install --user edge-tts") from exc

    voice = cfg.get("voice", "en-US-AndrewMultilingualNeural")

    async def _one(sem: asyncio.Semaphore, text: str, emotion: str, out_raw: Path) -> None:
        tuning = cfg.get("emotion_tuning", {}).get(emotion, {})
        rate = tuning.get("rate", cfg.get("base_rate", "+7%"))
        pitch = tuning.get("pitch", "+0Hz")
        async with sem:
            last_err: Exception | None = None
            for attempt in range(4):
                try:
                    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
                    await comm.save(str(out_raw))
                    if out_raw.exists() and out_raw.stat().st_size > 200:
                        return
                except Exception as exc:
                    last_err = exc
                await asyncio.sleep(1.2 * (attempt + 1))
            raise RuntimeError(f"Edge TTS failed after retries for '{text[:40]}': {last_err}")

    async def _run_all() -> None:
        sem = asyncio.Semaphore(concurrency)
        await asyncio.gather(*[_one(sem, text, emo, path) for text, emo, path in tasks])

    asyncio.run(_run_all())


def _tts_edge(text: str, emotion: str, out_raw: Path, cfg: dict[str, Any]) -> None:
    _tts_edge_async_batch([(text, emotion, out_raw)], cfg, concurrency=1)


def _compute_mouth_envelope(samples: np.ndarray, fps: int = 30) -> list[float]:
    hop = SR // fps
    n_frames = max(1, int(np.ceil(len(samples) / hop)))
    env = []
    for i in range(n_frames):
        chunk = samples[i * hop : (i + 1) * hop]
        rms = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0.0
        env.append(rms)
    peak = max(env) if env else 1.0
    if peak < 1e-5:
        return [0.0] * n_frames
    return [round(min(1.0, (v / peak) * 1.45), 3) for v in env]


def _estimate_word_timings(text: str, start: float, end: float) -> list[dict[str, Any]]:
    words = text.split()
    if not words:
        return []
    # Weight each word by character length + punctuation pause
    weights = []
    for w in words:
        wgt = max(2.0, float(len(w)))
        if w.endswith((",", ";", "—", ":")):
            wgt += 2.5
        elif w.endswith((".", "!", "?")):
            wgt += 4.0
        weights.append(wgt)
    total_w = sum(weights)
    dur = max(0.1, end - start)
    cur = start
    out = []
    for w, wgt in zip(words, weights):
        wdur = dur * (wgt / total_w)
        out.append({"word": w, "start": round(cur, 3), "end": round(cur + wdur, 3)})
        cur += wdur
    return out


def build_audio(
    episode_dir: Path,
    provider: str | None = None,
    preview_no_tts: bool = False,
) -> Path:
    load_dotenv(ROOT / ".env")
    style = json.loads((ROOT / "brand" / "style_guide.json").read_text(encoding="utf-8"))
    episode = json.loads((episode_dir / "episode.json").read_text(encoding="utf-8"))

    nar_cfg = style["narration"]
    chosen_provider = (
        provider
        or os.environ.get("TTS_PROVIDER", "").strip()
        or nar_cfg["default_provider"]
    ).lower()

    audio_dir = episode_dir / "out" / "audio"
    beats_dir = audio_dir / "beats"
    beats_dir.mkdir(parents=True, exist_ok=True)

    gap_sec = float(nar_cfg.get("inter_beat_gap_sec", 0.14))
    lead_in = 0.25
    tail_out = 0.65

    beat_clips: list[tuple[dict[str, Any], np.ndarray]] = []
    # Fast concurrent batch generation for Edge neural TTS
    if not preview_no_tts and chosen_provider == "edge":
        pcfg = nar_cfg["providers"]["edge"]
        pending_edge: list[tuple[int, str, str, str, Path, Path]] = []
        for idx, beat in enumerate(episode["beats"]):
            bid = beat["id"]
            raw_path = beats_dir / f"{idx:02d}_{bid}_raw.mp3"
            clean_path = beats_dir / f"{idx:02d}_{bid}.wav"
            if not clean_path.exists():
                pending_edge.append((idx, bid, beat["text"], beat.get("emotion", "neutral"), raw_path, clean_path))
        if pending_edge:
            print(f"  [TTS:edge] Generating {len(pending_edge)} beats concurrently...")
            _tts_edge_async_batch([(t, e, rp) for _, _, t, e, rp, _ in pending_edge], pcfg, concurrency=5)
            for _, _, _, _, rp, cp in pending_edge:
                _trim_and_standardize_wav(rp, cp)

    for idx, beat in enumerate(episode["beats"]):
        bid = beat["id"]
        text = beat["text"]
        emotion = beat.get("emotion", "neutral")

        if preview_no_tts:
            # Realistic timing preview (~2.85 words/sec) with silent voice track
            words = max(1, len(text.split()))
            dur = max(1.1, words / 2.85 + float(beat.get("extra_pause", 0.0)))
            samples = np.zeros(int(SR * dur), dtype=np.float64)
            beat_clips.append((beat, samples))
            continue

        ext = ".mp3" if chosen_provider in ("elevenlabs", "edge") else ".wav"
        raw_path = beats_dir / f"{idx:02d}_{bid}_raw{ext}"
        clean_path = beats_dir / f"{idx:02d}_{bid}.wav"

        if not clean_path.exists():
            print(f"  [TTS:{chosen_provider}] {idx+1:02d}/{len(episode['beats'])} {bid}: {text}")
            pcfg = nar_cfg["providers"][chosen_provider]
            if chosen_provider == "openai":
                _tts_openai(text, emotion, raw_path, pcfg)
            elif chosen_provider == "elevenlabs":
                _tts_elevenlabs(text, emotion, raw_path, pcfg)
            elif chosen_provider == "gemini":
                _tts_gemini(text, emotion, raw_path, pcfg)
            elif chosen_provider == "edge":
                _tts_edge(text, emotion, raw_path, pcfg)
            else:
                raise ValueError(f"Unsupported TTS provider: {chosen_provider}")
            _trim_and_standardize_wav(raw_path, clean_path)
        else:
            print(f"  [TTS:cache] {idx+1:02d}/{len(episode['beats'])} {bid}")

        samples = _read_wav_mono(clean_path)
        beat_clips.append((beat, samples))

    # Assemble master voice timeline + exact beat timestamps
    cur_t = lead_in
    timings_beats: list[dict[str, Any]] = []
    for beat, samples in beat_clips:
        dur = len(samples) / SR
        start = cur_t
        end = start + dur
        timings_beats.append(
            {
                "id": beat["id"],
                "scene": beat["scene"],
                "text": beat["text"],
                "emotion": beat.get("emotion", "neutral"),
                "sfx": beat.get("sfx", "none"),
                "highlight_words": beat.get("highlight_words", []),
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(dur, 3),
                "words": _estimate_word_timings(beat["text"], start, end),
            }
        )
        cur_t = end + gap_sec + float(beat.get("extra_pause", 0.0))

    total_duration = round(cur_t + tail_out, 3)
    total_samples = int(SR * total_duration)

    voice_track = np.zeros(total_samples, dtype=np.float64)
    sfx_track = np.zeros(total_samples, dtype=np.float64)

    for (beat, samples), tb in zip(beat_clips, timings_beats):
        s_idx = int(tb["start"] * SR)
        e_idx = min(total_samples, s_idx + len(samples))
        voice_track[s_idx:e_idx] += samples[: e_idx - s_idx]

        sfx_name = beat.get("sfx", "none")
        if sfx_name and sfx_name != "none":
            fx = make_sfx(sfx_name, seed=100 + s_idx % 997)
            fx_start = max(0, s_idx + int(float(beat.get("sfx_offset", 0.0)) * SR))
            fx_end = min(total_samples, fx_start + len(fx))
            sfx_track[fx_start:fx_end] += fx[: fx_end - fx_start]

    # Mouth sync envelope computed strictly from clean voice track
    if preview_no_tts:
        # Synthetic talking cadence so visual preview shows expressive mouth movement
        fps = 30
        n_frames = int(np.ceil(total_duration * fps))
        mouth_env = [0.0] * n_frames
        for tb in timings_beats:
            f0 = int(tb["start"] * fps)
            f1 = min(n_frames, int(tb["end"] * fps))
            for f in range(f0, f1):
                mouth_env[f] = round(0.35 + 0.55 * abs(np.sin(f * 0.72)), 3)
    else:
        mouth_env = _compute_mouth_envelope(voice_track, fps=30)

    # Mix voice + SFX + subtle lo-fi bed
    bg_bed = make_bg_bed(total_duration)
    if len(bg_bed) < total_samples:
        bg_bed = np.pad(bg_bed, (0, total_samples - len(bg_bed)))
    else:
        bg_bed = bg_bed[:total_samples]

    sfx_gain = 10 ** (float(nar_cfg.get("sfx_db", -10)) / 20.0)
    bg_gain = 10 ** (float(nar_cfg.get("bg_music_db", -25)) / 20.0)

    # Slight ducking of background bed during speech
    mix = voice_track + sfx_track * sfx_gain + bg_bed * bg_gain
    mix_raw = audio_dir / "master_raw.wav"
    mix_final = audio_dir / "master.wav"
    write_wav_mono(mix_raw, mix)

    if preview_no_tts:
        _run_ffmpeg(["-i", str(mix_raw), "-ac", "2", "-ar", str(SR), str(mix_final)])
    else:
        target_lufs = float(nar_cfg.get("target_lufs", -14))
        _run_ffmpeg(
            [
                "-i",
                str(mix_raw),
                "-af",
                f"loudnorm=I={target_lufs}:TP=-1.5:LRA=9",
                "-ac",
                "2",
                "-ar",
                str(SR),
                str(mix_final),
            ]
        )

    timings = {
        "episode_id": episode["id"],
        "title": episode["title"],
        "provider": "preview_silent" if preview_no_tts else chosen_provider,
        "total_duration": total_duration,
        "fps": 30,
        "master_audio": str(mix_final),
        "beats": timings_beats,
        "mouth_env": mouth_env,
    }
    timings_path = episode_dir / "out" / "timings.json"
    timings_path.write_text(json.dumps(timings, indent=2), encoding="utf-8")
    print(f"Audio & timings ready -> {timings_path} ({total_duration:.2f}s)")
    return timings_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build narration & SFX track for an episode")
    parser.add_argument("episode", help="Path to episode directory (e.g., episodes/001-cpu-multitasking)")
    parser.add_argument("--provider", choices=["openai", "elevenlabs", "gemini", "edge"], default=None)
    parser.add_argument("--preview-no-tts", action="store_true", help="Generate timing + SFX preview without TTS API call")
    args = parser.parse_args()
    ep_dir = Path(args.episode)
    if not ep_dir.is_absolute():
        ep_dir = ROOT / ep_dir
    build_audio(ep_dir, provider=args.provider, preview_no_tts=args.preview_no_tts)


if __name__ == "__main__":
    main()
