"""Batch audio & multi-core video builder for Stickman CS episodes.

Supports resumable batch execution across all episodes under `episodes/`:
  - `--audio-only`  : Generates neural TTS + SFX + timings.json for episodes missing master.wav
  - `--render-only` : Renders MP4s (automatically picks `short` or `long` from episode.json)
  - `--all`         : Does both audio and video
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import render_episode
from tts import build_audio

ROOT = Path(__file__).resolve().parent.parent


def _discover_episodes(only_filter: str | None = None) -> list[Path]:
    eps_root = ROOT / "episodes"
    eps = sorted([p for p in eps_root.iterdir() if p.is_dir() and (p / "episode.json").exists()])
    if only_filter:
        eps = [p for p in eps if only_filter in p.name]
    return eps


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch build Stickman CS episodes")
    parser.add_argument("--audio-only", action="store_true")
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--filter", default=None, help="Only build episode dirs matching substring")
    parser.add_argument("--provider", default="edge")
    parser.add_argument("--audio-jobs", type=int, default=3, help="Concurrent episodes for TTS audio")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--ss", type=int, default=2)
    parser.add_argument("--force", action="store_true", help="Rebuild even if output exists")
    args = parser.parse_args()

    do_audio = args.audio_only or (not args.audio_only and not args.render_only)
    do_render = args.render_only or (not args.audio_only and not args.render_only)

    eps = _discover_episodes(args.filter)
    print(f"Found {len(eps)} episodes.")
    t_all = time.time()
    failed: list[tuple[str, str]] = []

    if do_audio:
        todo_audio = []
        for ep in eps:
            timings_p = ep / "out" / "timings.json"
            master_p = ep / "out" / "audio" / "master.wav"
            if not args.force and timings_p.exists() and master_p.exists():
                print(f"[AUDIO] SKIP (cached): {ep.name}", flush=True)
            else:
                todo_audio.append(ep)
        print(f"[AUDIO] Building {len(todo_audio)} episodes ({args.audio_jobs} concurrent)...", flush=True)

        def _do_one_audio(ep_path: Path) -> tuple[str, str | None]:
            try:
                build_audio(ep_path, provider=args.provider)
                return (ep_path.name, None)
            except Exception as exc:
                return (ep_path.name, str(exc))

        done_a = 0
        with ThreadPoolExecutor(max_workers=max(1, args.audio_jobs)) as pool:
            futs = [pool.submit(_do_one_audio, ep) for ep in todo_audio]
            for fut in as_completed(futs):
                done_a += 1
                name, err = fut.result()
                if err:
                    print(f"[AUDIO {done_a:02d}/{len(todo_audio)}] FAIL {name}: {err}", flush=True)
                    failed.append((name, f"audio: {err}"))
                else:
                    print(f"[AUDIO {done_a:02d}/{len(todo_audio)}] OK {name}", flush=True)

    if do_render:
        for i, ep in enumerate(eps, 1):
            meta = json.loads((ep / "episode.json").read_text(encoding="utf-8"))
            fmt = meta.get("format_default", "short")
            out_mp4 = ep / "out" / f"{meta['id']}_{fmt}.mp4"
            if not args.force and out_mp4.exists() and out_mp4.stat().st_size > 100_000:
                print(f"[VIDEO {i:02d}/{len(eps)}] SKIP (cached): {out_mp4.name}")
                continue
            if not (ep / "out" / "timings.json").exists():
                print(f"[VIDEO {i:02d}/{len(eps)}] SKIP (no timings): {ep.name}")
                failed.append((ep.name, "missing timings.json"))
                continue
            print(f"[VIDEO {i:02d}/{len(eps)}] Rendering ({fmt}): {ep.name}", flush=True)
            try:
                render_episode(ep, fmt=fmt, ss_override=args.ss, workers=args.workers, preset="veryfast")
            except Exception as exc:
                print(f"  ERROR render {ep.name}: {exc}", flush=True)
                failed.append((ep.name, f"render: {exc}"))

    elapsed = time.time() - t_all
    print(f"\nBatch finished in {elapsed:.1f}s | Failures: {len(failed)}")
    for name, err in failed:
        print(f"  FAIL: {name} -> {err}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
