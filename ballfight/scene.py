"""Shadows, hit flash and daze stars."""
import math

import pygame


def draw_shadow(surf, x, y, radius):
    w, h = int(radius * 1.7), int(radius * 0.55)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (70, 50, 70, 55), s.get_rect())
    surf.blit(s, s.get_rect(center=(int(x), int(y + radius * 0.82))))


def draw_hit_flash(surf, x, y, radius, t):
    a = int(150 * min(1.0, t / 0.14))
    s = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(s, (255, 255, 255, a), (radius + 2, radius + 2), radius + 2)
    surf.blit(s, s.get_rect(center=(int(x), int(y))))


def draw_daze_stars(surf, x, y, t):
    """Little orbiting stars over a dazed fighter."""
    for i in range(3):
        a = t * 5 + i * math.tau / 3
        sx, sy = x + math.cos(a) * 16, y + math.sin(a) * 5
        pts = []
        for k in range(10):
            r = 6 if k % 2 == 0 else 2.6
            ang = k * math.pi / 5 - math.pi / 2
            pts.append((sx + math.cos(ang) * r, sy + math.sin(ang) * r))
        pygame.draw.polygon(surf, (255, 220, 80), pts)
        pygame.draw.polygon(surf, (120, 90, 40), pts, 1)
