"""Hand-drawn sketchy visual primitives, Geist typography, and paper-native captions.

All coordinates are specified in logical canvas space (1080x1920 for short,
1920x1080 for long) and automatically scaled by the supersample factor `ss`
for razor-sharp antialiased ink rendering.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_to_rgba(h: str, alpha: int = 255) -> tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(h)
    return (r, g, b, alpha)


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return max(0.0, 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2))


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


@lru_cache(maxsize=128)
def get_geist_font(font_path: str, size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(font_path, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


@lru_cache(maxsize=8)
def _cached_paper_bg(width: int, height: int, ss: int, bg_hex: str, grid_hex: str, dot_spacing: int = 44) -> Image.Image:
    img = Image.new("RGBA", (width * ss, height * ss), hex_to_rgba(bg_hex))
    draw = ImageDraw.Draw(img, "RGBA")
    dot_col = hex_to_rgba(grid_hex, 200)
    r = max(1, int(1.6 * ss))
    step = dot_spacing * ss
    for y in range(step // 2, height * ss, step):
        for x in range(step // 2, width * ss, step):
            draw.ellipse((x - r, y - r, x + r, y + r), fill=dot_col)
    return img


class SketchCanvas:
    """High-DPI hand-drawn canvas wrapper around PIL ImageDraw with Geist typography."""

    def __init__(
        self,
        width: int,
        height: int,
        style: dict[str, Any],
        ss: int = 2,
        boil_step: int = 0,
    ) -> None:
        self.w = width
        self.h = height
        self.ss = ss
        self.style = style
        self.pal = style["palette"]
        self.boil = boil_step

        fp = Path(style.get("font_path", "brand/fonts/Geist-Variable.ttf"))
        if not fp.is_absolute():
            fp = ROOT / fp
        self.font_path = str(fp)
        self.weights = style.get(
            "font_weights",
            {"regular": 400, "medium": 500, "semibold": 600, "bold": 700, "extrabold": 800},
        )

        self.img = Image.new("RGBA", (width * ss, height * ss), hex_to_rgba(self.pal["bg"]))
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def S(self, v: float) -> float:
        return v * self.ss

    def font(self, weight_key: str = "bold", size: int = 44) -> ImageFont.FreeTypeFont:
        # Map legacy font keys gracefully onto Geist weights
        legacy_map = {"display": "bold", "hand": "bold", "body": "medium", "mono": "semibold"}
        wk = legacy_map.get(weight_key, weight_key)
        wval = int(self.weights.get(wk, 700))
        return get_geist_font(self.font_path, int(size * self.ss), wval)

    def draw_paper_background(self, dot_spacing: int = 44) -> None:
        base = _cached_paper_bg(self.w, self.h, self.ss, self.pal["bg"], self.pal["grid"], dot_spacing)
        self.img = base.copy()
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def _rng(self, seed_key: int) -> random.Random:
        return random.Random((seed_key * 73856093) ^ (self.boil * 19349663))

    def sketch_line(
        self,
        p1: tuple[float, float],
        p2: tuple[float, float],
        color: str | tuple[int, ...] = "#181B22",
        width: float = 6.0,
        wobble: float = 1.4,
        seed: int = 1,
        passes: int = 1,
    ) -> None:
        col = hex_to_rgba(color) if isinstance(color, str) else color
        x1, y1 = p1
        x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        segs = max(2, min(14, int(dist / 28)))
        rng = self._rng(seed)

        for p in range(passes):
            pts = []
            for i in range(segs + 1):
                t = i / segs
                x = lerp(x1, x2, t)
                y = lerp(y1, y2, t)
                if 0 < i < segs:
                    x += rng.uniform(-wobble, wobble)
                    y += rng.uniform(-wobble, wobble)
                else:
                    x += rng.uniform(-wobble * 0.3, wobble * 0.3)
                    y += rng.uniform(-wobble * 0.3, wobble * 0.3)
                pts.append((x * self.ss, y * self.ss))
            w = max(1, int(width * self.ss * (1.0 if p == 0 else 0.72)))
            self.draw.line(pts, fill=col, width=w, joint="curve")
            rad = w * 0.48
            for ex, ey in (pts[0], pts[-1]):
                self.draw.ellipse((ex - rad, ey - rad, ex + rad, ey + rad), fill=col)

    def sketch_curve(
        self,
        pts_in: list[tuple[float, float]],
        color: str | tuple[int, ...] = "#181B22",
        width: float = 6.0,
        wobble: float = 1.2,
        seed: int = 2,
    ) -> None:
        if len(pts_in) < 2:
            return
        col = hex_to_rgba(color) if isinstance(color, str) else color
        rng = self._rng(seed)
        pts = [
            ((x + rng.uniform(-wobble, wobble)) * self.ss, (y + rng.uniform(-wobble, wobble)) * self.ss)
            for x, y in pts_in
        ]
        w = max(1, int(width * self.ss))
        self.draw.line(pts, fill=col, width=w, joint="curve")
        rad = w * 0.48
        for ex, ey in (pts[0], pts[-1]):
            self.draw.ellipse((ex - rad, ey - rad, ex + rad, ey + rad), fill=col)

    def sketch_circle(
        self,
        cx: float,
        cy: float,
        radius: float,
        fill: str | tuple[int, ...] | None = None,
        outline: str | tuple[int, ...] | None = "#181B22",
        width: float = 6.0,
        wobble: float = 1.4,
        seed: int = 3,
    ) -> None:
        rng = self._rng(seed)
        steps = 28
        pts = []
        for i in range(steps + 1):
            ang = (2 * math.pi * i) / steps
            r = radius + rng.uniform(-wobble, wobble)
            pts.append(((cx + r * math.cos(ang)) * self.ss, (cy + r * math.sin(ang)) * self.ss))
        if fill is not None:
            fcol = hex_to_rgba(fill) if isinstance(fill, str) else fill
            self.draw.polygon(pts[:-1], fill=fcol)
        if outline is not None:
            ocol = hex_to_rgba(outline) if isinstance(outline, str) else outline
            self.draw.line(pts, fill=ocol, width=max(1, int(width * self.ss)), joint="curve")

    def sketch_card(
        self,
        box: tuple[float, float, float, float],
        radius: float = 20.0,
        fill: str = "#FFFFFF",
        outline: str = "#181B22",
        outline_width: float = 3.5,
        shadow_offset: tuple[float, float] = (6.0, 7.0),
        shadow_color: str | None = None,
    ) -> None:
        x0, y0, x1, y1 = box
        if x1 <= x0 + 1.0 or y1 <= y0 + 1.0:
            return
        r = radius * self.ss
        if shadow_offset != (0, 0):
            sx, sy = shadow_offset
            scol = hex_to_rgba(shadow_color or self.pal["card_shadow"], 220)
            self.draw.rounded_rectangle(
                ((x0 + sx) * self.ss, (y0 + sy) * self.ss, (x1 + sx) * self.ss, (y1 + sy) * self.ss),
                radius=r,
                fill=scol,
            )
        self.draw.rounded_rectangle(
            (x0 * self.ss, y0 * self.ss, x1 * self.ss, y1 * self.ss),
            radius=r,
            fill=hex_to_rgba(fill) if isinstance(fill, str) else fill,
            outline=hex_to_rgba(outline) if isinstance(outline, str) else outline,
            width=max(1, int(outline_width * self.ss)),
        )

    def sketch_arrow(
        self,
        p1: tuple[float, float],
        p2: tuple[float, float],
        color: str = "#181B22",
        width: float = 5.0,
        head_size: float = 16.0,
        seed: int = 11,
    ) -> None:
        self.sketch_line(p1, p2, color=color, width=width, wobble=1.0, seed=seed)
        ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        h1 = (p2[0] - head_size * math.cos(ang - 0.52), p2[1] - head_size * math.sin(ang - 0.52))
        h2 = (p2[0] - head_size * math.cos(ang + 0.52), p2[1] - head_size * math.sin(ang + 0.52))
        self.sketch_line(p2, h1, color=color, width=width, wobble=0.7, seed=seed + 1)
        self.sketch_line(p2, h2, color=color, width=width, wobble=0.7, seed=seed + 2)

    def text_centered(
        self,
        cx: float,
        cy: float,
        text: str,
        font_key: str = "bold",
        size: int = 44,
        color: str = "#181B22",
        tracking: float = 0.0,
    ) -> None:
        f = self.font(font_key, size)
        col = hex_to_rgba(color) if isinstance(color, str) else color
        if tracking <= 0.0:
            bbox = self.draw.textbbox((0, 0), text, font=f)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            self.draw.text((cx * self.ss - tw / 2, cy * self.ss - th / 2 - bbox[1]), text, font=f, fill=col)
            return

        # Tracked uppercase/kicker rendering
        chars = list(text)
        widths = [self.draw.textlength(ch, font=f) for ch in chars]
        gap = tracking * self.ss
        total_w = sum(widths) + gap * max(0, len(chars) - 1)
        bbox = self.draw.textbbox((0, 0), text, font=f)
        th = bbox[3] - bbox[1]
        x = cx * self.ss - total_w / 2
        y = cy * self.ss - th / 2 - bbox[1]
        for ch, cw in zip(chars, widths):
            self.draw.text((x, y), ch, font=f, fill=col)
            x += cw + gap

    def draw_kinetic_captions(
        self,
        beat: dict[str, Any],
        t: float,
        center_x: float,
        bottom_y: float,
        max_width: float,
        font_size: int = 48,
    ) -> None:
        """Render crisp single-phrase paper-native captions strictly while spoken.

        Splits each beat into short 3-5 word phrases (breaking cleanly at
        punctuation and max_width) and shows ONLY the single phrase currently
        being spoken — nothing during silences, lead-in, or slide transitions.
        """
        # Hide completely outside this beat's actual spoken window
        if t < beat["start"] or t >= beat["end"]:
            return

        words = beat.get("words", [])
        if not words:
            return

        highlight_set = {w.lower().strip(".,!?—\"'") for w in beat.get("highlight_words", [])}
        f = self.font("bold", font_size)
        space_w = self.draw.textlength(" ", font=f) / self.ss

        # Group words into punchy single-line spoken phrases (max 4 words or max_width,
        # breaking naturally after punctuation like commas, periods, dashes)
        chunks: list[list[dict[str, Any]]] = []
        cur: list[dict[str, Any]] = []
        cur_w = 0.0
        for wd in words:
            ww = self.draw.textlength(wd["word"], font=f) / self.ss
            add_w = ww if not cur else space_w + ww
            if cur and (cur_w + add_w > max_width * 0.92 or len(cur) >= 4):
                chunks.append(cur)
                cur = [wd]
                cur_w = ww
            else:
                cur.append(wd)
                cur_w += add_w
            # Natural phrase break after sentence/clause punctuation
            if cur and wd["word"].endswith((".", "!", "?", ",", "—", ":")):
                chunks.append(cur)
                cur = []
                cur_w = 0.0
        if cur:
            chunks.append(cur)

        # Merge orphan 1-word trailing chunk if it still fits cleanly on one line
        merged: list[list[dict[str, Any]]] = []
        for ch in chunks:
            if merged and len(ch) == 1 and len(merged[-1]) <= 4:
                cand = merged[-1] + ch
                cand_w = sum(self.draw.textlength(w["word"], font=f) / self.ss for w in cand) + space_w * (len(cand) - 1)
                if cand_w <= max_width * 0.94 and not merged[-1][-1]["word"].endswith((".", "!", "?")):
                    merged[-1] = cand
                    continue
            merged.append(ch)
        chunks = merged

        # Pick ONLY the single phrase chunk currently being spoken
        active_chunk: list[dict[str, Any]] | None = None
        for ch in chunks:
            if ch[0]["start"] <= t < ch[-1]["end"]:
                active_chunk = ch
                break
        if active_chunk is None:
            return

        # Render that single phrase on a locked horizontal baseline (zero vertical jump)
        lw = sum(self.draw.textlength(w["word"], font=f) / self.ss for w in active_chunk) + space_w * (len(active_chunk) - 1)
        x = center_x - lw / 2
        y = bottom_y - font_size * 1.35

        for wd in active_chunk:
            txt = wd["word"]
            ww = self.draw.textlength(txt, font=f) / self.ss
            is_active = wd["start"] <= t < wd["end"]
            is_past = t >= wd["end"]
            clean = txt.lower().strip(".,!?—\"'")
            is_key = clean in highlight_set

            if is_active:
                pill_col = self.pal["accent_red"] if is_key else self.pal["highlight_yellow"]
                txt_col = "#FFFFFF" if is_key else self.pal["ink"]
                self.draw.rounded_rectangle(
                    (
                        (x - 11) * self.ss,
                        (y - 3) * self.ss,
                        (x + ww + 11) * self.ss,
                        (y + font_size * 1.18) * self.ss,
                    ),
                    radius=12 * self.ss,
                    fill=hex_to_rgba(pill_col, 245),
                )
                self.draw.text((x * self.ss, y * self.ss), txt, font=f, fill=hex_to_rgba(txt_col))
            else:
                if is_key and is_past:
                    col = self.pal["accent_red"]
                elif is_past:
                    col = self.pal["ink"]
                else:
                    col = self.pal["ink_muted"]
                self.draw.text((x * self.ss, y * self.ss), txt, font=f, fill=hex_to_rgba(col))
            x += ww + space_w

    def finalize_rgb(self) -> Image.Image:
        rgb = self.img.convert("RGB")
        if self.ss > 1:
            return rgb.resize((self.w, self.h), Image.Resampling.BILINEAR)
        return rgb
