---
name: stickman-video
description: >-
  Generate standardized, publication-ready vertical Stickman CS explainer videos
  for YouTube Shorts, Instagram Reels, and TikTok (9:16, 1080x1920) from any
  computer-science or tech topic. Use when the user invokes /stickman-video or
  asks to create a new stickman Short or Reel using the locked Geist design
  system and audio-first pipeline.
---

# Stickman Shorts & Reels Producer (`/stickman-video`)

Turns a single topic prompt (e.g., `/stickman-video How DNS works`) into a
complete, visually verified, audio-first vertical `9:16` (`1080x1920`) stickman
explainer MP4 inside `stickman-studio/`.

> **Scope:** This skill is strictly for **vertical Shorts & Reels (`9:16`, ~40–50s)**.

## Workspace Root
All engine files, brand assets, and episodes live in:
`/Users/Oval_Elephant35/desktop/stickman-studio`

## Step-by-Step Procedure

### 1. Parse Topic & Assign Episode Slug
- Extract the core CS/tech concept from the user's message.
- Pick the next sequential folder name under `stickman-studio/episodes/` (e.g., `052-how-compilers-work`).
- Format is always vertical `short` (`1080x1920`, `30fps`, `9:16`, ~40–48 seconds, 9–11 beats, 7–9 scenes).

### 2. Write the Anti-Slop Script & Visual Storyboard (`episode.json`)
Read [references/episode_template.md](./references/episode_template.md) and write
`episodes/<slug>/episode.json` using the 12 universal animated templates in
`engine/universal_scenes.py` (no custom `scenes.py` required unless bespoke
drawing is explicitly needed).

**Non-negotiable script rules:**
- **Zero AI clichés:** Never use *"Have you ever wondered"*, *"In today's digital age"*, *"Let's dive in"*, *"Crucial"*, *"Fascinating"*, *"Tapestry"*, *"Welcome back"*, or *"Game changer"*.
- **Pattern-interrupt hook (beat 1):** Bold claim, myth-bust, or sharp one-liner in `<= 9` words.
- **Spoken rhythm:** 6–14 words per beat, spoken contractions (`it's`, `can't`, `here's`), natural comedic pauses.
- **Structure:** Hook -> Common Illusion -> Core Reality -> Stickman Analogy -> Step-by-Step Mechanism -> Gotcha/Edge Case -> Punchy Takeaway + CTA.

### 3. Enforce the Locked Geist Design System
Read [references/design_system.md](./references/design_system.md) BEFORE defining
scenes in `episode.json`.

**Mandatory design invariants (never violate):**
1. **Single font family:** Official `Geist-Variable.ttf` only — never mix fonts.
2. **Slot 1 (Title Bar):** Always display the actual video title at the top with the coral indicator dot and thin hairline divider (never episode numbers or dark pills).
3. **Slot 2 (Scene Header):** Numbered uppercase tracked kicker (`01 · THE MYTH`) + bold Geist headline with 1 colored accent phrase — never ad-hoc pills, boxes, or random underlines.
4. **Slot 3 (Stage):** Use a variety of the 12 universal animated templates (`hero_statement`, `grid_cards`, `single_slot_core`, `juggle_orbit`, `timeline_slices`, `flow_pipeline`, `vs_scoreboard`, `meter_gauge`, `binary_bits`, `stack_cascade`, `compare_split`, `takeaway_summary`). Never repeat the same template back-to-back, and never use emojis or unsupported Unicode symbols.
5. **Slot 4 (Stickman):** Fixed floor baseline across all scenes, audio-synced mouth movement, expressive poses & emotions.
6. **Slot 5 (Spoken-Only Captions):** Paper-native single-phrase kinetic captions (3–4 words max, yellow/coral marker highlight, no black box, hidden during silences and slide cuts).

### 4. Generate Audio First (Neural TTS + SFX + Timings)
Run the audio pipeline using the provider in `stickman-studio/.env` (defaults to
free neural voice `edge` / `en-US-AndrewMultilingualNeural`, or `gemini` /
`openai` / `elevenlabs` when configured):

```bash
python3 /Users/Oval_Elephant35/desktop/stickman-studio/engine/tts.py \
  /Users/Oval_Elephant35/desktop/stickman-studio/episodes/<slug>
```

Verify `episodes/<slug>/out/timings.json` and `out/audio/master.wav` were created.

### 5. Mandatory Visual QA via Keyframes
Dump keyframes for every scene before full rendering:

```bash
python3 /Users/Oval_Elephant35/desktop/stickman-studio/engine/render.py \
  /Users/Oval_Elephant35/desktop/stickman-studio/episodes/<slug> \
  --format short --keyframes
```

Inspect the generated PNGs in `out/keyframes_short/` using `read_file` to verify:
- Zero text clipping, overflow, or missing glyph boxes
- Zero overlapping props or face collisions
- Strict 5-slot Geist consistency across every scene

### 6. Render Final 9:16 MP4 & Verify Streams
Render the full 2x-supersampled vertical Short across CPU cores:

```bash
python3 /Users/Oval_Elephant35/desktop/stickman-studio/engine/render.py \
  /Users/Oval_Elephant35/desktop/stickman-studio/episodes/<slug> \
  --format short
```

Verify the final MP4 with `ffprobe` (`h264`, `1080x1920`, `30fps`, `aac 48kHz stereo`) and share a clickable `file://` link to the finished Short/Reel.
