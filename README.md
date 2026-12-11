# Stickman Shorts Skill (`/stickman-video`)

A standardized, audio-first AI production skill and animation engine for generating publication-ready **vertical Stickman CS explainer videos (`9:16`, `1080×1920`)** for YouTube Shorts, Instagram Reels, and TikTok.

## Features
- **Locked Geist Swiss-Editorial Design System** — Warm dot-grid notebook canvas, official `Geist` variable typography, 5 fixed layout slots, and consistent surface cards.
- **Spoken-Only Kinetic Captions** — Paper-native single-phrase captions (3–4 words max, zero dark box, hidden during silences and slide transitions).
- **12 Universal Animated CS Templates** — Data-driven scenes (`hero_statement`, `grid_cards`, `single_slot_core`, `juggle_orbit`, `timeline_slices`, `flow_pipeline`, `vs_scoreboard`, `meter_gauge`, `binary_bits`, `stack_cascade`, `compare_split`, `takeaway_summary`) rendered directly from `episode.json`.
- **Audio-First Pipeline** — Neural TTS (`edge`, `gemini`, `openai`, `elevenlabs`), automatic silence trimming, `-14 LUFS` broadcast loudness mastering, procedural SFX, subtle lo-fi bed, and real waveform-driven mouth sync.
- **Multi-Core Renderer** — 2x supersampled parallel frame rendering piped straight into FFmpeg (`H.264 + AAC 48kHz stereo`).

## Usage
Once installed in `.agents/skills/stickman-video/`, invoke the skill directly in Antigravity:

```text
/stickman-video How DNS finds any website in 20ms
```

## License
MIT
