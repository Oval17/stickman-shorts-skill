# Shorts & Reels Episode Schema (`episode.json`)

Every Short/Reel lives in `stickman-studio/episodes/<NNN-slug>/episode.json`
and renders directly via `engine/universal_scenes.py` (no custom Python needed).

## 1. JSON Structure

```json
{
  "id": "023-how-dns-works",
  "title": "How DNS Finds Any Website in 20 Milliseconds",
  "format_default": "short",
  "scenes": {
    "s01_hook": {
      "kicker": "01 · THE MYTH",
      "headline": "Browsers can't read names.",
      "accent_phrase": "names.",
      "accent_color": "red",
      "pose": "point_up",
      "template": "hero_statement",
      "props": {
        "big_text": "GOOGLE.COM",
        "sub_text": "Means nothing to network routers",
        "strikethrough": true,
        "footnote": "Computers only route numeric IP addresses"
      }
    }
  },
  "beats": [
    {
      "id": "b01_hook",
      "scene": "s01_hook",
      "text": "Your browser has no idea what google.com means.",
      "emotion": "smug",
      "pose": "point_up",
      "sfx": "thud",
      "extra_pause": 0.12,
      "highlight_words": ["no", "idea"]
    }
  ]
}
```

## 2. Universal Animated Templates (`engine/universal_scenes.py`)

1. **`hero_statement`**: `{"big_text", "sub_text", "strikethrough": bool, "footnote"}`
2. **`grid_cards`**: `{"items": [{"label", "color"}], "crossed": [idx], "dimmed": [idx], "footnote"}`
3. **`single_slot_core`**: `{"sublabel", "active_task", "active_color", "overloaded": bool, "waiting": [...], "crossed_waiting": bool, "footnote"}`
4. **`juggle_orbit`**: `{"items": [{"label", "color"} x4], "footnote"}`
5. **`timeline_slices`**: `{"items": [{"label", "color"} x3-4], "slice_label", "core_sublabel", "speed", "footnote"}`
6. **`flow_pipeline`**: `{"nodes": [{"label", "color"} x3], "sub_nodes": [str x3], "detail_card", "footnote"}`
7. **`vs_scoreboard`**: `{"left": {"title", "color", "points": [str x3]}, "right": {"title", "color", "points": [str x3]}, "footnote"}`
8. **`meter_gauge`**: `{"bars": [{"label", "value": 0..1, "tag", "color"} x3-4], "footnote"}`
9. **`binary_bits`**: `{"bits": "01001011", "animate_flip": bool, "equation", "result", "footnote"}`
10. **`stack_cascade`**: `{"cards": [str x6], "shake": bool, "meter_label", "meter_color"}`
11. **`compare_split`**: `{"top_label", "bottom_label", "rows": [{"label", "color"} x3]}`
12. **`takeaway_summary`**: `{"chain", "punchline", "cta"}`

## 3. Supported Vocabulary
- **Colors:** `red` | `blue` | `teal` | `purple` | `amber` | `indigo` | `ink`
- **Poses:** `explain` | `point_up` | `point_right` | `smug` | `juggle` | `panic` | `sprint` | `shrug` | `facepalm`
- **Emotions:** `neutral` | `smug` | `shocked` | `stressed` | `excited` | `deadpan`
- **SFX:** `none` | `pop` | `whoosh` | `switch` | `tick_fast` | `ding` | `buzz` | `thud`

## 4. Pacing & Sizing Guardrails
- **Beats per Short:** 9–11 beats (~105–125 words -> ~40–48 seconds).
- **Scenes per Short:** 7–9 distinct scenes, never repeating the same template consecutively.
- **Text limits:** Headline `<= 34` chars, card labels `<= 14` chars, footnote `<= 54` chars.
