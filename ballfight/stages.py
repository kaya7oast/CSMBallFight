"""The stages. TOKYO is the default. Only HELL has a hazard (falling cutlery)."""
import math
import os
import random

import pygame

from .config import ASSET_DIR, ARENA_RECT, WIDTH, HEIGHT, WHITE
from .audio import SFX_BOING, SFX_WHOOSH, SFX_BOOM, SFX_WARN, SFX_SPLASH
from .juice import Shock, HitSpark, glow

FULL = ARENA_RECT.copy()

STAGES = {
    "TOKYO": {"file": "tokyo", "border": (22, 18, 24), "rim": (214, 140, 90), "note": "no hazards"},
    "PUBLIC SAFETY": {"file": "hq", "border": (22, 18, 24), "rim": (196, 160, 110), "note": "no hazards"},
    "RAILYARD": {"file": "rails", "border": (22, 18, 24), "rim": (110, 150, 160), "note": "no hazards"},
    "CROSSING": {"file": "crossing", "border": (22, 18, 24), "rim": (150, 170, 190), "note": "no hazards"},
    "SKYLINE": {"file": "skyline", "border": (22, 18, 24), "rim": (200, 130, 120), "note": "no hazards"},
    "MORNING ROAD": {"file": "autumn", "border": (22, 18, 24), "rim": (150, 170, 180), "note": "no hazards"},
    "BRIDGE": {"file": "bridge", "border": (22, 18, 24), "rim": (220, 170, 110), "note": "no hazards"},
    "GUN DEVIL ATTACK": {"file": "ruins", "border": (22, 18, 24), "rim": (170, 120, 126), "note": "no hazards"},
    "CITY PANEL": {"file": "city", "border": (22, 18, 24), "rim": (190, 190, 198), "note": "no hazards"},
    "HELL": {"file": "hell", "border": (22, 18, 24), "rim": (190, 120, 112), "note": "doors that drop things"},
}
DEFAULT = "TOKYO"
THEMED = list(STAGES)   # what RANDOM picks from
_CACHE = {}


def load_stage(name):
    """-> (background, arena surface with alpha, arena topleft)"""
    if name in _CACHE:
        return _CACHE[name]
    st = STAGES[name]
    try:
        d = os.path.join(ASSET_DIR, "stages")
        bg = pygame.image.load(os.path.join(d, st["file"] + "_bg.jpg")).convert()
        fl = pygame.image.load(os.path.join(d, st["file"] + "_floor.jpg")).convert_alpha()
    except Exception as e:
        print(f"[Stage Warning] {name}: {e}")
        bg = pygame.Surface((WIDTH, HEIGHT))
        bg.fill((34, 28, 36))
        fl = pygame.Surface(FULL.size, pygame.SRCALPHA)
        fl.fill((150, 146, 150, 255))
    mask = pygame.Surface(fl.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=18)
    fl.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pad = 14
    s = pygame.Surface((FULL.width + pad * 2, FULL.height + pad * 2), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(s, (20, 16, 40, 16), (pad - 5 + i, pad + 1 + i, FULL.width + 10 - i * 2, FULL.height + 10 - i * 2), border_radius=22)
    s.blit(fl, (pad, pad))
    r = pygame.Rect(pad, pad, FULL.width, FULL.height)
    pygame.draw.rect(s, st["border"], r.inflate(6, 6), 7, border_radius=21)
    pygame.draw.rect(s, st["rim"], r.inflate(-7, -7), 2, border_radius=15)
    _CACHE[name] = (bg, s, (FULL.left - pad, FULL.top - pad))
    return _CACHE[name]


# ---------------------------------------------------------------- weather
FALL = {"HELL": -46, "GUN DEVIL ATTACK": 26}
class Weather:
    def __init__(self, stage, n=22):
        self.stage = stage
        self.p = [self._new(True) for _ in range(n)] if stage in FALL else []
        self.t = 0.0

    def _new(self, anywhere=False):
        r = random
        return [r.uniform(0, WIDTH), r.uniform(0, HEIGHT) if anywhere else -12, r.uniform(0.6, 1.3), r.uniform(0, 6)]

    def update(self, dt, wind=0.0):
        self.t += dt
        if not self.p:
            return
        fall = FALL[self.stage]
        for q in self.p:
            q[0] += (math.sin(self.t * 1.3 + q[3]) * 24 + 10 + wind) * dt * q[2]
            q[1] += (fall * q[2] + (math.cos(self.t + q[3] * 2) * 16 if fall == 0 else 0)) * dt
            q[0] %= WIDTH
            if q[1] > HEIGHT + 12:
                q[1] = -12
            elif q[1] < -14:
                q[1] = HEIGHT + 10

    def draw(self, surf):
        k = self.stage
        for x, y, s, ph in self.p:
            x, y = int(x), int(y)
            if k == "GUN DEVIL ATTACK":             # ash
                pygame.draw.circle(surf, (190, 180, 182), (x, y), max(1, int(2.2 * s)))
            else:                                   # embers
                pygame.draw.circle(surf, (255, 120, 60) if int(ph * 10) % 2 else (255, 190, 90), (x, y), max(1, int(2.4 * s)))


# ---------------------------------------------------------------- stage toys (world["stage"], update sees ALL fighters)
def _free(f):
    return f.alive and not f.in_air and not f.grabbed_by and not f.hidden


class StarFall:
    def __init__(self):
        self.timer, self.stars, self.alive = 5.0, [], True

    def update(self, dt, fighters, world):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = random.uniform(4.5, 7.0)
            for i in range(random.choice((1, 2, 3))):
                self.stars.append([random.uniform(ARENA_RECT.left + 50, ARENA_RECT.right - 50),
                                   random.uniform(ARENA_RECT.top + 50, ARENA_RECT.bottom - 50), 1.3 + i * 0.25])
        for s in self.stars:
            s[2] -= dt
            if s[2] <= 0:
                SFX_BOOM.play()
                world["shake"] = max(world["shake"], 7)
                world["effects"].append(Shock(s[0], s[1], 84, (255, 226, 120)))
                world["effects_top"].append(HitSpark(s[0], s[1], 220, "white", 0.4))
                for f in fighters:
                    if _free(f) and math.hypot(f.x - s[0], f.y - s[1]) < 62 + f.radius:
                        f.receive_damage(12.0, None, world)
        self.stars = [s for s in self.stars if s[2] > 0]

    def draw(self, surf):
        for x, y, t in self.stars:
            r = int(62 * min(1, 1.6 - t))
            if r > 3:
                pygame.draw.circle(surf, (214, 92, 80), (int(x), int(y)), r, 3)
                pygame.draw.circle(surf, (240, 200, 180), (int(x), int(y)), max(2, int(62 * (1 - min(1, t)))), 2)

    def draw_top(self, surf):
        for x, y, t in self.stars:
            if t < 0.7:
                sx, sy = x + t * 420, y - t * 900
                for k in range(6):
                    glow(surf, sx + k * 11, sy - k * 24, 40 - k * 5, (255, 220, 130), 1 - k * 0.14)
                star_poly(surf, sx, sy, 17, (255, 236, 150), t * 14)


def star_poly(surf, x, y, r, col, rot=0.0, ink=(120, 90, 50)):
    pts = [(x + math.cos(rot + i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * 0.48),
            y + math.sin(rot + i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * 0.48)) for i in range(10)]
    pygame.draw.polygon(surf, col, pts)
    if ink:
        pygame.draw.polygon(surf, ink, pts, 2)


class HellDoors(StarFall):
    """A door opens in the ceiling and something from a kitchen falls out."""
    def draw_top(self, surf):
        from .kit import prop
        for x, y, t in self.stars:
            if t < 1.2:
                k = min(1.0, (1.3 - t) * 4)
                prop(surf, "door", x, y - 190, 84 * k, 0.1)
            if t < 0.35:
                prop(surf, ("cleaver", "knife", "fork")[int(x) % 3], x, y - 30 - t * 460, 92, math.pi / 2)


def stage_objects(name):
    toy = {"HELL": HellDoors}.get(name)
    return [toy()] if toy else []
