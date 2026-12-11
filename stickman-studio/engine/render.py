"""High-speed multi-core dual-format (9:16 Short & 16:9 Long) video renderer.

Supports BOTH:
  - Custom `scenes.py` episodes (like 001-cpu-multitasking)
  - Universal data-driven `episode.json` episodes (via `universal_scenes.py`)

Uses ProcessPoolExecutor across CPU cores + cached dot-grid backgrounds for
~6-8x faster rendering while preserving 2x supersampled Geist ink quality.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from primitives import SketchCanvas

ROOT = Path(__file__).resolve().parent.parent

# Worker globals (initialized once per process in ProcessPoolExecutor)
_W_STYLE: dict[str, Any] = {}
_W_TIMINGS: dict[str, Any] = {}
_W_SCENES_CFG: dict[str, Any] = {}
_W_CUSTOM_MOD: Any = None
_W_FMT: str = "short"
_W_SS: int = 2
_W_W: int = 1080
_W_H: int = 1920
_W_FPS: int = 30


def _load_scene_module(episode_dir: Path):
    scenes_path = episode_dir / "scenes.py"
    if not scenes_path.exists():
        return None
    spec = importlib.util.spec_from_file_location("episode_scenes", scenes_path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    eng = str(Path(__file__).resolve().parent)
    if eng not in sys.path:
        sys.path.insert(0, eng)
    spec.loader.exec_module(mod)
    return mod


def _find_active_beat(beats: list[dict[str, Any]], t: float) -> tuple[int, dict[str, Any]]:
    """Switch scenes strictly when the next beat starts speaking (no early bleed)."""
    active_idx = 0
    for idx, b in enumerate(beats):
        if t >= b["start"]:
            active_idx = idx
        else:
            break
    return active_idx, beats[active_idx]


def _init_worker(episode_dir_str: str, fmt: str, ss: int) -> None:
    global _W_STYLE, _W_TIMINGS, _W_SCENES_CFG, _W_CUSTOM_MOD, _W_FMT, _W_SS, _W_W, _W_H, _W_FPS
    eng = str(Path(__file__).resolve().parent)
    if eng not in sys.path:
        sys.path.insert(0, eng)
    ep_dir = Path(episode_dir_str)
    _W_STYLE = json.loads((ROOT / "brand" / "style_guide.json").read_text(encoding="utf-8"))
    _W_TIMINGS = json.loads((ep_dir / "out" / "timings.json").read_text(encoding="utf-8"))
    ep_json = json.loads((ep_dir / "episode.json").read_text(encoding="utf-8"))
    _W_SCENES_CFG = ep_json.get("scenes", {})
    _W_CUSTOM_MOD = _load_scene_module(ep_dir)
    _W_FMT = fmt
    fcfg = _W_STYLE["formats"][fmt]
    _W_W = int(fcfg["width"])
    _W_H = int(fcfg["height"])
    _W_FPS = int(fcfg["fps"])
    _W_SS = ss


def _render_chunk(frame_indices: list[int]) -> bytes:
    from universal_scenes import render_universal_frame

    beats = _W_TIMINGS["beats"]
    mouth_env = _W_TIMINGS["mouth_env"]
    title = _W_TIMINGS["title"]
    buf = bytearray()
    for fi in frame_indices:
        t = fi / _W_FPS
        boil = fi // 5
        canvas = SketchCanvas(_W_W, _W_H, _W_STYLE, ss=_W_SS, boil_step=boil)
        b_idx, beat = _find_active_beat(beats, t)
        mouth = mouth_env[fi] if fi < len(mouth_env) else 0.0
        if _W_CUSTOM_MOD is not None:
            _W_CUSTOM_MOD.render_frame(canvas, t, beat, b_idx, beats, mouth, _W_FMT, title)
        else:
            render_universal_frame(canvas, t, beat, b_idx, beats, mouth, _W_FMT, title, _W_SCENES_CFG)
        buf.extend(canvas.finalize_rgb().tobytes())
    return bytes(buf)


def render_episode(
    episode_dir: Path,
    fmt: str = "short",
    keyframes_only: bool = False,
    ss_override: int | None = None,
    workers: int | None = None,
    preset: str = "veryfast",
) -> Path:
    from universal_scenes import render_universal_frame

    style = json.loads((ROOT / "brand" / "style_guide.json").read_text(encoding="utf-8"))
    timings_path = episode_dir / "out" / "timings.json"
    if not timings_path.exists():
        raise FileNotFoundError(f"{timings_path} not found. Run engine/tts.py first.")

    timings = json.loads(timings_path.read_text(encoding="utf-8"))
    ep_json = json.loads((episode_dir / "episode.json").read_text(encoding="utf-8"))
    scenes_cfg = ep_json.get("scenes", {})
    custom_mod = _load_scene_module(episode_dir)

    fcfg = style["formats"][fmt]
    w = int(fcfg["width"])
    h = int(fcfg["height"])
    fps = int(fcfg["fps"])
    ss = int(ss_override or fcfg.get("supersample", 2))

    total_dur = float(timings["total_duration"])
    total_frames = int(round(total_dur * fps))
    beats = timings["beats"]
    mouth_env = timings["mouth_env"]

    if keyframes_only:
        kf_dir = episode_dir / "out" / f"keyframes_{fmt}"
        kf_dir.mkdir(parents=True, exist_ok=True)
        seen: set[str] = set()
        sample_times: list[tuple[str, float]] = []
        for idx, b in enumerate(beats):
            key = f"{idx:02d}_{b['scene']}"
            if b["scene"] not in seen:
                seen.add(b["scene"])
                mid_t = (b["start"] + b["end"]) * 0.5
                sample_times.append((key, mid_t))
        for label, st in sample_times:
            frame_idx = min(total_frames - 1, max(0, int(st * fps)))
            boil = frame_idx // 5
            canvas = SketchCanvas(w, h, style, ss=ss, boil_step=boil)
            b_idx, beat = _find_active_beat(beats, st)
            mouth = mouth_env[frame_idx] if frame_idx < len(mouth_env) else 0.0
            if custom_mod is not None:
                custom_mod.render_frame(canvas, st, beat, b_idx, beats, mouth, fmt, timings["title"])
            else:
                render_universal_frame(canvas, st, beat, b_idx, beats, mouth, fmt, timings["title"], scenes_cfg)
            out_png = kf_dir / f"{label}.png"
            canvas.finalize_rgb().save(out_png)
            print(f"  [keyframe] {out_png.name} (t={st:.2f}s)")
        return kf_dir

    out_mp4 = episode_dir / "out" / f"{timings['episode_id']}_{fmt}.mp4"
    audio_path = Path(timings["master_audio"])

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]

    n_workers = workers if workers is not None else max(1, min(6, (os.cpu_count() or 4) - 1))
    chunk_size = 15
    chunks = [list(range(i, min(total_frames, i + chunk_size))) for i in range(0, total_frames, chunk_size)]

    t0 = time.time()
    print(f"Rendering {total_frames} frames ({total_dur:.2f}s) {w}x{h}@{fps}fps ({fmt}, ss={ss}, workers={n_workers})...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        done_frames = 0
        if n_workers <= 1:
            _init_worker(str(episode_dir), fmt, ss)
            for ch in chunks:
                proc.stdin.write(_render_chunk(ch))
                done_frames += len(ch)
        else:
            with ProcessPoolExecutor(
                max_workers=n_workers,
                initializer=_init_worker,
                initargs=(str(episode_dir), fmt, ss),
            ) as pool:
                for raw_bytes, ch in zip(pool.map(_render_chunk, chunks), chunks):
                    proc.stdin.write(raw_bytes)
                    done_frames += len(ch)
                    if done_frames % 300 < chunk_size or done_frames == total_frames:
                        pct = 100.0 * done_frames / total_frames
                        print(f"  [{pct:5.1f}%] frame {done_frames}/{total_frames} ({time.time() - t0:.1f}s)")
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg render failed with exit code {ret}")

    print(f"Video rendered -> {out_mp4} ({time.time() - t0:.1f}s)")
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Stickman CS episode")
    parser.add_argument("episode", help="Episode directory path")
    parser.add_argument("--format", choices=["short", "long"], default="short")
    parser.add_argument("--keyframes", action="store_true", help="Dump keyframe PNGs per scene for fast QA")
    parser.add_argument("--ss", type=int, default=None, help="Override supersample factor (1 or 2)")
    parser.add_argument("--workers", type=int, default=None, help="Parallel frame worker count")
    parser.add_argument("--preset", default="veryfast", help="x264 preset")
    args = parser.parse_args()
    ep_dir = Path(args.episode)
    if not ep_dir.is_absolute():
        ep_dir = ROOT / ep_dir
    render_episode(ep_dir, fmt=args.format, keyframes_only=args.keyframes, ss_override=args.ss, workers=args.workers, preset=args.preset)


if __name__ == "__main__":
    main()
