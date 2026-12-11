"""Articulated, expressive hand-drawn Stickman character rig.

Supports reusable poses, natural breathing & eye blinking, audio-driven mouth
movement, emotions (neutral, smirk, shocked, stressed, excited, deadpan),
and animated comedic overlays (sweat drops, speed lines, lightbulb).
"""

from __future__ import annotations

import math
from typing import Any

from primitives import SketchCanvas, hex_to_rgba


# Joint offsets relative to hip (0, 0), normalized in units where head_radius = 1.0
# Coordinate system: +x right, +y down
POSES: dict[str, dict[str, tuple[float, float]]] = {
    "explain": {
        "shoulder": (0.0, -2.5),
        "head": (0.08, -3.7),
        "l_elbow": (-1.1, -1.7),
        "l_hand": (-1.9, -2.2),
        "r_elbow": (1.15, -1.8),
        "r_hand": (2.1, -2.4),
        "l_knee": (-0.65, 1.35),
        "l_foot": (-0.95, 2.7),
        "r_knee": (0.65, 1.35),
        "r_foot": (0.95, 2.7),
    },
    "point_up": {
        "shoulder": (-0.05, -2.55),
        "head": (-0.05, -3.75),
        "l_elbow": (-1.0, -1.4),
        "l_hand": (-0.85, -0.5),
        "r_elbow": (1.15, -3.1),
        "r_hand": (1.45, -4.65),
        "l_knee": (-0.6, 1.35),
        "l_foot": (-0.85, 2.7),
        "r_knee": (0.65, 1.35),
        "r_foot": (0.95, 2.7),
    },
    "point_right": {
        "shoulder": (0.15, -2.5),
        "head": (0.28, -3.7),
        "l_elbow": (-0.95, -1.45),
        "l_hand": (-0.75, -0.55),
        "r_elbow": (1.45, -2.45),
        "r_hand": (2.85, -2.55),
        "l_knee": (-0.7, 1.35),
        "l_foot": (-1.05, 2.7),
        "r_knee": (0.75, 1.35),
        "r_foot": (1.1, 2.7),
    },
    "smug": {
        "shoulder": (-0.12, -2.5),
        "head": (-0.18, -3.72),
        "l_elbow": (-1.2, -1.75),
        "l_hand": (-0.25, -1.5),
        "r_elbow": (1.15, -1.75),
        "r_hand": (0.25, -1.55),
        "l_knee": (-0.55, 1.35),
        "l_foot": (-0.75, 2.7),
        "r_knee": (0.65, 1.35),
        "r_foot": (0.95, 2.7),
    },
    "juggle": {
        "shoulder": (0.0, -2.45),
        "head": (0.0, -3.65),
        "l_elbow": (-1.35, -1.75),
        "l_hand": (-2.15, -2.65),
        "r_elbow": (1.35, -1.75),
        "r_hand": (2.15, -2.65),
        "l_knee": (-0.75, 1.3),
        "l_foot": (-1.1, 2.68),
        "r_knee": (0.75, 1.3),
        "r_foot": (1.1, 2.68),
    },
    "panic": {
        "shoulder": (0.0, -2.35),
        "head": (0.0, -3.55),
        "l_elbow": (-1.45, -2.85),
        "l_hand": (-1.05, -4.1),
        "r_elbow": (1.45, -2.85),
        "r_hand": (1.05, -4.1),
        "l_knee": (-0.95, 1.25),
        "l_foot": (-1.35, 2.65),
        "r_knee": (0.95, 1.25),
        "r_foot": (1.35, 2.65),
    },
    "sprint": {
        "shoulder": (0.65, -2.35),
        "head": (1.15, -3.45),
        "l_elbow": (-0.65, -1.75),
        "l_hand": (-1.55, -2.35),
        "r_elbow": (1.65, -1.85),
        "r_hand": (2.55, -2.65),
        "l_knee": (-1.15, 1.15),
        "l_foot": (-2.15, 2.15),
        "r_knee": (1.25, 1.05),
        "r_foot": (1.85, 2.55),
    },
    "shrug": {
        "shoulder": (0.0, -2.45),
        "head": (0.0, -3.62),
        "l_elbow": (-1.25, -1.75),
        "l_hand": (-2.15, -2.45),
        "r_elbow": (1.25, -1.75),
        "r_hand": (2.15, -2.45),
        "l_knee": (-0.65, 1.35),
        "l_foot": (-0.9, 2.7),
        "r_knee": (0.65, 1.35),
        "r_foot": (0.9, 2.7),
    },
    "facepalm": {
        "shoulder": (-0.1, -2.45),
        "head": (0.15, -3.6),
        "l_elbow": (-1.0, -1.45),
        "l_hand": (-0.8, -0.55),
        "r_elbow": (1.2, -2.4),
        "r_hand": (0.45, -3.55),
        "l_knee": (-0.6, 1.35),
        "l_foot": (-0.85, 2.7),
        "r_knee": (0.65, 1.35),
        "r_foot": (0.9, 2.7),
    },
}


def draw_stickman(
    canvas: SketchCanvas,
    cx: float,
    hip_y: float,
    scale: float = 46.0,
    pose: str = "explain",
    emotion: str = "neutral",
    t: float = 0.0,
    mouth_open: float = 0.0,
    facing: int = 1,
    accent_tie: bool = False,
    sweat: bool = False,
    speed_lines: bool = False,
    seed: int = 7,
) -> dict[str, tuple[float, float]]:
    """Draw stickman and return screen-space joint dictionary (for attaching props)."""
    p = POSES.get(pose, POSES["explain"])
    ink = canvas.pal["ink"]
    stroke = max(5.0, scale * 0.145)

    # Subtle alive motion (breathing + expressive hand bounce)
    breathe = math.sin(t * 3.4) * 0.07
    talk_bob = mouth_open * 0.08 * math.sin(t * 22.0)

    def pt(key: str, dx: float = 0.0, dy: float = 0.0) -> tuple[float, float]:
        ox, oy = p[key]
        return (cx + (ox + dx) * facing * scale, hip_y + (oy + dy) * scale)

    hip = (cx, hip_y)
    shoulder = pt("shoulder", 0.0, breathe)
    head = pt("head", 0.0, breathe + talk_bob)

    # Animated limb gestures based on pose
    lh_dx = lh_dy = rh_dx = rh_dy = 0.0
    if pose == "explain":
        lh_dy = math.sin(t * 6.0) * 0.16 * (0.3 + mouth_open)
        rh_dy = math.cos(t * 6.5) * 0.18 * (0.3 + mouth_open)
    elif pose == "juggle":
        lh_dy = math.sin(t * 14.0) * 0.35
        rh_dy = math.sin(t * 14.0 + math.pi) * 0.35
    elif pose == "panic":
        lh_dx = math.sin(t * 24.0) * 0.14
        rh_dx = -math.sin(t * 24.0) * 0.14
        lh_dy = math.cos(t * 22.0) * 0.12
        rh_dy = math.sin(t * 22.0) * 0.12
    elif pose == "point_up":
        rh_dy = math.sin(t * 7.0) * 0.12
    elif pose == "sprint":
        swing = math.sin(t * 18.0) * 0.45
        lh_dx = swing
        rh_dx = -swing

    l_elbow = pt("l_elbow", lh_dx * 0.4, breathe + lh_dy * 0.4)
    l_hand = pt("l_hand", lh_dx, breathe + lh_dy)
    r_elbow = pt("r_elbow", rh_dx * 0.4, breathe + rh_dy * 0.4)
    r_hand = pt("r_hand", rh_dx, breathe + rh_dy)

    l_knee = pt("l_knee")
    l_foot = pt("l_foot")
    r_knee = pt("r_knee")
    r_foot = pt("r_foot")

    # Soft ground shadow under feet
    foot_y = max(l_foot[1], r_foot[1]) + scale * 0.18
    sh_rx = scale * 1.45
    sh_ry = scale * 0.24
    canvas.draw.ellipse(
        (
            (cx - sh_rx) * canvas.ss,
            (foot_y - sh_ry) * canvas.ss,
            (cx + sh_rx) * canvas.ss,
            (foot_y + sh_ry) * canvas.ss,
        ),
        fill=hex_to_rgba(canvas.pal["card_shadow"], 180),
    )

    # Speed lines behind stickman if sprinting / frantic
    if speed_lines:
        for i in range(4):
            ly = head[1] + i * scale * 0.9
            lx1 = cx - facing * scale * (2.2 + 0.5 * math.sin(t * 25 + i))
            lx2 = lx1 - facing * scale * (1.2 + (i % 2) * 0.6)
            canvas.sketch_line((lx1, ly), (lx2, ly), color=canvas.pal["ink_soft"], width=stroke * 0.5, seed=90 + i)

    # Legs
    canvas.sketch_line(hip, l_knee, color=ink, width=stroke, seed=seed + 1)
    canvas.sketch_line(l_knee, l_foot, color=ink, width=stroke, seed=seed + 2)
    canvas.sketch_line(hip, r_knee, color=ink, width=stroke, seed=seed + 3)
    canvas.sketch_line(r_knee, r_foot, color=ink, width=stroke, seed=seed + 4)

    # Torso (slight organic curve)
    mid_torso = ((hip[0] + shoulder[0]) / 2 + facing * scale * 0.05, (hip[1] + shoulder[1]) / 2)
    canvas.sketch_curve([hip, mid_torso, shoulder], color=ink, width=stroke * 1.08, seed=seed + 5)

    # Optional tiny red tie/bowtie for brand personality
    if accent_tie:
        ty = shoulder[1] + scale * 0.35
        tie_pts = [
            (shoulder[0] * canvas.ss, (ty - scale * 0.12) * canvas.ss),
            ((shoulder[0] + scale * 0.18) * canvas.ss, (ty + scale * 0.55) * canvas.ss),
            (shoulder[0] * canvas.ss, (ty + scale * 0.92) * canvas.ss),
            ((shoulder[0] - scale * 0.18) * canvas.ss, (ty + scale * 0.55) * canvas.ss),
        ]
        canvas.draw.polygon(tie_pts, fill=hex_to_rgba(canvas.pal["accent_red"]))

    # Arms
    canvas.sketch_line(shoulder, l_elbow, color=ink, width=stroke * 0.95, seed=seed + 6)
    canvas.sketch_line(l_elbow, l_hand, color=ink, width=stroke * 0.95, seed=seed + 7)
    canvas.sketch_line(shoulder, r_elbow, color=ink, width=stroke * 0.95, seed=seed + 8)
    canvas.sketch_line(r_elbow, r_hand, color=ink, width=stroke * 0.95, seed=seed + 9)

    # Head (white paper fill so ink lines behind don't bleed through)
    head_r = scale * 1.02
    canvas.sketch_circle(
        head[0], head[1], head_r, fill="#FFFFFF", outline=ink, width=stroke * 1.05, wobble=1.8, seed=seed + 10
    )

    # Facial expressions
    eye_shift_x = facing * head_r * 0.18
    ex1 = head[0] + eye_shift_x - head_r * 0.30
    ex2 = head[0] + eye_shift_x + head_r * 0.32
    ey = head[1] - head_r * 0.14

    # Natural blink every ~3.6 seconds
    blinking = (t % 3.6) > 3.47 and emotion not in ("shocked", "stressed")

    if blinking:
        canvas.sketch_line((ex1 - 7, ey), (ex1 + 7, ey), color=ink, width=stroke * 0.6, seed=seed + 20)
        canvas.sketch_line((ex2 - 7, ey), (ex2 + 7, ey), color=ink, width=stroke * 0.6, seed=seed + 21)
    elif emotion == "shocked":
        # Wide cartoon eyes with tiny pupils
        for i, ex in enumerate((ex1, ex2)):
            canvas.sketch_circle(ex, ey, head_r * 0.22, fill="#FFFFFF", outline=ink, width=stroke * 0.55, seed=seed + 22 + i)
            pr = head_r * 0.07 * canvas.ss
            canvas.draw.ellipse((ex * canvas.ss - pr, ey * canvas.ss - pr, ex * canvas.ss + pr, ey * canvas.ss + pr), fill=hex_to_rgba(ink))
    elif emotion == "stressed":
        # Spirally / frantic wide uneven eyes
        canvas.sketch_circle(ex1, ey, head_r * 0.21, fill="#FFFFFF", outline=ink, width=stroke * 0.55, seed=seed + 24)
        canvas.sketch_circle(ex2, ey, head_r * 0.15, fill="#FFFFFF", outline=ink, width=stroke * 0.55, seed=seed + 25)
        for ex in (ex1, ex2):
            pr = head_r * 0.06 * canvas.ss
            canvas.draw.ellipse((ex * canvas.ss - pr, ey * canvas.ss - pr, ex * canvas.ss + pr, ey * canvas.ss + pr), fill=hex_to_rgba(ink))
    else:
        # Expressive solid dots
        er = head_r * (0.12 if emotion == "excited" else 0.10) * canvas.ss
        for ex in (ex1, ex2):
            canvas.draw.ellipse((ex * canvas.ss - er, ey * canvas.ss - er, ex * canvas.ss + er, ey * canvas.ss + er), fill=hex_to_rgba(ink))

    # Eyebrows
    eb_y = ey - head_r * 0.30
    if emotion == "smug":
        canvas.sketch_line((ex1 - 10, eb_y + 4), (ex1 + 10, eb_y - 2), color=ink, width=stroke * 0.55, seed=seed + 30)
        canvas.sketch_line((ex2 - 10, eb_y - 5), (ex2 + 10, eb_y + 2), color=ink, width=stroke * 0.55, seed=seed + 31)
    elif emotion == "stressed":
        canvas.sketch_line((ex1 - 10, eb_y - 5), (ex1 + 10, eb_y + 5), color=ink, width=stroke * 0.6, seed=seed + 30)
        canvas.sketch_line((ex2 - 10, eb_y + 5), (ex2 + 10, eb_y - 5), color=ink, width=stroke * 0.6, seed=seed + 31)
    elif emotion == "shocked":
        canvas.sketch_line((ex1 - 10, eb_y - 9), (ex1 + 10, eb_y - 12), color=ink, width=stroke * 0.55, seed=seed + 30)
        canvas.sketch_line((ex2 - 10, eb_y - 12), (ex2 + 10, eb_y - 9), color=ink, width=stroke * 0.55, seed=seed + 31)
    elif emotion == "deadpan":
        canvas.sketch_line((ex1 - 10, eb_y + 4), (ex1 + 10, eb_y + 4), color=ink, width=stroke * 0.55, seed=seed + 30)
        canvas.sketch_line((ex2 - 10, eb_y + 4), (ex2 + 10, eb_y + 4), color=ink, width=stroke * 0.55, seed=seed + 31)

    # Mouth (syncs smoothly to real speech envelope!)
    mx = head[0] + eye_shift_x * 0.9
    my = head[1] + head_r * 0.36
    if mouth_open > 0.14:
        mw = head_r * (0.22 + 0.14 * mouth_open)
        mh = head_r * (0.12 + 0.24 * mouth_open)
        canvas.draw.ellipse(
            ((mx - mw) * canvas.ss, (my - mh * 0.6) * canvas.ss, (mx + mw) * canvas.ss, (my + mh * 0.9) * canvas.ss),
            fill=hex_to_rgba(ink),
        )
        # Tiny coral tongue hint on big open vowels
        if mouth_open > 0.45:
            canvas.draw.ellipse(
                ((mx - mw * 0.45) * canvas.ss, (my + mh * 0.15) * canvas.ss, (mx + mw * 0.45) * canvas.ss, (my + mh * 0.85) * canvas.ss),
                fill=hex_to_rgba(canvas.pal["accent_red"]),
            )
    else:
        if emotion in ("smug", "excited"):
            canvas.sketch_curve(
                [(mx - head_r * 0.25, my - 2), (mx, my + head_r * 0.16), (mx + head_r * 0.30, my - 6)],
                color=ink,
                width=stroke * 0.6,
                seed=seed + 40,
            )
        elif emotion == "shocked":
            canvas.sketch_circle(mx, my + 2, head_r * 0.16, fill=ink, outline=ink, width=2, seed=seed + 41)
        elif emotion == "stressed":
            canvas.sketch_curve(
                [
                    (mx - head_r * 0.28, my + 4),
                    (mx - head_r * 0.10, my - 5),
                    (mx + head_r * 0.10, my + 5),
                    (mx + head_r * 0.28, my - 4),
                ],
                color=ink,
                width=stroke * 0.58,
                seed=seed + 42,
            )
        else:
            canvas.sketch_line((mx - head_r * 0.22, my), (mx + head_r * 0.22, my), color=ink, width=stroke * 0.58, seed=seed + 43)

    # Flying sweat drops when stressed
    if sweat or emotion == "stressed":
        for i in range(2):
            phase = (t * 2.2 + i * 0.55) % 1.0
            sx = head[0] - facing * head_r * (1.15 + 0.55 * phase)
            sy = head[1] - head_r * (0.55 - 0.9 * phase)
            dr = scale * 0.15 * (1.0 - 0.4 * phase)
            canvas.sketch_circle(sx, sy, dr, fill=canvas.pal["accent_blue"], outline=ink, width=2.5, seed=seed + 60 + i)

    return {
        "hip": hip,
        "shoulder": shoulder,
        "head": head,
        "l_hand": l_hand,
        "r_hand": r_hand,
        "foot_y": (cx, foot_y),
    }
