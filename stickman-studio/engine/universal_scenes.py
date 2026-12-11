"""Universal data-driven scene renderer for Stickman CS (Short 9:16 & Long 16:9).

Renders 12 studio-grade animated CS explainer visual templates strictly on
`engine/design_system.py` directly from `episode.json` scene definitions —
guaranteeing zero layout bugs, zero broken glyphs, and 100% Geist Swiss-Editorial
consistency across 50+ Shorts and 3-4 minute Long-Form videos.
"""

from __future__ import annotations

import math
from typing import Any

from design_system import (
    draw_app_chip,
    draw_caption_footnote,
    draw_cpu_chip,
    draw_scene_header,
    draw_title_bar,
)
from primitives import SketchCanvas, ease_out_back, ease_out_cubic, hex_to_rgba, lerp
from stickman import draw_stickman

ACCENT_MAP = {
    "red": "#E5484D",
    "coral": "#E5484D",
    "blue": "#2563EB",
    "cobalt": "#2563EB",
    "teal": "#0D9488",
    "green": "#0D9488",
    "purple": "#7C3AED",
    "violet": "#7C3AED",
    "amber": "#D97706",
    "orange": "#D97706",
    "indigo": "#4F46E5",
    "ink": "#181B22",
}

CYCLE_COLORS = ["#0D9488", "#2563EB", "#7C3AED", "#D97706", "#E5484D", "#4F46E5"]


def _resolve_color(name: str | None, default: str = "#2563EB") -> str:
    if not name:
        return default
    if name.startswith("#"):
        return name
    return ACCENT_MAP.get(name.lower(), default)


def _scene_bounds(beats: list[dict[str, Any]], scene_name: str) -> tuple[float, float]:
    starts = [b["start"] for b in beats if b["scene"] == scene_name]
    ends = [b["end"] for b in beats if b["scene"] == scene_name]
    return (min(starts), max(ends)) if starts else (0.0, 1.0)


def _truncate(text: str, max_chars: int) -> str:
    text = str(text)
    return text if len(text) <= max_chars else text[: max_chars - 1].rstrip() + "…"


def render_universal_frame(
    canvas: SketchCanvas,
    t: float,
    beat: dict[str, Any],
    beat_idx: int,
    beats: list[dict[str, Any]],
    mouth: float,
    fmt: str,
    title: str,
    scenes_cfg: dict[str, dict[str, Any]],
) -> None:
    canvas.draw_paper_background()
    m = draw_title_bar(canvas, title, fmt)

    scene_id = beat["scene"]
    sc = scenes_cfg.get(scene_id, {})
    s_start, _ = _scene_bounds(beats, scene_id)
    lt = max(0.0, t - s_start)

    cx, cy = m.stage_cx, m.stage_cy

    # Slot 2: Unified Swiss-Editorial Scene Header
    kicker = sc.get("kicker", f"{beat_idx + 1:02d} · CONCEPT")
    headline = sc.get("headline", title)
    accent_phrase = sc.get("accent_phrase")
    accent_color = _resolve_color(sc.get("accent_color"), canvas.pal["accent_primary"])
    draw_scene_header(canvas, m, kicker=kicker, headline=headline, accent_phrase=accent_phrase, accent_color=accent_color, fmt=fmt)

    tpl = sc.get("template", "hero_statement")
    props = sc.get("props", {})
    pose = beat.get("pose") or sc.get("pose", "explain")
    emotion = beat.get("emotion", "neutral")
    sweat = emotion == "stressed" or bool(sc.get("sweat", False))
    speed_lines = pose == "sprint" or bool(sc.get("speed_lines", False))

    # ------------------------------------------------------------------
    # TEMPLATE 1: hero_statement (Hook / Myth / Reveal card)
    # ------------------------------------------------------------------
    if tpl == "hero_statement":
        pop = ease_out_back(min(1.0, lt / 0.34))
        cw, ch = 780 * pop, 280 * pop
        if cw > 40:
            canvas.sketch_card((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), radius=22)
            if pop > 0.65:
                big = _truncate(props.get("big_text", "THE REALITY"), 24)
                sub = _truncate(props.get("sub_text", ""), 48)
                big_size = 54 if len(big) <= 14 else (44 if len(big) <= 20 else 36)
                canvas.text_centered(cx, cy - 42, big, font_key="extrabold", size=big_size, color=canvas.pal["ink"])
                if props.get("strikethrough"):
                    sw = min(560, len(big) * big_size * 0.56) * ease_out_cubic(min(1.0, max(0.0, (lt - 0.25) / 0.28)))
                    if sw > 12:
                        canvas.sketch_line((cx - sw / 2, cy - 42), (cx + sw / 2, cy - 42), color=canvas.pal["accent_red"], width=7, seed=12)
                if sub:
                    canvas.text_centered(cx, cy + 44, sub, font_key="medium", size=30, color=canvas.pal["ink_soft"])
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 195, _truncate(props["footnote"], 52))

    # ------------------------------------------------------------------
    # TEMPLATE 2: grid_cards (2x2 or 3x2 animated tactile chips)
    # ------------------------------------------------------------------
    elif tpl == "grid_cards":
        items = props.get("items", ["Item A", "Item B", "Item C", "Item D"])[:6]
        crossed_idx = set(props.get("crossed", []))
        dimmed_idx = set(props.get("dimmed", []))
        cols = 2
        rows = math.ceil(len(items) / cols)
        y_gap = 128 if rows <= 2 else 112
        y_top = cy - ((rows - 1) * y_gap) / 2 - 10
        for idx, raw in enumerate(items):
            name = raw["label"] if isinstance(raw, dict) else str(raw)
            col = _resolve_color(raw.get("color") if isinstance(raw, dict) else None, CYCLE_COLORS[idx % len(CYCLE_COLORS)])
            r, c = divmod(idx, cols)
            ax = cx + (-190 if c == 0 else 190)
            ay = y_top + r * y_gap
            appear = ease_out_back(min(1.0, max(0.0, (lt - idx * 0.1) / 0.28)))
            if appear > 0.05:
                bob = math.sin(t * 4.0 + idx * 1.3) * 5
                is_dim = idx in dimmed_idx or idx in crossed_idx
                draw_app_chip(
                    canvas,
                    ax,
                    ay + bob,
                    _truncate(name, 14),
                    col,
                    w=315 * appear,
                    h=92 * appear,
                    active=not is_dim,
                    dimmed=is_dim,
                    crossed=(idx in crossed_idx),
                )
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + (195 if rows <= 2 else 215), _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 3: single_slot_core (Chip/Node with 1 active slot + waiting chips)
    # ------------------------------------------------------------------
    elif tpl == "single_slot_core":
        pop = ease_out_back(min(1.0, lt / 0.25))
        draw_cpu_chip(
            canvas,
            cx,
            cy - 60,
            size=220 * pop,
            sublabel=_truncate(props.get("sublabel", "1 ACTIVE SLOT"), 16),
            active_task=_truncate(props.get("active_task", "Task 1"), 14),
            active_color=_resolve_color(props.get("active_color"), "#0D9488"),
            overloaded=bool(props.get("overloaded", False)),
        )
        waiting = props.get("waiting", ["Task 2", "Task 3"])[:2]
        xs = [cx - 220, cx + 220] if len(waiting) == 2 else [cx]
        for idx, raw in enumerate(waiting):
            lbl = raw["label"] if isinstance(raw, dict) else str(raw)
            col = _resolve_color(raw.get("color") if isinstance(raw, dict) else None, CYCLE_COLORS[(idx + 1) % len(CYCLE_COLORS)])
            draw_app_chip(canvas, xs[idx], cy + 160, _truncate(lbl, 13), col, w=270, h=84, dimmed=True, crossed=bool(props.get("crossed_waiting", True)))
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 235, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 4: juggle_orbit (4 orbiting chips above stickman)
    # ------------------------------------------------------------------
    elif tpl == "juggle_orbit":
        items = props.get("items", ["Task A", "Task B", "Task C", "Task D"])[:4]
        for idx, raw in enumerate(items):
            lbl = raw["label"] if isinstance(raw, dict) else str(raw)
            col = _resolve_color(raw.get("color") if isinstance(raw, dict) else None, CYCLE_COLORS[idx % len(CYCLE_COLORS)])
            ang = t * 3.6 + idx * (2 * math.pi / max(1, len(items)))
            ox = cx + math.cos(ang) * 265
            oy = (cy + 5) + math.sin(ang) * 140
            draw_app_chip(canvas, ox, oy, _truncate(lbl, 13), col, w=235, h=80, active=(idx == int(t * 4.5) % len(items)))
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 225, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 5: timeline_slices (Scrolling scheduler / pipeline slices)
    # ------------------------------------------------------------------
    elif tpl == "timeline_slices":
        items = props.get("items", ["Task A", "Task B", "Task C"])[:4]
        parsed = [
            (
                _truncate(r["label"] if isinstance(r, dict) else str(r), 13),
                _resolve_color(r.get("color") if isinstance(r, dict) else None, CYCLE_COLORS[i % len(CYCLE_COLORS)]),
            )
            for i, r in enumerate(items)
        ]
        speed = float(props.get("speed", 3.5))
        active_idx = int(lt * speed) % len(parsed)
        slice_lbl = _truncate(props.get("slice_label", "10ms"), 6)

        draw_cpu_chip(
            canvas,
            cx,
            cy - 95,
            size=200,
            sublabel=_truncate(props.get("core_sublabel", "ACTIVE SLICE"), 16),
            active_task=parsed[active_idx][0],
            active_color=parsed[active_idx][1],
        )

        bar_w = 810 if fmt == "short" else 850
        bar_h = 86
        bx0 = cx - bar_w / 2
        by0 = cy + 100
        canvas.sketch_card((bx0, by0, bx0 + bar_w, by0 + bar_h), radius=18)

        n_slices = 9
        sw = (bar_w - 20) / n_slices
        for i in range(n_slices):
            lbl, col = parsed[(active_idx + (i - 4)) % len(parsed)]
            sx0 = bx0 + 10 + i * sw + 3
            sx1 = sx0 + sw - 6
            is_head = i == 4
            canvas.draw.rounded_rectangle(
                (sx0 * canvas.ss, (by0 + 12) * canvas.ss, sx1 * canvas.ss, (by0 + bar_h - 12) * canvas.ss),
                radius=9 * canvas.ss,
                fill=hex_to_rgba(col, 255 if is_head else 185),
                outline=hex_to_rgba(canvas.pal["ink"]) if is_head else None,
                width=int(3.5 * canvas.ss) if is_head else 0,
            )
            canvas.text_centered((sx0 + sx1) / 2, by0 + bar_h / 2, slice_lbl, font_key="semibold", size=17, color="#FFFFFF")

        px = bx0 + 10 + 4.5 * sw
        canvas.sketch_arrow((px, by0 - 40), (px, by0 - 8), color=canvas.pal["accent_red"], width=5, head_size=14, seed=31)
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, by0 + bar_h + 38, _truncate(props["footnote"], 56))

    # ------------------------------------------------------------------
    # TEMPLATE 6: flow_pipeline (3-node animated data packet flow A -> B -> C)
    # ------------------------------------------------------------------
    elif tpl == "flow_pipeline":
        nodes = props.get("nodes", ["Client", "Server", "Database"])[:3]
        sub_nodes = props.get("sub_nodes", ["Request", "Process", "Response"])
        while len(nodes) < 3:
            nodes.append("Output")
        xs = [cx - 280, cx, cx + 280]
        ny = cy - 45
        # Animated arrows + moving packet dot
        for i in range(2):
            x_a = xs[i] + 108
            x_b = xs[i + 1] - 108
            canvas.sketch_arrow((x_a, ny), (x_b, ny), color=canvas.pal["ink"], width=4.5, head_size=13, seed=60 + i)
            prog = (t * 1.4 + i * 0.5) % 1.0
            px = lerp(x_a + 6, x_b - 12, prog)
            pr = 11 * canvas.ss
            canvas.draw.ellipse((px * canvas.ss - pr, ny * canvas.ss - pr, px * canvas.ss + pr, ny * canvas.ss + pr), fill=hex_to_rgba(accent_color))

        for i, raw in enumerate(nodes):
            lbl = raw["label"] if isinstance(raw, dict) else str(raw)
            col = _resolve_color(raw.get("color") if isinstance(raw, dict) else None, CYCLE_COLORS[i % len(CYCLE_COLORS)])
            is_mid = i == 1
            nw = 220 if is_mid else 205
            nh = 148 if is_mid else 128
            pulse = (1.0 + 0.03 * math.sin(t * 7.0)) if is_mid else 1.0
            canvas.sketch_card(
                (xs[i] - nw * pulse / 2, ny - nh * pulse / 2, xs[i] + nw * pulse / 2, ny + nh * pulse / 2),
                radius=18,
                fill="#FFFFFF",
                outline=col if is_mid else canvas.pal["ink"],
                outline_width=4.0 if is_mid else 3.2,
            )
            # Top color indicator bar
            canvas.draw.rounded_rectangle(
                ((xs[i] - nw * 0.36) * canvas.ss, (ny - nh * 0.36) * canvas.ss, (xs[i] + nw * 0.36) * canvas.ss, (ny - nh * 0.36 + 10) * canvas.ss),
                radius=5 * canvas.ss,
                fill=hex_to_rgba(col),
            )
            canvas.text_centered(xs[i], ny - 2, _truncate(lbl, 13), font_key="bold", size=24, color=canvas.pal["ink"])
            if i < len(sub_nodes) and sub_nodes[i]:
                canvas.text_centered(xs[i], ny + 34, _truncate(str(sub_nodes[i]), 16), font_key="medium", size=18, color=canvas.pal["ink_soft"])

        # Optional bottom detail strip
        if props.get("detail_card"):
            dy = cy + 125
            canvas.sketch_card((cx - 380, dy - 38, cx + 380, dy + 38), radius=14, fill=canvas.pal["card_tint"], outline=canvas.pal["divider"], outline_width=2.5, shadow_offset=(0, 0))
            canvas.text_centered(cx, dy, _truncate(props["detail_card"], 52), font_key="semibold", size=24, color=canvas.pal["ink"])
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 205, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 7: vs_scoreboard (Side-by-side A vs B comparison cards)
    # ------------------------------------------------------------------
    elif tpl == "vs_scoreboard":
        left = props.get("left", {"title": "Option A", "color": "teal", "points": ["Fast", "Small", "Volatile"]})
        right = props.get("right", {"title": "Option B", "color": "blue", "points": ["Slower", "Huge", "Permanent"]})
        cw, ch = 370, 310
        for idx, (side, sx) in enumerate(((left, cx - 205), (right, cx + 205))):
            col = _resolve_color(side.get("color"), "#0D9488" if idx == 0 else "#2563EB")
            appear = ease_out_back(min(1.0, max(0.0, (lt - idx * 0.14) / 0.3)))
            if appear > 0.08:
                hw, hh = (cw * appear) / 2, (ch * appear) / 2
                canvas.sketch_card((sx - hw, cy - hh, sx + hw, cy + hh), radius=20, outline=col, outline_width=3.8)
                if appear > 0.65:
                    canvas.draw.rounded_rectangle(
                        ((sx - hw + 18) * canvas.ss, (cy - hh + 18) * canvas.ss, (sx + hw - 18) * canvas.ss, (cy - hh + 72) * canvas.ss),
                        radius=12 * canvas.ss,
                        fill=hex_to_rgba(col),
                    )
                    canvas.text_centered(sx, cy - hh + 45, _truncate(side.get("title", ""), 16), font_key="bold", size=26, color="#FFFFFF")
                    pts = side.get("points", [])[:4]
                    for pi, pt_txt in enumerate(pts):
                        py = cy - hh + 114 + pi * 52
                        canvas.text_centered(sx, py, _truncate(str(pt_txt), 22), font_key="semibold", size=23, color=canvas.pal["ink"])
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 200, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 8: meter_gauge (Animated horizontal comparison / latency bars)
    # ------------------------------------------------------------------
    elif tpl == "meter_gauge":
        bars = props.get(
            "bars",
            [
                {"label": "L1 Cache", "value": 0.18, "tag": "1 ns", "color": "teal"},
                {"label": "RAM", "value": 0.52, "tag": "100 ns", "color": "blue"},
                {"label": "SSD", "value": 0.94, "tag": "100,000 ns", "color": "red"},
            ],
        )[:4]
        card_w = 800
        card_h = 74 * len(bars) + 54
        bx0 = cx - card_w / 2
        by0 = cy - card_h / 2
        canvas.sketch_card((bx0, by0, bx0 + card_w, by0 + card_h), radius=20)
        for idx, b in enumerate(bars):
            ry = by0 + 44 + idx * 74
            lbl = _truncate(b.get("label", f"Item {idx+1}"), 12)
            tag = _truncate(b.get("tag", ""), 12)
            col = _resolve_color(b.get("color"), CYCLE_COLORS[idx % len(CYCLE_COLORS)])
            val = max(0.08, min(1.0, float(b.get("value", 0.5))))
            anim = ease_out_cubic(min(1.0, max(0.0, (lt - idx * 0.16) / 0.45)))

            canvas.text_centered(bx0 + 108, ry + 14, lbl, font_key="bold", size=23, color=canvas.pal["ink"])
            tx0 = bx0 + 215
            tw = card_w - 385
            canvas.draw.rounded_rectangle(
                (tx0 * canvas.ss, ry * canvas.ss, (tx0 + tw) * canvas.ss, (ry + 30) * canvas.ss),
                radius=15 * canvas.ss,
                fill=hex_to_rgba(canvas.pal["card_tint"]),
            )
            fw = max(34.0, tw * val * anim)
            canvas.draw.rounded_rectangle(
                (tx0 * canvas.ss, ry * canvas.ss, (tx0 + fw) * canvas.ss, (ry + 30) * canvas.ss),
                radius=min(15.0, fw * 0.45) * canvas.ss,
                fill=hex_to_rgba(col),
            )
            canvas.text_centered(bx0 + card_w - 84, ry + 14, tag, font_key="semibold", size=21, color=col)
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, by0 + card_h + 38, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 9: binary_bits (Animated binary / register / logic gate visual)
    # ------------------------------------------------------------------
    elif tpl == "binary_bits":
        bits_str = str(props.get("bits", "01001001")).replace(" ", "")[:8]
        if not bits_str:
            bits_str = "01010101"
        flip_live = bool(props.get("animate_flip", True))
        n_bits = len(bits_str)
        box_w = min(84, (780 - (n_bits - 1) * 10) / n_bits)
        total_w = n_bits * box_w + (n_bits - 1) * 10
        x0 = cx - total_w / 2
        y_bits = cy - 70

        for i, ch in enumerate(bits_str):
            if flip_live and i == int(t * 3.2) % n_bits:
                bit = "0" if ch == "1" else "1"
                is_hi = True
            else:
                bit = ch
                is_hi = bit == "1"
            bx = x0 + i * (box_w + 10)
            fill = canvas.pal["accent_primary"] if is_hi else "#FFFFFF"
            txt_c = "#FFFFFF" if is_hi else canvas.pal["ink"]
            canvas.sketch_card((bx, y_bits - 46, bx + box_w, y_bits + 46), radius=14, fill=fill, outline=canvas.pal["ink"], outline_width=3.2, shadow_offset=(4, 5))
            canvas.text_centered(bx + box_w / 2, y_bits, bit, font_key="extrabold", size=40, color=txt_c)

        # Output / equation card underneath
        eq_left = _truncate(props.get("equation", "INPUT  →  LOGIC  →  OUTPUT"), 42)
        eq_val = _truncate(props.get("result", ""), 34)
        canvas.sketch_card((cx - 380, cy + 32, cx + 380, cy + 168), radius=18)
        canvas.text_centered(cx, cy + 74, eq_left, font_key="semibold", size=25, color=canvas.pal["ink_soft"])
        if eq_val:
            canvas.text_centered(cx, cy + 126, eq_val, font_key="extrabold", size=34, color=accent_color)
        if props.get("footnote"):
            draw_caption_footnote(canvas, cx, cy + 215, _truncate(props["footnote"], 54))

    # ------------------------------------------------------------------
    # TEMPLATE 10: stack_cascade (Overload / Stack / Queue cascade + danger meter)
    # ------------------------------------------------------------------
    elif tpl == "stack_cascade":
        shake_x = math.sin(t * 46.0) * 4.5 if props.get("shake", True) else 0.0
        shake_y = math.cos(t * 51.0) * 2.5 if props.get("shake", True) else 0.0
        cards = props.get("cards", ["Frame #1", "Frame #2", "Frame #3", "Frame #4", "Frame #5", "Overflow!"])[:6]
        for idx, lbl in enumerate(cards):
            drop = ease_out_cubic(min(1.0, max(0.0, (lt - idx * 0.08) / 0.24)))
            tx = cx - 175 + (idx % 2) * 320 + math.sin(idx * 2.1) * 30 + shake_x * 0.6
            ty = lerp(cy - 250, cy - 155 + idx * 52, drop) + shake_y * 0.6
            if drop > 0.02:
                canvas.sketch_card((tx - 165, ty - 30, tx + 165, ty + 30), radius=14, outline=accent_color, outline_width=3.2, shadow_offset=(5, 6))
                r_out, r_in = 9 * canvas.ss, 3.5 * canvas.ss
                dx = tx - 134
                canvas.draw.ellipse((dx * canvas.ss - r_out, ty * canvas.ss - r_out, dx * canvas.ss + r_out, ty * canvas.ss + r_out), fill=hex_to_rgba(accent_color))
                canvas.draw.ellipse((dx * canvas.ss - r_in, ty * canvas.ss - r_in, dx * canvas.ss + r_in, ty * canvas.ss + r_in), fill=hex_to_rgba("#FFFFFF"))
                canvas.text_centered(tx + 12, ty, _truncate(str(lbl), 20), font_key="semibold", size=22, color=canvas.pal["ink"])

        my = cy + 172
        bar_w = 780
        bx0 = cx - bar_w / 2
        meter_col = _resolve_color(props.get("meter_color"), canvas.pal["accent_red"])
        canvas.sketch_card((bx0, my, bx0 + bar_w, my + 60), radius=14, fill="#FFF5F5", outline=meter_col, outline_width=3.5)
        canvas.draw.rounded_rectangle(
            ((bx0 + 8) * canvas.ss, (my + 8) * canvas.ss, (bx0 + bar_w - 16) * canvas.ss, (my + 52) * canvas.ss),
            radius=9 * canvas.ss,
            fill=hex_to_rgba(meter_col),
        )
        canvas.text_centered(cx, my + 30, _truncate(props.get("meter_label", "99% OVERLOADED"), 42), font_key="bold", size=22, color="#FFFFFF")

    # ------------------------------------------------------------------
    # TEMPLATE 11: compare_split (Top choppy/raw vs Bottom clean/result)
    # ------------------------------------------------------------------
    elif tpl == "compare_split":
        bar_w = 790
        bx0 = cx - bar_w / 2
        draw_caption_footnote(canvas, cx, cy - 185, _truncate(props.get("top_label", "Under the hood:"), 48))
        y1 = cy - 150
        canvas.sketch_card((bx0, y1, bx0 + bar_w, y1 + 84), radius=16)
        n_seg = 16
        sw = (bar_w - 20) / n_seg
        for i in range(n_seg):
            col = CYCLE_COLORS[(i + int(t * 10)) % 3]
            sx = bx0 + 10 + i * sw
            canvas.draw.rounded_rectangle(
                ((sx + 2) * canvas.ss, (y1 + 13) * canvas.ss, (sx + sw - 2) * canvas.ss, (y1 + 71) * canvas.ss),
                radius=5 * canvas.ss,
                fill=hex_to_rgba(col),
            )
        canvas.sketch_arrow((cx, y1 + 98), (cx, y1 + 150), color=canvas.pal["ink"], width=5, head_size=14, seed=55)
        draw_caption_footnote(canvas, cx, cy + 28, _truncate(props.get("bottom_label", "What you experience:"), 48), color=canvas.pal["accent_teal"])
        y2 = cy + 58
        rows = props.get("rows", ["Layer 1", "Layer 2", "Layer 3"])[:3]
        canvas.sketch_card((bx0, y2, bx0 + bar_w, y2 + 184), radius=18)
        for row_i, raw in enumerate(rows):
            lbl = raw["label"] if isinstance(raw, dict) else str(raw)
            col = _resolve_color(raw.get("color") if isinstance(raw, dict) else None, CYCLE_COLORS[row_i % len(CYCLE_COLORS)])
            ry = y2 + 30 + row_i * 54
            canvas.text_centered(bx0 + 102, ry + 13, _truncate(lbl, 11), font_key="bold", size=23, color=canvas.pal["ink"])
            tx0 = bx0 + 205
            tw = bar_w - 235
            canvas.draw.rounded_rectangle((tx0 * canvas.ss, ry * canvas.ss, (tx0 + tw) * canvas.ss, (ry + 25) * canvas.ss), radius=12 * canvas.ss, fill=hex_to_rgba(canvas.pal["card_tint"]))
            fw = max(40.0, tw * (0.48 + 0.44 * math.sin(t * 2.2 + row_i) ** 2))
            canvas.draw.rounded_rectangle((tx0 * canvas.ss, ry * canvas.ss, (tx0 + fw) * canvas.ss, (ry + 25) * canvas.ss), radius=12 * canvas.ss, fill=hex_to_rgba(col))

    # ------------------------------------------------------------------
    # TEMPLATE 12: takeaway_summary (Clean closing punchline + chain)
    # ------------------------------------------------------------------
    else:
        pop = ease_out_back(min(1.0, lt / 0.34))
        cw, ch = 790 * pop, 285 * pop
        if cw > 40:
            canvas.sketch_card((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), radius=22)
            if pop > 0.65:
                chain = _truncate(props.get("chain", "Input  →  Mechanism  →  Result"), 46)
                punch = _truncate(props.get("punchline", "Simple Once You See It."), 28)
                cta = _truncate(props.get("cta", "Follow for more computer science explained simply"), 52)
                psize = 50 if len(punch) <= 20 else 40
                canvas.text_centered(cx, cy - 64, chain, font_key="semibold", size=26, color=canvas.pal["ink_soft"])
                canvas.text_centered(cx, cy + 6, punch, font_key="extrabold", size=psize, color=canvas.pal["ink"])
                draw_caption_footnote(canvas, cx, cy + 84, cta, color=canvas.pal["accent_primary"])

    # Slot 4: Fixed Stickman Presenter Zone
    shake_off = math.sin(t * 46.0) * 3.0 if (tpl == "stack_cascade" and props.get("shake", True)) else 0.0
    draw_stickman(
        canvas,
        m.stick_cx + shake_off,
        m.stick_hip_y,
        scale=m.stick_scale,
        pose=pose,
        emotion=emotion,
        t=t,
        mouth_open=mouth,
        accent_tie=True,
        sweat=sweat,
        speed_lines=speed_lines,
    )

    # Slot 5: Spoken-only single-phrase paper-native captions
    canvas.draw_kinetic_captions(beat, t, center_x=m.cap_cx, bottom_y=m.cap_bottom_y, max_width=m.cap_max_w, font_size=m.cap_size)
