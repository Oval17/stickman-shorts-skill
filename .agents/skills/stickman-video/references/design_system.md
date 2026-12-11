# Stickman Shorts & Reels — Locked Geist Design System (9:16)

Every vertical Short/Reel (`1080x1920`, `30fps`) MUST follow this exact visual
grammar so the entire channel feels cohesive and unmistakable.

## 1. Typography (One Font Family Only)
- **Font:** Official `Geist-Variable.ttf` (`stickman-studio/brand/fonts/Geist-Variable.ttf`)
- **Weight Roles:**
  - `extrabold (800)` — Scene headline (`50px`) & hero callouts
  - `bold (700)` — Spoken-only kinetic captions (`48px`), chip labels (`26px`)
  - `semibold (600)` — Top video title (`28px`), uppercase tracked kickers (`21px`, tracking `3.2`), footnotes (`22px`)
  - `medium (500)` — Secondary diagram details (`18–24px`)

## 2. Semantic Palette (`brand/style_guide.json`)
- **Paper Background:** `#FAF7F2` with `#E5DFD3` dot grid (`44px` spacing)
- **Divider Hairline:** `#DDD6C7`
- **Primary Ink:** `#181B22`
- **Soft / Kicker Ink:** `#6E7485`
- **Upcoming Caption Ink:** `#9CA3AF`
- **Surface Card:** `#FFFFFF`, stroke `#181B22` (`3.5px`), flat shadow `#E2DACB` (`6px, 7px`), radius `18–22px`
- **Functional Accents (strictly semantic):**
  - Primary Concept (Cobalt): `#2563EB`
  - Alert / Mistake / Key Emphasis (Coral): `#E5484D`
  - Positive / Node 1 (Emerald): `#0D9488`
  - Secondary Node (Violet): `#7C3AED`
  - Warning / Node 4 (Amber): `#D97706`
  - Active Caption Highlighter (Marker Yellow): `#FDE047`

## 3. Five Fixed Layout Slots (`1080x1920` Vertical Safe Grid)

| Slot | Coordinates (`1080x1920`) | Purpose |
| :--- | :--- | :--- |
| **1. Title Bar** | `y = 108`, hairline `y = 152` | Actual video title + coral indicator dot + thin divider (replaces episode badges) |
| **2. Scene Header** | Kicker `y = 218`, Headline `y = 276` | Numbered uppercase kicker (`01 · ...`) + bold Geist headline with 1 colored phrase |
| **3. Stage Zone** | Centered `(540, 665)`, width `<= 860` | Animated diagrams, cards, timelines, chips — kept strictly above stickman head |
| **4. Stickman Zone** | `cx = 540`, `hip_y = 1265`, `scale = 54` | Fixed floor baseline across every scene with audio-synced mouth & blinking |
| **5. Kinetic Captions** | Centered `x = 540`, baseline `y = 1610` | Paper-native single-line spoken phrases (3–4 words max, no dark box, hidden during silences/cuts) |

## 4. Stickman Poses & Emotions (`engine/stickman.py`)
- **Poses:** `explain`, `point_up`, `point_right`, `smug`, `juggle`, `panic`, `sprint`, `shrug`, `facepalm`
- **Emotions:** `neutral`, `smug`, `shocked`, `stressed`, `excited`, `deadpan`
- **Overlays:** `accent_tie=True`, `sweat=True`, `speed_lines=True`, audio-driven `mouth_open=mouth`

## 5. Forbidden Visual Patterns
- No episode-number black pills in the header.
- No black rectangle box behind subtitles.
- No multi-line caption bleed across slide transitions (slides cut strictly on `beat["start"]`).
- No mixing multiple fonts (Geist only).
- No ad-hoc colored pill subheadings or inconsistent underlines.
- No emojis or unsupported Unicode symbol glyphs — use vector primitives only.
