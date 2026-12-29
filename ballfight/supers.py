"""
SUPERS. Every team fills a SUPER bar by dealing/taking damage and grabbing coins; when it is full the
fight freezes for a cut-in and the fighter unleashes one of the moves below.

Add one for a new character:  @super_move("KEY", "NAME", "tag line")  on a Super subclass.
"""
import math
import random

import pygame

from .config import ARENA_RECT, WIDTH, HEIGHT, WHITE
from .audio import *
from .fonts import get_font, fit_font
from .juice import charge, glow, outlined
from .kit import aim, area, boom, chain, cut, dist, inside, pic, prop, say, splat, Mark, Shot, Fall, Cameo, INK, BLOOD
from .stages import FULL
from .voices import speak

SUPERS = {}
CUTIN = 1.25


def super_move(key, name, tag):
    def deco(cls):
        SUPERS[key] = cls
        cls.title, cls.tag = name, tag
        return cls
    return deco


class Super:
    dur, dim = 3.0, 0.62

    def __init__(self, team, caster):
        self.team, self.owner = team, caster
        self.t, self.alive, self.held, self.caught = 0.0, True, [], []

    # -- control helpers
    def hold(self, *fighters, armor=0.35, hidden=False):
        """Take over these balls: their own AI is paused until the super ends."""
        for f in fighters:
            f.update = lambda *a, **k: None
            f.armor, f.hidden = armor, hidden
            f.stun_timer = 0.0
            f.kb_vx = f.kb_vy = 0.0
            self.held.append(f)

    def catch(self, foes):
        """Freeze these foes so the super can carry them around (they still take normal damage)."""
        for e in foes:
            if e.alive and e.core and not e.in_air and not e.grabbed_by and not e.hidden and "update" not in e.__dict__:
                e.update = lambda *a, **k: None
                e.kb_vx = e.kb_vy = 0.0
                self.caught.append(e)

    def release(self, world):
        for e in self.caught:
            e.__dict__.pop("update", None)
            e.clamp_to_walls()
        self.caught = []
        for f in self.held:
            f.__dict__.pop("update", None)
            f.armor, f.hidden = 1.0, False
            f.clamp_to_walls()
        self.held = []
        if world.get("super") is self:
            world["super"] = None

    def hit(self, e, dmg, world, kx=0.0, ky=0.0, daze=0.0):
        if e.alive and not e.in_air and e.receive_damage(dmg, self.owner, world):
            if kx or ky:
                e.apply_knockback(kx, ky, self.owner, wall_damage=True)
            if daze:
                e.apply_daze(daze)
            return True
        return False

    # -- engine
    def update(self, dt, enemies, world):
        self.t += dt
        live = [e for e in enemies if e.alive]
        if self.t >= self.dur or not self.owner.alive or not live:
            self.finish(live, world)
            self.release(world)
            self.alive = False
            return
        self.tick(dt, live, world)

    def start(self, enemies, world):
        pass

    def tick(self, dt, live, world):
        pass

    def finish(self, live, world):
        pass

    def draw(self, surf):
        pass

    def near(self, live, x=None, y=None):
        x, y = (self.owner.x, self.owner.y) if x is None else (x, y)
        return min(live, key=lambda e: math.hypot(e.x - x, e.y - y))


class Act(Super):
    """A super written as a script (see kit.py). self.o = the fighter, self.live = foes, self.dt = frame time."""
    dur, hidden, armor = 99.0, False, 0.3
    mult = 1.0            # fine-tunes the damage of the whole super

    def start(self, enemies, world):
        self.o, self.world, self.live, self.dt = self.owner, world, [e for e in enemies if e.alive], 0.0
        self.o.stop()
        self.o.dmg_mult *= self.mult
        self.o.world, self.o.foes = world, self.live
        self.hold(self.o, armor=self.armor)
        self.size, self.rot, self.lift, self.show = 1.0, 0.0, 0.0, True      # how the fighter is drawn
        self.g = self.script(self.o, world)

    def tick(self, dt, live, world):
        self.dt, self.live, self.o.foes, self.o.dt = dt, live, live, dt
        try:
            next(self.g)
        except StopIteration:
            self.dur = self.t

    def release(self, world):
        super().release(world)
        self.o.look, self.o.z, self.o.in_air = None, 0.0, False
        self.o.dmg_mult /= self.mult

    def wait(self, t):
        while t > 0:
            t -= self.dt
            yield

    def foe(self):
        return self.near(self.live)

    def any(self):
        return random.choice(self.live)

    def move(self, x, y, k=8):
        self.o.x += (x - self.o.x) * min(1, k * self.dt)
        self.o.y += (y - self.o.y) * min(1, k * self.dt)
        self.o.clamp_to_walls()

    def paint(self, surf):
        """Drawn behind the fighter."""

    def paint_top(self, surf):
        pass

    def draw(self, surf):
        clip = surf.get_clip()
        surf.set_clip(FULL)
        self.paint(surf)
        if self.show and self.o.alive:
            pic(surf, self.o.look or self.o.type, self.o.x, self.o.y - self.lift, self.o.radius * 1.12 * self.size, self.rot, self.o.points_right())
        self.paint_top(surf)
        surf.set_clip(clip)


# ================================================================ triggering + cut-in
READY = {"ROAM"}
FULLBODY = {}          # sprite key -> key of a bigger pose for the cut-in


def ready_caster(t, world):
    """The ball that could fire this team's super right now, or None."""
    return next((f for f in t.fighters if f.core and f.alive and not f.in_air and not f.grabbed_by and f.stun_timer <= 0 and f.blind <= 0 and f.state in READY), None)


def step_supers(world, teams, dt, sides=()):
    """Charge bars; fire a super when one is full. Returns True if a cut-in just started."""
    if world.get("demo"):
        return
    if world.get("super"):
        return
    for t in teams:
        charge(t, 1.1 * dt * world.get("charge", 1.0))
    for t in random.sample(teams, len(teams)):
        cls = SUPERS.get(t.info["key"])
        if t.meter < 100 or cls is None:
            continue
        if world.get("mode") == "2v2":
            from .combos import try_combo
            if try_combo(world, t, sides):
                return
        caster = ready_caster(t, world)
        if caster is None:
            continue
        launch(world, t, caster, cls)
        return


def launch(world, team, caster, cls):
    team.meter = 0.0
    team.stats["supers"] += 1
    s = cls(team, caster)
    world["super"] = s
    world["cutin"] = {"t": 0.0, "s": s, "bg": None}
    cam = world.get("cam")
    if cam:
        cam.focus(caster.x, caster.y, 1.18, 0.3)
    speak(team.info["key"], "super")
    SFX_SUPER.play()


def step_cutin(world, dt, foes):
    c = world["cutin"]
    c["t"] += dt
    if c["t"] >= CUTIN:
        world["cutin"] = None
        c["s"].start(foes, world)
        world["hazards"].insert(0, c["s"])
        SFX_BOOM.play()
        world["shake"] = max(world["shake"], 9)
        if world.get("cam"):
            world["cam"].flash = 0.18


def draw_cutin(surf, world):
    c = world["cutin"]
    t, s = c["t"], c["s"]
    o = s.owner
    col = tuple(o.color[:3])
    dark = tuple(int(v * 0.42) for v in col)
    k_in = min(1.0, t / 0.18)
    k_out = min(1.0, max(0.0, CUTIN - t) / 0.16)
    k = 1 - (1 - min(k_in, k_out)) ** 3
    shade = pygame.Surface((WIDTH, HEIGHT))
    shade.set_alpha(int(170 * k))
    surf.blit(shade, (0, 0))
    cy, h = FULL.centery - 10, int(270 * k)
    if h < 8:
        return
    skew = 54
    top = [(0, cy - h // 2 + skew), (WIDTH, cy - h // 2 - skew)]
    bot = [(WIDTH, cy + h // 2 - skew), (0, cy + h // 2 + skew)]
    poly = top + bot
    y0 = min(p[1] for p in poly)
    band = pygame.Surface((WIDTH, h + skew * 2), pygame.SRCALPHA)
    loc = [(x, y - y0) for x, y in poly]
    pygame.draw.polygon(band, col, loc)
    for i in range(26):    # speed lines streaking past
        yy = (i * 61) % (h + skew * 2)
        ln = 90 + (i * 83) % 200
        x = WIDTH + 200 - ((t * 2300 + i * 211) % (WIDTH + 520))
        pygame.draw.line(band, tuple(int(v + (255 - v) * (0.35 + 0.35 * (i % 2))) for v in col), (x, yy), (x + ln, yy - ln * 0.2), 2 + i % 4)
    pygame.draw.polygon(band, dark, [(0, loc[0][1]), (WIDTH * 0.0, loc[3][1]), (WIDTH * 0.16, loc[3][1]), (WIDTH * 0.42, loc[0][1] - 40)])
    m = pygame.Surface(band.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(m, (255, 255, 255, 255), loc)
    band.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(band, (0, y0))
    for a, b in ((top, 1), (bot, -1)):
        pygame.draw.line(surf, WHITE, a[0], a[1], 7)
        pygame.draw.line(surf, (255, 222, 110), (a[0][0], a[0][1] - 9 * b), (a[1][0], a[1][1] - 9 * b), 4)
    # portrait slides in and keeps drifting
    slide = (1 - (1 - k_in) ** 3)
    px = -160 + 296 * slide + t * 16
    if k_out < 1:
        px += (1 - k_out) * 500
    pair = getattr(s, "is_combo", False)
    if pair:
        types = [f.type for f in (s.a, s.b)]
    else:
        types = [getattr(s, "poster", None) or o.type]
    for i, ty in enumerate(reversed(types)):
        j = len(types) - 1 - i
        pic(surf, FULLBODY.get(ty, ty), px + j * 78, cy + 10 - j * 34, 112 if len(types) == 1 else 84, math.sin(t * 9) * 3)
    if "txt" not in c:
        c["txt"] = pygame.transform.rotozoom(outlined(s.title, fit_font(s.title, 258, 46, 18), WHITE, (36, 22, 26), 5), 11, 1)
        c["sub"] = pygame.transform.rotozoom(outlined(s.tag, fit_font(s.tag, 240, 19, 11), (255, 234, 150), (36, 22, 26), 3), 11, 1)
        c["lab"] = pygame.transform.rotozoom(outlined("TEAM COMBO!" if pair else "SUPER!", get_font(26), (255, 214, 90), (36, 22, 26), 4), 11, 1)
    tx = WIDTH + 260 - (260 + WIDTH - 402) * min(1.0, max(0.0, t - 0.08) / 0.2) - t * 10
    if k_out == 1.0:
        surf.blit(c["lab"], c["lab"].get_rect(center=(tx - 40, cy - 66)))
        surf.blit(c["txt"], c["txt"].get_rect(center=(tx, cy - 22)))
        surf.blit(c["sub"], c["sub"].get_rect(center=(tx + 14, cy + 36)))


from . import super_moves  # noqa: E402,F401  (fills SUPERS)
