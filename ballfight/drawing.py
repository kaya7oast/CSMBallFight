import math
import random

import pygame

from .config import *
from .assets import get_avatar
from . import registry


# ==========================================
# SHARED DRAWING HELPERS
# ==========================================
def draw_outlined_text(surf, font, text, color, outline_color, center_pos, thickness=2):
    base = font.render(text, True, color)
    out = font.render(text, True, outline_color)
    cx, cy = int(center_pos[0]), int(center_pos[1])
    for ox in range(-thickness, thickness + 1):
        for oy in range(-thickness, thickness + 1):
            if ox != 0 or oy != 0:
                surf.blit(out, out.get_rect(center=(cx + ox, cy + oy)))
    surf.blit(base, base.get_rect(center=(cx, cy)))


def draw_gradient_bar(surf, rect, col_left, col_right):
    if rect.width <= 0 or rect.height <= 0:
        return
    grad = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    for x in range(rect.width):
        t = x / max(1, rect.width - 1)
        r = int(col_left[0] + (col_right[0] - col_left[0]) * t)
        g = int(col_left[1] + (col_right[1] - col_left[1]) * t)
        b = int(col_left[2] + (col_right[2] - col_left[2]) * t)
        pygame.draw.line(grad, (r, g, b), (x, 0), (x, rect.height))
    mask = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=4)
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    surf.blit(grad, rect.topleft)


def draw_dashed_circle(surf, color, center, radius, width=2, dash_count=24):
    cx, cy = center
    for i in range(dash_count):
        a1 = (i * 2) * math.pi / dash_count
        a2 = (i * 2 + 1) * math.pi / dash_count
        pts = [
            (cx + math.cos(a1) * radius, cy + math.sin(a1) * radius),
            (cx + math.cos((a1 + a2) * 0.5) * radius, cy + math.sin((a1 + a2) * 0.5) * radius),
            (cx + math.cos(a2) * radius, cy + math.sin(a2) * radius),
        ]
        pygame.draw.lines(surf, color, False, pts, width)


def draw_dashed_arrow(surf, color, start, end, width=3):
    x1, y1 = start
    x2, y2 = end
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist < 12:
        return
    dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
    step = 14
    for d in range(0, int(dist - 14), step * 2):
        p1 = (x1 + dx * d, y1 + dy * d)
        p2 = (x1 + dx * min(dist - 14, d + step), y1 + dy * min(dist - 14, d + step))
        pygame.draw.line(surf, color, p1, p2, width)
    ang = math.atan2(y2 - y1, x2 - x1)
    p_tip = (x2, y2)
    p_l = (x2 - math.cos(ang - 0.5) * 13, y2 - math.sin(ang - 0.5) * 13)
    p_r = (x2 - math.cos(ang + 0.5) * 13, y2 - math.sin(ang + 0.5) * 13)
    pygame.draw.polygon(surf, color, [p_tip, p_l, p_r])


_DISC_CACHE = {}


def _lighten(col, amt):
    return tuple(int(c + (255 - c) * amt) for c in col[:3])


def _get_disc(color, radius):
    """Soft pastel ball with a glossy highlight (cached per colour/size)."""
    key = (tuple(color), radius)
    if key not in _DISC_CACHE:
        d = radius * 2 + 2
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        c = radius + 1
        steps = 10
        for i in range(steps):
            t = i / (steps - 1)
            r = int(radius - t * radius * 0.85)
            col = _lighten(color, 0.55 + 0.4 * t)
            pygame.draw.circle(s, col, (c - int(t * radius * 0.25), c - int(t * radius * 0.25)), max(1, r))
        hl = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.ellipse(hl, (255, 255, 255, 120), (int(radius * 0.35), int(radius * 0.22), int(radius * 0.8), int(radius * 0.45)))
        s.blit(hl, (0, 0))
        _DISC_CACHE[key] = s
    return _DISC_CACHE[key]


LOOK = [None, None]     # [real sprite key, key to draw instead]
POSE = [1.0, 1.0, 0.0]  # squash-x, squash-y, tilt in degrees (set by sim.draw_battle around each fighter)


def _posed(sprite):
    sx, sy, rot = POSE
    if abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01:
        w, h = sprite.get_size()
        sprite = pygame.transform.smoothscale(sprite, (max(1, int(w * sx)), max(1, int(h * sy))))
    if abs(rot) > 1:
        sprite = pygame.transform.rotozoom(sprite, rot, 1.0)
    return sprite


def draw_face(surf, key, cx, cy, radius):
    """Portrait for menus and cards: every picture ends up the same height, whatever its in-game scale."""
    from . import registry
    draw_ball_avatar(surf, key, cx, cy, max(6, int(radius * 1.5 / registry.SPRITES[key].get("scale", 1.5))))


def draw_ball_avatar(surf, char_type, cx, cy, radius):
    if LOOK[1] and char_type == LOOK[0]:
        char_type = LOOK[1]
    info = registry.SPRITES.get(char_type, {})
    ring_col = info.get("color", WHITE)
    radius = max(4, int(radius))
    sprite = get_avatar(char_type, radius * 2)

    if sprite:
        # No ball: just the character as a sticker (white + team-colour outline).
        # Set SHOW_BALL_UNDER_PICTURES = True in config.py to bring the ball back.
        if SHOW_BALL_UNDER_PICTURES:
            disc = _get_disc(ring_col, radius)
            surf.blit(disc, disc.get_rect(center=(cx, cy)))
            pygame.draw.circle(surf, ring_col, (cx, cy), radius, 4)
        if POSE != [1.0, 1.0, 0.0]:
            sprite = _posed(sprite)
        surf.blit(sprite, sprite.get_rect(center=(cx, cy)))
        return

    pygame.draw.circle(surf, ring_col, (cx, cy), radius)
    pygame.draw.circle(surf, BLACK, (cx, cy), radius, 3)
