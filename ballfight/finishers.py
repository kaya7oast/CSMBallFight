"""
FINISHING SCENES: when somebody loses to the one who beat them in the story, it plays out after the K.O.
1v1 and cup fights only. A tap skips it, and Settings can turn them all off.

A scene is one function: scene(s, surf). s.t is the time in seconds, s.cue(t, fn) runs something once.
"""
import math
import os
import random

import pygame

from .audio import *
from .config import HEIGHT as H, WIDTH as W
from .fonts import fit_font, get_font
from .juice import glow
from .kit import ASSET_DIR, Clip, chain, pic, prop
from .store import SET
from .voices import speak

CX, CY = W // 2, H // 2
SCENES = {}            # (winner, loser) -> (scene, seconds)


def scene(dur, *pairs):
    def add(fn):
        for p in pairs:
            SCENES[p] = (fn, dur)
        return fn
    return add


def seg(t, a, b):
    """0 before a, 1 after b, smooth in between."""
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


_IMG = {}


def art(surf, name, x, y, h=None, w=None, rot=0.0, flip=False, alpha=255, anchor="midbottom"):
    """Any picture from assets/ (name without the ending), scaled to a height or a width."""
    raw = _IMG.get(name)
    if raw is None:
        p = os.path.join(ASSET_DIR, name)
        raw = pygame.image.load(p + ".jpg").convert() if os.path.exists(p + ".jpg") else pygame.image.load(p + ".png").convert_alpha()
        _IMG[name] = raw
    k = (h / raw.get_height()) if h else (w / raw.get_width())
    size = (max(1, int(raw.get_width() * k) // 2 * 2), max(1, int(raw.get_height() * k) // 2 * 2))
    key = (name, size, int(rot) // 3 * 3, flip)
    img = _IMG.get(key)
    if img is None:
        for q in [q for q in _IMG if isinstance(q, tuple)][:-14]:       # big pictures: only keep the last few
            del _IMG[q]
        img = pygame.transform.smoothscale(raw, size)
        if flip:
            img = pygame.transform.flip(img, True, False)
        if key[2]:
            img = pygame.transform.rotate(img.convert_alpha(), key[2])
        _IMG[key] = img
    img.set_alpha(max(0, min(255, int(alpha))))
    surf.blit(img, img.get_rect(**{anchor: (int(x), int(y))}))


def veil(surf, color, a):
    if a > 0:
        v = pygame.Surface((W, H))
        v.fill(color)
        v.set_alpha(int(255 * min(1, a)))
        surf.blit(v, (0, 0))


def words(surf, text, y, size=26, color=(236, 230, 226), a=1.0, x=CX):
    if a <= 0:
        return
    t = fit_font(text, W - 60, size, 12).render(text, True, color)
    t.set_alpha(int(255 * min(1, a)))
    surf.blit(t, t.get_rect(center=(int(x), int(y))))


def bubble(surf, text, x, y, size, tail, k=1.0):
    """A speech bubble. tail = where it points, k = pop-in."""
    if k <= 0:
        return
    f = get_font(size)
    lines = [f.render(q, True, (14, 12, 14)) for q in text.split("\n")]
    w, h = max(q.get_width() for q in lines) + size * 2, len(lines) * f.get_height() + size
    r = pygame.Rect(0, 0, int(w * k), int(h * k * 1.15))
    r.center = (int(x), int(y))
    a = math.atan2(tail[1] - y, tail[0] - x)
    for grow, col in ((3, (14, 12, 14)), (0, (255, 255, 255))):
        pygame.draw.polygon(surf, col, [(x + math.cos(a + 1.57) * (13 + grow), y + math.sin(a + 1.57) * (13 + grow)), tail,
                                        (x + math.cos(a - 1.57) * (13 + grow), y + math.sin(a - 1.57) * (13 + grow))])
        pygame.draw.ellipse(surf, col, r.inflate(grow * 2, grow * 2))
    if k >= 0.95:
        for i, q in enumerate(lines):
            surf.blit(q, q.get_rect(center=(int(x), int(y + (i - (len(lines) - 1) / 2) * f.get_height()))))


def night(surf, top, bottom):
    for i in range(0, H, 16):
        k = i / H
        pygame.draw.rect(surf, [int(a + (b - a) * k) for a, b in zip(top, bottom)], (0, i, W, 16))


class Finisher:
    def __init__(self, win, lose):
        self.win, self.lose = win, lose
        self.fn, self.dur = SCENES[(win, lose)]
        self.t, self.done, self.cues, self.fx, self.shake = 0.0, False, {}, [], 0.0
        self.rng = random.Random(4)
        self.bits = [(self.rng.uniform(0, W), self.rng.uniform(0, H), self.rng.uniform(0.4, 1.0), self.rng.uniform(0, 6.2)) for _ in range(90)]
        play_music("none")
        speak(win, "finish_" + lose.lower())

    def cue(self, t, fn):
        if self.t >= t and t not in self.cues:
            self.cues[t] = True
            fn()

    def boom(self, kind, x, y, size):
        self.fx.append(Clip(kind, x, y, size, random.randrange(4) * 90))

    def update(self, dt):
        self.t += dt
        self.shake = max(0.0, self.shake - dt * 40)
        for c in self.fx:
            c.life -= dt
        self.fx = [c for c in self.fx if c.life > 0]
        self.done = self.done or self.t >= self.dur

    def draw(self, surf):
        surf.set_clip(None)
        surf.fill((6, 5, 7))
        self.fn(self, surf)
        veil(surf, (0, 0, 0), max(1 - self.t / 0.3, (self.t - self.dur + 0.4) / 0.4))
        if self.shake > 1:
            c = surf.copy()
            surf.fill((0, 0, 0))
            surf.blit(c, (random.uniform(-self.shake, self.shake), random.uniform(-self.shake, self.shake)))
        words(surf, "tap to skip", H - 26, 14, (120, 114, 116), min(1, self.t))


def pick(winner, sides, mode):
    """The scene for this result, or None."""
    if not SET["scenes"] or mode not in ("1v1", "CUP") or not any(f.alive and f.core for f in winner.fighters):
        return None
    lose = next(s for s in sides if s is not winner).info["key"]
    return Finisher(winner.info["key"], lose) if (winner.info["key"], lose) in SCENES else None


# ================================================================ the scenes
@scene(8.0, ("MAKIMA", "POWER"), ("MAKIMA", "DENJI"))
def birthday(s, surf):
    """Ding dong."""
    t = s.t
    s.cue(0.5, SFX_COIN.play)
    s.cue(1.7, SFX_WHOOSH.play)
    if t < 4.9:
        surf.fill((20, 17, 24))
        pygame.draw.rect(surf, (30, 25, 31), (0, 720, W, 240))
        words(surf, "ding dong", 150, 30, (190, 180, 186), seg(t, 0.5, 0.7) * (1 - seg(t, 1.5, 1.8)))
        k = seg(t, 1.7, 2.2)
        r = pygame.Rect(CX - 128, 262, 256, 458)
        pygame.draw.rect(surf, (52, 42, 44), r.inflate(26, 13).move(0, -7))
        if k > 0:
            pygame.draw.rect(surf, (246, 232, 204), r)
            pygame.draw.polygon(surf, (112, 98, 88), [(r.left, 720), (r.right, 720), (r.right + 120 * k, H), (r.left - 120 * k, H)])
            surf.set_clip(r.inflate(60, 0))
            art(surf, "power_cake", CX, 724 + 2 * math.sin(t * 5), h=418)
            surf.set_clip(None)
            bubble(surf, "HAPPY\nBIRTHDAY!", 416, 220, 27, (330, 330), min(1, max(0, t - 2.3) / 0.12))
        d = pygame.Rect(r.x, r.y, int(256 * (1 - 0.86 * k)), 458)
        pygame.draw.rect(surf, (96, 74, 62), d)
        pygame.draw.rect(surf, (54, 40, 36), d, 5)
        if k < 0.5:
            pygame.draw.circle(surf, (190, 170, 110), (d.right - 24, 500), 8)
            pygame.draw.rect(surf, (214, 196, 160), (r.x + 4, 714, 248, 5))
        if s.lose == "DENJI":                                    # he is the one who opens it
            art(surf, "denji_full", 92, H + 40, h=520)
        g = seg(t, 3.3, 3.9)
        if g:
            art(surf, "makima_bang", W + 300 - 392 * g, H + 4, h=372)
        bubble(surf, "Bang.", 440, 500, 28, (452, 590), min(1, max(0, t - 4.3) / 0.1))
        veil(surf, (0, 0, 0), 0.35 * seg(t, 3.6, 4.4))
        return
    s.cue(4.9, SFX_GUN.play)
    s.cue(4.91, lambda: setattr(s, "shake", 22))
    s.cue(4.92, lambda: s.boom("blood", CX, 470, 520))
    k = seg(t, 5.0, 5.8)
    glow(surf, CX, 720, 330, (150, 14, 20), 0.6 * k)
    prop(surf, "blood_pool", CX, 772, 430 * max(0.1, k), 0, alpha=255 * k)
    prop(surf, "cake", CX + 10, 716, 250, 0.35, alpha=255 * k)
    words(surf, "happy birthday." if s.lose == "POWER" else "he opened the door.", 420, 28, (226, 214, 210), seg(t, 6.0, 6.6))
    for c in s.fx:
        c.draw(surf)
    veil(surf, (255, 240, 236), 1 - (t - 4.9) / 0.22)


@scene(8.6, ("QUANXI", "SANTA"))
def halloween(s, surf):
    """She wanted to know everything."""
    t = s.t
    if t < 3.0:                                              # down, and down, and down
        v = 240 * t + 170 * t * t
        size = 1080
        for i in range(-1, 2):
            y = -(v % size) + i * size
            if -size < y < H:
                art(surf, "scenes/shelves", CX, y, h=size + 2, anchor="midtop")
        r = 62 - 34 * t / 3
        pic(surf, "SANTA", CX + 40 * math.sin(t * 2), 330 + 60 * t, r, t * 260)
        bubble(surf, "what is\nthis place?", 392, 250, 20, (320, 330), min(1, max(0, t - 0.5) / 0.12) * (t < 1.8))
        veil(surf, (0, 0, 0), seg(t, 2.7, 3.0))
    elif t < 5.5:                                            # one of the books has her name on it
        u = (t - 3.0) / 2.5
        surf.fill((14, 60, 92))
        y = 70 - 430 * seg(u, 0, 1)
        art(surf, "scenes/spine", 126, y, w=218, anchor="midtop")
        art(surf, "scenes/until", 414, 60 - 190 * u, w=246, anchor="midtop")
        pic(surf, "SANTA", 263, 190 + 520 * u, 22, u * 90)
        words(surf, "ha... hallo...", 150 + 520 * u, 15, (255, 255, 255), seg(u, 0.35, 0.5), 262)
        veil(surf, (0, 0, 0), max(1 - u / 0.12, (u - 0.93) / 0.07))
    elif t < 6.9:
        s.cue(5.5, SFX_CLICK.play)
        art(surf, "scenes/desk", CX + 44, CY, h=600 + 50 * (t - 5.5), anchor="center")
        veil(surf, (0, 0, 0), 1 - (t - 5.5) / 0.2)
    else:
        s.cue(6.9, SFX_EVENT.play)
        n = int((t - 6.9) * 26)
        for i, (x, y, k, a) in enumerate(s.bits[:n]):
            q = get_font(int(12 + 20 * k) // 3 * 3).render("halloween", True, ((214, 104, 34), (130, 82, 160), (96, 130, 70))[i % 3])
            surf.blit(q, q.get_rect(center=(int(x), int(y))))
        pic(surf, "SANTA", CX, CY, 92, 4 * math.sin(t * 3))
        bubble(surf, "halloween!", 390, 330, 26, (320, 420), min(1, max(0, t - 7.1) / 0.1))


@scene(8.2, ("MAKIMA", "QUANXI"))
def my_women(s, surf):
    """She had already given up."""
    t = s.t
    if t < 2.7:
        art(surf, "scenes/plead", CX, CY, w=int(560 + 34 * t), anchor="center")
        bubble(surf, "I surrender.\nlet my girls live.", 300, 780, 22, (270, 560), min(1, max(0, t - 0.7) / 0.12))
    elif t < 4.7:
        art(surf, "scenes/corpse", CX, CY, w=int(540 + 26 * (t - 2.7)), anchor="center")
        veil(surf, (0, 0, 0), 1 - (t - 2.7) / 0.2)
    elif t < 5.2:
        s.cue(4.7, SFX_SLASH.play)
        k = (t - 4.7) / 0.5
        w = int(10 * (1 - k)) + 1
        pygame.draw.line(surf, (255, 255, 255), (-20, CY + 22), (-20 + (W + 40) * min(1, k * 4), CY - 14), w)
    else:
        s.cue(5.2, SFX_HEAVY.play)
        art(surf, "scenes/heads", CX, CY, w=int(520 + 14 * (t - 5.2)), anchor="center")


@scene(7.6, ("DENJI", "AKI"))
def snowball(s, surf):
    """In his head they were only playing."""
    t = s.t
    war = 3.6 < t < 4.3
    if war:                                                  # what it really looks like
        s.cue(3.6, SFX_REV.play)
        surf.fill((16, 10, 12))
        glow(surf, CX, 520, 380, (190, 50, 24), 0.8)
        art(surf, "gunfiend_full", 380, 800, h=430)
        pic(surf, "CSM", 130, 640, 74, 0, True)
        s.shake = 7
        return
    surf.fill((232, 236, 242))
    pygame.draw.ellipse(surf, (246, 248, 252), (-160, 690, W + 320, 460))
    last = seg(t, 5.0, 6.4)
    pic(surf, "DENJI", 112, 690 + 5 * math.sin(t * 6), 52, 0, True)
    pic(surf, "AKI", 428, 690 + 5 * math.sin(t * 6 + 2), 52, 0, False, 255 * (1 - last))
    for i, (a, d) in enumerate(((0.6, 1), (1.5, -1), (2.4, 1), (4.4, -1))):
        s.cue(a, SFX_WHOOSH.play)
        u = (t - a) / 0.7
        if 0 < u < 1:
            x = 140 + 260 * (u if d < 0 else 1 - u)
            prop(surf, "snowball", x, 660 - 210 * math.sin(u * math.pi), 34, u * 6)
    bubble(surf, "come on, denji!", 380, 540, 20, (420, 640), min(1, max(0, t - 0.4) / 0.12) * (t < 2.3))
    for x, y, k, a in s.bits:
        pygame.draw.circle(surf, (255, 255, 255) if k > 0.6 else (206, 214, 226), (int((x + 26 * math.sin(t + a)) % W), int((y + 80 * k * t) % H)), int(2 + 3 * k))
    if last:
        prop(surf, "snowball", 428, 734, 34)
    words(surf, "the snowball fight was over.", 300, 24, (92, 98, 116), seg(t, 5.7, 6.3))


@scene(7.6, ("DENJI", "REZE"))
def sea(s, surf):
    """She taught him how to swim, so he knew how to sink."""
    t = s.t
    k = seg(t, 0.8, 6.0)
    night(surf, [int(v * (1 - 0.8 * k)) for v in (44, 116, 150)], [int(v * (1 - 0.8 * k)) for v in (8, 34, 62)])
    s.cue(0.3, SFX_SPLASH.play)
    for i in range(5):
        x = 60 + i * 110 + 20 * math.sin(t + i)
        q = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(q, (170, 220, 236, int(26 * (1 - k))), [(x, -10), (x + 46, -10), (x + 10, H * 0.8), (x - 90, H * 0.8)])
        surf.blit(q, (0, 0))
    y = 150 + 430 * k
    a = math.sin(t * 0.9) * 10
    pic(surf, "CSM", CX - 46, y, 66, a, True)
    pic(surf, "REZE" if t > 3.4 else "BOMB", CX + 48, y + 8, 60, -a)
    for i in range(3):                                       # wrapped around both of them
        chain(surf, CX - 116, y - 34 + i * 32, CX + 118, y - 16 + i * 30, 17)
    chain(surf, CX + 118, y + 44, CX + 210, y + 460, 17)
    for x, b, r, p in s.bits[:34]:
        yy = (b - 120 * r * t) % H
        pygame.draw.circle(surf, (150, 206, 224), (int(CX + (x - CX) * 0.5 + 8 * math.sin(t * 3 + p)), int(yy)), int(2 + 5 * r), 1)
    veil(surf, (2, 6, 14), 0.55 * seg(t, 4.4, 6.0))
    words(surf, "she taught him how to swim.", 250, 25, (206, 226, 234), seg(t, 4.6, 5.4))


@scene(8.4, ("MAKIMA", "REZE"))
def cafe(s, surf):
    """He waited until they closed."""
    t = s.t
    if t < 4.6:
        art(surf, "stages/city_bg", CX, 0, h=H, anchor="midtop")
        veil(surf, (8, 8, 18), 0.66)
        glow(surf, 500, 560, 210, (255, 190, 110), 0.8)      # the café, right there at the end of the street
        k = seg(t, 2.5, 3.3)
        art(surf, "makima_full", 400, H + 4, h=640, alpha=255 * k)
        x = 70 + 90 * seg(t, 0.2, 2.6)
        art(surf, "reze_full", x, 880 + 4 * abs(math.sin(t * 6)) * (t < 2.5), h=430, rot=-8 * seg(t, 4.0, 4.4), flip=True)
        words(surf, "she could have taken the train.", 150, 22, (222, 216, 222), seg(t, 0.4, 0.9) * (1 - seg(t, 2.4, 2.8)))
        if t > 3.8:
            s.cue(3.8, SFX_SLASH.play)
            s.cue(3.81, lambda: setattr(s, "shake", 16))
            s.cue(3.82, lambda: s.boom("blood", 164, 640, 300))
            u = min(1, (t - 3.8) / 0.1)
            prop(surf, "angel_spear", 164 - 400 * (1 - u), 640, 300, 0.0)
        for c in s.fx:
            c.draw(surf)
        veil(surf, (0, 0, 0), seg(t, 4.3, 4.6))
    else:
        u = t - 4.6
        night(surf, (66, 40, 24), (32, 18, 12))
        glow(surf, CX, 240, 300, (255, 184, 96), 0.75)
        pygame.draw.rect(surf, (58, 34, 22), (0, 690, W, 270))
        pygame.draw.rect(surf, (96, 60, 38), (0, 690, W, 14))
        pic(surf, "DENJI", 190, 632, 78, 2 * math.sin(t * 1.5), True)
        for i in range(5):                                   # flowers
            x, y = 366 + 20 * math.cos(i * 1.26), 604 + 16 * math.sin(i * 1.26)
            pygame.draw.line(surf, (54, 84, 48), (x, y), (366, 692), 4)
            for j in range(5):
                pygame.draw.circle(surf, (228, 224, 226), (int(x + 9 * math.cos(j * 1.26)), int(y + 9 * math.sin(j * 1.26))), 7)
            pygame.draw.circle(surf, (214, 160, 60), (int(x), int(y)), 5)
        veil(surf, (0, 0, 0), max(1 - u / 0.4, 0.5 * seg(u, 1.6, 3.2)))
        words(surf, "denji waited until they closed.", 400, 24, (246, 226, 200), seg(u, 0.9, 1.5))


@scene(8.0, ("DENJI", "MAKIMA"))
def dinner(s, surf):
    """Not an attack. That is why it worked."""
    t = s.t
    night(surf, (50, 34, 28), (22, 14, 13))
    glow(surf, CX, 250, 330, (255, 196, 120), 0.7)
    pygame.draw.rect(surf, (74, 46, 32), (0, 690, W, 270))
    pygame.draw.rect(surf, (118, 78, 52), (0, 690, W, 12))
    eat = t > 4.0
    pic(surf, "DENJI", CX, 560 + (7 * abs(math.sin(t * 7)) if 4.0 < t < 5.8 else 0), 92, 0, True)
    k = seg(t, 1.0, 1.7)
    prop(surf, "dish", CX, 738, 250 - (30 if eat else 0))
    if k < 1:
        prop(surf, "cloche", CX, 716 - 330 * k, 250, 0, alpha=255 * (1 - seg(k, 0.6, 1)))
    s.cue(1.0, SFX_CLICK.play)
    words(surf, "it was never an attack,", 180, 25, (244, 226, 204), seg(t, 2.0, 2.5))
    words(surf, "so nobody could take it for her.", 216, 25, (244, 226, 204), seg(t, 2.8, 3.3))
    bubble(surf, "thanks for\nthe meal.", 410, 400, 23, (324, 510), min(1, max(0, t - 6.0) / 0.12))
    if eat:
        s.cue(4.0, SFX_COIN.play)


@scene(7.4, ("DENJI", "SANTA"))
def light(s, surf):
    """Dark is only dark until somebody is on fire."""
    t = s.t
    pic(surf, "HELLDOLL", 350, 430, 66 + 8 * seg(t, 1.6, 3), 3 * math.sin(t * 2), False, 90 if t < 1.7 else 255)
    if t < 1.7:
        words(surf, "you can't beat the dark.", 250, 24, (190, 182, 204), seg(t, 0.3, 0.8))
        return
    s.cue(1.7, SFX_EXPLODE.play)
    s.cue(1.71, lambda: setattr(s, "shake", 14))
    x = 130 + 130 * seg(t, 2.6, 3.0)
    glow(surf, x, 560, 420, (255, 120, 30), 1.0)
    for i in range(12):                                      # he lit himself up
        u = (t * 1.6 + i * 0.137) % 1
        glow(surf, x + 46 * math.sin(i * 2.1 + t * 5), 610 - 200 * u, 62 * (1 - u) + 12, (255, 170 - int(90 * u), 40), 0.9)
    for c in s.fx:
        c.draw(surf)
    pic(surf, "CSM", x, 640, 84, 0, True)
    if int(t * 9) != int((t - 0.02) * 9) and len(s.fx) < 6:
        s.boom("boom", x + random.uniform(-110, 110), 640 + random.uniform(-110, 90), 150)
    if t > 3.0:
        s.cue(3.0, SFX_REV.play)
        s.cue(3.01, lambda: setattr(s, "shake", 24))
        s.cue(3.02, lambda: s.boom("blood", 350, 430, 420))
        s.cue(3.4, lambda: s.boom("boom", 350, 430, 380))
        k = max(0, 1 - (t - 3.0) / 0.4)
        if k:
            pygame.draw.line(surf, (255, 246, 214), (130, 640), (540, 270), int(16 * k) + 1)
    veil(surf, (0, 0, 0), 0.5 * seg(t, 4.2, 5.0))
    bubble(surf, "just light\nmyself on fire!", 170, 330, 24, (262, 560), min(1, max(0, t - 4.6) / 0.12))


@scene(7.8, *[("DARKNESS", k) for k in ("DENJI", "POWER", "AKI", "QUANXI")])
def ribbit(s, surf):
    """Hell, first day."""
    t = s.t
    n = int(t / 0.28)
    for i in range(6):                                       # far to near, everybody in half
        if i < n:
            z = i / 5
            d, r, y = 60 + 150 * z, 20 + 46 * z, 430 + 230 * z
            for q in (-1, 1):
                pic(surf, "ASTRONAUT", CX + q * d, y, r, 0, q < 0)
                pic(surf, "LEGS", CX + q * (d + r * 0.5), y + r * 1.7, r, 0, q < 0)
    for i in range(6):
        s.cue(0.28 * (i + 1), SFX_CLICK.play)
    k = seg(t, 1.7, 3.9)
    if k:
        art(surf, "darkness_full", CX, 520 + 260 * k, h=150 + 440 * k, alpha=255 * min(1, k * 4))
    cut = t > 4.2
    pic(surf, s.lose, CX, 846, 62, 0, False, 255 if t > 2.4 else 255 * seg(t, 2.0, 2.4))
    if not cut:
        bubble(surf, "ribbit.", 420, 230, 30, (310, 300), min(1, max(0, t - 3.2) / 0.1))
        return
    s.cue(4.2, SFX_SLASH.play)
    s.cue(4.21, lambda: setattr(s, "shake", 18))
    s.cue(4.22, lambda: s.boom("blood", CX, 846, 380))
    u = t - 4.2
    for i in range(4):
        w = int(9 * max(0, 1 - u / 0.4))
        if w:
            pygame.draw.line(surf, (255, 255, 255), (-10, 700 + i * 60), (W + 10, 820 - i * 34), w)
    for i, (x, y, z, a) in enumerate(s.bits[:9]):            # it is raining arms
        yy = -80 - 150 * i + 760 * max(0, u - 0.2)
        pic(surf, f"ARM{i % 3 + 1}", 60 + x * 0.78, min(yy, 800 + 90 * z), 22 + 10 * z, a * 57 + (u * 300 if yy < 800 + 90 * z else 0))
    for c in s.fx:
        c.draw(surf)
    veil(surf, (0, 0, 0), 0.7 * seg(u, 2.0, 3.0))
    words(surf, "their arms were already gone.", 420, 25, (226, 220, 232), seg(u, 2.0, 2.6))


@scene(7.6, ("FALLING", "YORU"))
def sky(s, surf):
    """Up is down, and down is dinner."""
    t = s.t
    art(surf, "stages/hell_bg", CX, 0, h=H, anchor="midtop")
    veil(surf, (30, 6, 10), 0.45)
    k = seg(t, 0.4, 1.2) * (1 - seg(t, 5.2, 5.7))
    s.cue(0.4, SFX_CHARGE.play)
    glow(surf, CX, 180, 260 * k + 1, (255, 120, 80), 0.8 * k)
    if k > 0.05:
        prop(surf, "door", CX, 180, 270 * k, 0.12 * math.sin(t))
    u = max(0.0, t - 1.5) / 3.6
    y = 800 - 620 * min(1, u) ** 1.7
    if u < 1:
        r = 66 * (1 - 0.72 * min(1, u) ** 2)
        for i in range(5):
            pygame.draw.line(surf, (214, 190, 186), (CX - 40 + i * 20, y + r + 10), (CX - 40 + i * 20, y + r + 60 + 40 * (i % 2)), 2) if u > 0 else None
        pic(surf, "ASA", CX, y, r, u * 300)
        bubble(surf, "I don't want\nto fall...", 404, y - 40 if y > 330 else 290, 19, (CX + 40, y), min(1, max(0, t - 1.7) / 0.12) * (t < 4))
    art(surf, "falling_full", 92, 800 + 6 * math.sin(t * 2), h=430, rot=0)
    s.cue(5.6, SFX_HEAVY.play)
    s.cue(5.61, lambda: setattr(s, "shake", 12))
    veil(surf, (0, 0, 0), 0.6 * seg(t, 5.6, 6.0))
    words(surf, "bon appetit.", 470, 32, (240, 222, 214), seg(t, 5.9, 6.3))
