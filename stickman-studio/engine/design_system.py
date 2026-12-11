"""Unified Swiss-Editorial + Stickman Design System.

Enforces ONE consistent visual grammar across every scene and every episode:
  Slot 1: Video Title Bar (actual video title + subtle accent dot + thin divider)
  Slot 2: Scene Header (numbered uppercase Geist kicker + bold Geist headline,
          with optional single-color accent word — zero mismatched pills/boxes)
  Slot 3: Stage Diagram Components (consistent white surface cards, app chips,
          CPU chip, scheduler timeline, comparison bars)
  Slot 4: Fixed Stickman Presenter Zone
  Slot 5: Paper-Native Kinetic Captions (no dark box)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from primitives import SketchCanvas, hex_to_rgba


@dataclass(frozen=True)
class LayoutMetrics:
    title_y: float
    divider_y: float
    kicker_y: float
    headline_y: float
    stage_cx: float
    stage_cy: float
    stage_w: float
    stick_cx: float
    stick_hip_y: float
    stick_scale: float
    cap_cx: float
    cap_bottom_y: float
    cap_max_w: float
    cap_size: int


def get_layout(canvas: SketchCanvas, fmt: str) -> LayoutMetrics:
    if fmt == "short":
        return LayoutMetrics(
            title_y=108.0,
            divider_y=152.0,
            kicker_y=218.0,
            headline_y=276.0,
            stage_cx=canvas.w * 0.5,
            stage_cy=665.0,
            stage_w=860.0,
            stick_cx=canvas.w * 0.5,
            stick_hip_y=1265.0,
            stick_scale=54.0,
            cap_cx=canvas.w * 0.5,
            cap_bottom_y=1675.0,
            cap_max_w=860.0,
            cap_size=48,
        )
    return LayoutMetrics(
        title_y=56.0,
        divider_y=94.0,
        kicker_y=152.0,
        headline_y=206.0,
        stage_cx=canvas.w * 0.64,
        stage_cy=535.0,
        stage_w=920.0,
        stick_cx=canvas.w * 0.21,
        stick_hip_y=640.0,
        stick_scale=56.0,
        cap_cx=canvas.w * 0.5,
        cap_bottom_y=1010.0,
        cap_max_w=1340.0,
        cap_size=44,
    )


def draw_title_bar(canvas: SketchCanvas, title: str, fmt: str) -> LayoutMetrics:
    """Slot 1: Clean, consistent video title header (replaces episode badge)."""
    m = get_layout(canvas, fmt)
    f = canvas.font("semibold", 28 if fmt == "short" else 26)
    tw = canvas.draw.textlength(title, font=f) / canvas.ss

    cx = canvas.w * 0.5 if fmt == "short" else 90.0 + tw / 2 + 22
    # Crisp coral live indicator dot next to video title
    dot_x = cx - tw / 2 - 20
    dot_r = 6.5 * canvas.ss
    canvas.draw.ellipse(
        (dot_x * canvas.ss - dot_r, m.title_y * canvas.ss - dot_r, dot_x * canvas.ss + dot_r, m.title_y * canvas.ss + dot_r),
        fill=hex_to_rgba(canvas.pal["accent_red"]),
    )
    canvas.text_centered(cx + 4, m.title_y, title, font_key="semibold", size=28 if fmt == "short" else 26, color=canvas.pal["ink"])

    # Clean hairline rule across safe width
    margin = 76.0 if fmt == "short" else 90.0
    canvas.draw.line(
        (margin * canvas.ss, m.divider_y * canvas.ss, (canvas.w - margin) * canvas.ss, m.divider_y * canvas.ss),
        fill=hex_to_rgba(canvas.pal["divider"]),
        width=max(1, int(2 * canvas.ss)),
    )
    return m


def draw_scene_header(
    canvas: SketchCanvas,
    metrics: LayoutMetrics,
    kicker: str,
    headline: str,
    accent_phrase: str | None = None,
    accent_color: str | None = None,
    fmt: str = "short",
) -> None:
    """Slot 2: Identical typographic header across EVERY scene (zero random pills/boxes)."""
    hx = metrics.stage_cx if fmt == "long" else canvas.w * 0.5
    kcol = accent_color if (accent_color and accent_color == canvas.pal["accent_red"]) else canvas.pal["ink_soft"]
    canvas.text_centered(hx, metrics.kicker_y, kicker.upper(), font_key="semibold", size=21, color=kcol, tracking=3.2)

    hsize = 50 if fmt == "short" else 46
    f = canvas.font("extrabold", hsize)

    if not accent_phrase or accent_phrase not in headline:
        canvas.text_centered(hx, metrics.headline_y, headline, font_key="extrabold", size=hsize, color=canvas.pal["ink"])
        return

    # Render headline with clean inline accent color on the chosen phrase
    before, after = headline.split(accent_phrase, 1)
    parts = [
        (before, canvas.pal["ink"]),
        (accent_phrase, accent_color or canvas.pal["accent_primary"]),
        (after, canvas.pal["ink"]),
    ]
    total_w = sum(canvas.draw.textlength(p, font=f) for p, _ in parts)
    bbox = canvas.draw.textbbox((0, 0), headline, font=f)
    th = bbox[3] - bbox[1]
    x = hx * canvas.ss - total_w / 2
    y = metrics.headline_y * canvas.ss - th / 2 - bbox[1]
    for txt, col in parts:
        if txt:
            canvas.draw.text((x, y), txt, font=f, fill=hex_to_rgba(col))
            x += canvas.draw.textlength(txt, font=f)


def draw_app_chip(
    canvas: SketchCanvas,
    cx: float,
    cy: float,
    name: str,
    color: str,
    w: float = 250,
    h: float = 88,
    active: bool = False,
    dimmed: bool = False,
    crossed: bool = False,
) -> None:
    """Consistent tactile app/node chip with clean vector dot icon (zero broken Unicode)."""
    x0, y0 = cx - w / 2, cy - h / 2
    x1, y1 = cx + w / 2, cy + h / 2
    fill = color if active else (canvas.pal["card_tint"] if dimmed else "#FFFFFF")
    outline = canvas.pal["ink"] if not dimmed else "#B8B2A6"
    txt_col = "#FFFFFF" if active else (canvas.pal["ink_muted"] if dimmed else canvas.pal["ink"])

    canvas.sketch_card(
        (x0, y0, x1, y1),
        radius=18,
        fill=fill,
        outline=outline,
        outline_width=3.8 if active else 3.0,
        shadow_offset=(6, 7) if active else (4, 5),
    )

    # Clean geometric indicator circle on left
    dot_x = x0 + 38
    dot_fill = "#FFFFFF" if active else (color if not dimmed else "#C8C2B6")
    r_outer = 14 * canvas.ss
    r_inner = 5.5 * canvas.ss
    canvas.draw.ellipse(
        (dot_x * canvas.ss - r_outer, cy * canvas.ss - r_outer, dot_x * canvas.ss + r_outer, cy * canvas.ss + r_outer),
        fill=hex_to_rgba(dot_fill),
    )
    if active:
        canvas.draw.ellipse(
            (dot_x * canvas.ss - r_inner, cy * canvas.ss - r_inner, dot_x * canvas.ss + r_inner, cy * canvas.ss + r_inner),
            fill=hex_to_rgba(color),
        )

    canvas.text_centered(cx + 16, cy, name, font_key="bold", size=26, color=txt_col)

    if crossed:
        canvas.sketch_line((x0 + 16, y0 + 16), (x1 - 16, y1 - 16), color=canvas.pal["accent_red"], width=5.5, seed=41)
        canvas.sketch_line((x1 - 16, y0 + 16), (x0 + 16, y1 - 16), color=canvas.pal["accent_red"], width=5.5, seed=42)


def draw_cpu_chip(
    canvas: SketchCanvas,
    cx: float,
    cy: float,
    size: float = 225,
    sublabel: str = "1 ACTIVE SLOT",
    active_task: str | None = None,
    active_color: str = "#0D9488",
    overloaded: bool = False,
) -> None:
    """Consistent vector CPU core diagram component."""
    half = size / 2
    ink = canvas.pal["ink"]
    pin_len = 24
    for i in range(-2, 3):
        off = i * (size * 0.17)
        canvas.sketch_line((cx + off, cy - half), (cx + off, cy - half - pin_len), color=ink, width=4.2, seed=200 + i)
        canvas.sketch_line((cx + off, cy + half), (cx + off, cy + half + pin_len), color=ink, width=4.2, seed=210 + i)
        canvas.sketch_line((cx - half, cy + off), (cx - half - pin_len, cy + off), color=ink, width=4.2, seed=220 + i)
        canvas.sketch_line((cx + half, cy + off), (cx + half + pin_len, cy + off), color=ink, width=4.2, seed=230 + i)

    canvas.sketch_card(
        (cx - half, cy - half, cx + half, cy + half),
        radius=22,
        fill="#FFF5F5" if overloaded else "#FFFFFF",
        outline=canvas.pal["accent_red"] if overloaded else ink,
        outline_width=4.2,
        shadow_offset=(8, 9),
    )
    canvas.text_centered(cx, cy - half + 34, "CPU CORE", font_key="semibold", size=19, color=canvas.pal["ink_soft"], tracking=2.0)

    if active_task:
        pw, ph = size * 0.72, 54
        canvas.draw.rounded_rectangle(
            ((cx - pw / 2) * canvas.ss, (cy - ph / 2 + 4) * canvas.ss, (cx + pw / 2) * canvas.ss, (cy + ph / 2 + 4) * canvas.ss),
            radius=14 * canvas.ss,
            fill=hex_to_rgba(active_color),
        )
        canvas.text_centered(cx, cy + 4, active_task, font_key="bold", size=27, color="#FFFFFF")
        canvas.text_centered(cx, cy + half - 28, sublabel, font_key="medium", size=18, color=canvas.pal["ink_soft"])
    else:
        canvas.text_centered(cx, cy + 8, sublabel, font_key="extrabold", size=32, color=canvas.pal["accent_red"] if overloaded else ink)


def draw_caption_footnote(canvas: SketchCanvas, cx: float, y: float, text: str, color: str | None = None) -> None:
    """Unified small diagram footnote label (replaces ad-hoc pills and random mono lines)."""
    canvas.text_centered(cx, y, text, font_key="semibold", size=22, color=color or canvas.pal["ink_soft"], tracking=1.0)
