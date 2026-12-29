"""
The toolbox every fighter is built from.

Moves are little scripts: a method that does something, then `yield`s once per frame.
    def m_punch(self, e):            # e = the foe it was aimed at
        yield from self.wait(0.3)
        self.hit(e, 12)
`yield "roam"` keeps bouncing around while the move runs. Put move names in MOVES (one list per form).
"""
import math
import os
import random

import pygame

from . import registry
from .assets import get_avatar
from .audio import *
from .config import ARENA_RECT as AR, ASSET_DIR, HP_MULT, HP_GREEN, MEDUSA_PURPLE, WHITE
from .drawing import draw_ball_avatar, draw_dashed_circle
from .effects import FloatingPopup, Particle, SlashLineEffect
from .base import BaseFighter
from .juice import HitSpark, Shock, glow
from .names import NAMES
from .teams import SingleBossTeam
from .voices import speak

BLOOD = (196, 28, 40)
INK = (28, 20, 24)


# ---------------------------------------------------------------- pictures
def sprite(key, file, color, scale=1.5, name=None):
    """scale: how much bigger than its ball the picture is drawn."""
    registry.register_sprite(key, color, image=file, name=name)
    registry.SPRITES[key]["scale"] = scale


def fighter(key, title, color, cls, bar=None):
    """title = [(text, colour), ...]"""
    registry.register_roster(key, title, lambda side: SingleBossTeam(cls, side), bar_colors=bar)


_PIC = {}


def pic(surf, key, x, y, r, rot=0.0, flip=False, alpha=255):
    """Draw a character picture anywhere (summons, supers)."""
    r = max(6, int(r) // 2 * 2)
    rot = int(rot) // 4 * 4 % 360
    k = (key, r, rot, flip)
    img = _PIC.get(k)
    if img is None:
        if len(_PIC) > 420:
            _PIC.clear()
        img = get_avatar(key, r * 2)
        if img is None:
            pygame.draw.circle(surf, INK, (int(x), int(y)), r)
            return
        if flip:
            img = pygame.transform.flip(img, True, False)
        if rot:
            img = pygame.transform.rotate(img, rot)
        _PIC[k] = img
    if alpha < 255:
        img = img.copy()
        img.set_alpha(max(0, int(alpha)))
    surf.blit(img, img.get_rect(center=(int(x), int(y))))


_PROP = {}


def prop(surf, name, x, y, size, ang=0.0, flip=False, alpha=255):
    """A weapon/prop from assets/props, `size` px long, pointing at angle `ang` (radians)."""
    deg = int(-math.degrees(ang)) // 5 * 5 % 360
    k = (name, int(size) // 4 * 4, deg, flip)
    img = _PROP.get(k)
    if img is None:
        if len(_PROP) > 700:
            for q in [q for q in _PROP if len(q) == 4]:
                del _PROP[q]
        base = _PROP.get((name,))
        if base is None:
            base = _PROP[(name,)] = pygame.image.load(os.path.join(ASSET_DIR, "props", name + ".png")).convert_alpha()
        w, h = base.get_size()
        s = max(8, k[1]) / max(w, h)
        img = pygame.transform.smoothscale(base, (max(1, int(w * s)), max(1, int(h * s))))
        if flip:
            img = pygame.transform.flip(img, False, True)
        img = _PROP[k] = pygame.transform.rotate(img, deg)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(int(alpha))
    surf.blit(img, img.get_rect(center=(int(x), int(y))))


def chain(surf, x0, y0, x1, y1, size=16):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / (size * 0.72)))
    a = math.atan2(y1 - y0, x1 - x0)
    for i in range(n + 1):
        u = i / n
        prop(surf, "link", x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, size, a)


# ---------------------------------------------------------------- small helpers
def aim(a, b):
    return math.atan2(b.y - a.y, b.x - a.x)


def dist(a, b):
    return math.hypot(b.x - a.x, b.y - a.y)


def inside(x, y, m=20):
    return max(AR.left + m, min(AR.right - m, x)), max(AR.top + m, min(AR.bottom - m, y))


def edge_point(x, y, a, pad=60):
    """Where a line through x,y at angle a enters the arena (so things can come in from outside)."""
    d = 0
    while AR.inflate(pad, pad).collidepoint(x - math.cos(a) * d, y - math.sin(a) * d) and d < 1200:
        d += 12
    return x - math.cos(a) * d, y - math.sin(a) * d


def say(world, x, y, text, col=(255, 255, 255), size=18, life=1.0):
    world["popups"].append(FloatingPopup(x, y, text, col, INK, size, life))


class Clip:
    """A short sprite-sheet animation (explosion, blood)."""
    SHEETS = {"boom": ("explosion", 6, 3, 0.62), "blood": ("blood", 6, 1, 0.34), "smoke": ("smoke", 6, 3, 1.0)}
    _raw, _cut = {}, {}

    def __init__(self, kind, x, y, size, rot=0):
        f, self.cols, self.rows, self.dur = self.SHEETS[kind]
        self.kind, self.x, self.y, self.size, self.rot = kind, x, y, max(20, int(size) // 16 * 16), rot
        self.n, self.life = self.cols * self.rows, self.dur
        self.var = random.randrange(3) if kind == "blood" else 0

    def update(self, dt):
        self.life -= dt

    def frame(self, i):
        key = (self.kind, self.var, i, self.size, self.rot)
        img = self._cut.get(key)
        if img is None:
            if len(self._cut) > 900:
                self._cut.clear()
            sheet = self._raw.get(self.kind)
            if sheet is None:
                sheet = self._raw[self.kind] = pygame.image.load(os.path.join(ASSET_DIR, "fx", self.SHEETS[self.kind][0] + ".png")).convert_alpha()
            w = sheet.get_width() // self.cols
            img = sheet.subsurface((i % self.cols * w, (i // self.cols + self.var) * w, w, w))
            img = pygame.transform.smoothscale(img, (self.size, self.size))
            if self.rot:
                img = pygame.transform.rotate(img, self.rot)
            self._cut[key] = img
        return img

    def draw(self, surf):
        img = self.frame(max(0, min(self.n - 1, int((1 - self.life / self.dur) * self.n))))
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


class Bit:
    """Something that flies off and falls: a severed arm, a doll's head."""
    def __init__(self, key, x, y, r=20, up=260):
        self.key, self.x, self.y, self.r, self.life = key, x, y, r, 0.95
        self.vx, self.vy, self.rot, self.w = random.uniform(-190, 190), -random.uniform(up * 0.6, up), random.uniform(0, 360), random.uniform(-520, 520)

    def update(self, dt):
        self.life -= dt
        self.vy += 640 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rot += self.w * dt

    def draw(self, surf):
        pic(surf, self.key, self.x, self.y, self.r, self.rot, False, 255 * min(1, self.life / 0.25))


_BEAM = {}


def beam(surf, x0, y0, x1, y1, w, alpha=255):
    """A thick beam of energy from one point to another."""
    ln, a = max(20, int(math.hypot(x1 - x0, y1 - y0)) // 20 * 20), int(-math.degrees(math.atan2(y1 - y0, x1 - x0))) // 2 * 2 % 360
    k = (ln, int(w) // 6 * 6 + 6, a)
    img = _BEAM.get(k)
    if img is None:
        if len(_BEAM) > 60:
            _BEAM.clear()
        base = pygame.image.load(os.path.join(ASSET_DIR, "fx", "beam.png")).convert_alpha()
        img = _BEAM[k] = pygame.transform.rotate(pygame.transform.smoothscale(base, (ln, k[1])), a)
    img.set_alpha(int(alpha))
    surf.blit(img, img.get_rect(center=(int((x0 + x1) / 2), int((y0 + y1) / 2))))


DUST = (226, 218, 208)


def boom(world, x, y, r, col=(255, 170, 80), shake=8, sound=True):
    if sound:
        SFX_BOOM.play()
    world["shake"] = max(world["shake"], shake)
    if col[0] > 220 and 90 < col[1] < 215 and col[2] < 130:              # fire
        world["effects_top"].append(Clip("boom", x, y, min(460, r * 2.7), random.randrange(4) * 90))
    else:
        world["effects"].append(Shock(x, y, r, col))
        world["effects_top"].append(HitSpark(x, y, min(300, r * 1.9), "white", 0.36))


def splat(world, x, y, n=8, col=BLOOD, speed=220):
    if col == BLOOD:
        world["effects_top"].append(Clip("blood", x, y, min(190, 58 + n * 5), random.randrange(4) * 90))
        n //= 3
    for _ in range(n):
        world["particles"].append(Particle(x, y, col, speed))


def cut(world, x, y, a, ln=120, col=WHITE):
    c, s = math.cos(a) * ln / 2, math.sin(a) * ln / 2
    world["effects_top"].append(SlashLineEffect(x - c, y - s, x + c, y + s, col))


def area(owner, live, world, x, y, r, dmg, kb=0.0, daze=0.0, stun=0.0):
    """Hurt everyone in a circle. Returns who got hit."""
    got = []
    for e in live:
        d = math.hypot(e.x - x, e.y - y) or 1
        if e.alive and not e.in_air and d < r + e.radius * 0.7:
            if owner.hit(e, dmg, (e.x - x) / d * kb, (e.y - y) / d * kb, daze, stun):
                got.append(e)
    return got


# ---------------------------------------------------------------- things that live in the arena
class Shot:
    """Any projectile. pic = prop name. home = turn speed. burst = explosion radius when it lands."""
    def __init__(self, owner, x, y, a, speed, dmg, pic="bullet", size=30, r=10, life=2.0, home=0.0, kb=0.0, pierce=False, spin=0.0, burst=0, grav=None, done=None, target=None):
        self.owner, self.x, self.y = owner, x, y
        speed *= 0.93
        self.vx, self.vy = math.cos(a) * speed, math.sin(a) * speed
        self.dmg, self.pic, self.size, self.r, self.life = dmg, pic, size, r, life
        self.home, self.kb, self.pierce, self.spin, self.burst = home, kb, pierce, spin, burst
        self.done, self.target = done, target
        self.t, self.alive, self.got = 0.0, True, set()

    def update(self, dt, enemies, world):
        self.t += dt
        live = [e for e in enemies if e.alive]
        if self.home and live and getattr(self.owner, "blind", 0) <= 0:
            e = self.target if self.target is not None and self.target.alive else min(live, key=lambda e: dist(self, e))
            sp = math.hypot(self.vx, self.vy)
            a = math.atan2(self.vy, self.vx)
            d = (aim(self, e) - a + math.pi) % math.tau - math.pi
            a += max(-self.home * dt, min(self.home * dt, d))
            self.vx, self.vy = math.cos(a) * sp, math.sin(a) * sp
        self.x += self.vx * dt
        self.y += self.vy * dt
        for e in live:
            if e not in self.got and not e.in_air and math.hypot(e.x - self.x, e.y - self.y) < e.radius + self.r:
                self.got.add(e)
                if self.burst:
                    break
                a = math.atan2(self.vy, self.vx)
                if self.owner.hit(e, self.dmg, math.cos(a) * self.kb, math.sin(a) * self.kb) and self.done:
                    self.done(e)
                if not self.pierce:
                    self.alive = False
                    return
        if self.t > self.life or not AR.inflate(50, 50).collidepoint(self.x, self.y) or (self.burst and self.got):
            self.alive = False
            if self.burst:
                self.x, self.y = inside(self.x, self.y, 5)
                boom(world, self.x, self.y, self.burst, shake=5)
                area(self.owner, live, world, self.x, self.y, self.burst, self.dmg, self.kb)

    def draw(self, surf):
        prop(surf, self.pic, self.x, self.y, self.size, math.atan2(self.vy, self.vx) + self.t * self.spin)


class Mark:
    """A marked circle, then something lands on it. pic falls from the sky (None = nothing drawn)."""
    def __init__(self, owner, x, y, r, delay, dmg, pic=None, size=90, col=(255, 90, 80), kb=300, stun=0.0, daze=0.0, big=False, hold=0.0, done=None, flat=False):
        self.owner, self.r, self.delay, self.dmg = owner, r, delay * 1.15, dmg
        self.x, self.y = inside(x, y, 14)
        self.vx = self.vy = 0.0
        self.pic, self.size, self.col, self.kb, self.stun, self.daze, self.big, self.done, self.flat = pic, size, col, kb, stun, daze, big, done, flat
        self.t, self.alive, self.rest = 0.0, True, hold

    def update(self, dt, enemies, world):
        was = self.t
        self.t += dt
        if was < self.delay <= self.t:
            live = [e for e in enemies if e.alive]
            boom(world, self.x, self.y, self.r + 24, self.col, 12 if self.big else 5) if not self.flat else SFX_SLASH.play()
            got = area(self.owner, live, world, self.x, self.y, self.r, self.dmg, self.kb, self.daze, self.stun)
            if self.done:
                self.done(got)
        if self.t > self.delay + self.rest:
            self.alive = False

    def draw(self, surf):
        u = min(1.0, self.t / self.delay)
        p = (int(self.x), int(self.y))
        if u < 1:
            pygame.draw.circle(surf, self.col, p, int(self.r), 3)
            pygame.draw.circle(surf, self.col, p, max(2, int(self.r * u)), 1)
        if self.pic and u > 0.35:
            k = (1 - u) / 0.65
            prop(surf, self.pic, self.x, self.y - self.size * 0.42 - k * k * 520, self.size, 0 if self.pic in UPRIGHT else math.pi / 2)


class Cameo:
    """Somebody (or something) drops in, does a scripted thing and leaves. Not a target."""
    def __init__(self, owner, key, x, y, script, r=30, tag=None):
        self.owner, self.key, self.x, self.y, self.r, self.tag = owner, key, x, y, r, tag
        self.vx = self.vy = 0.0
        self.rot, self.flip, self.alpha, self.t, self.alive, self.over = 0.0, False, 255, 0.0, True, None
        self.live, self.dt, self.world = [], 0.0, None
        self.g = script(self)

    def update(self, dt, enemies, world):
        self.t += dt
        self.live, self.dt, self.world = sight(self.owner, [e for e in enemies if e.alive]), dt * 0.88, world
        if not self.live or not self.owner.alive:
            self.alive = False
            return
        try:
            next(self.g)
        except StopIteration:
            self.alive = False
            world["effects"].append(Shock(self.x, self.y, 46, (240, 230, 220), 0.25))

    def near(self):
        return min(self.live, key=lambda e: dist(self, e))

    def go(self, x, y, speed):
        a = math.atan2(y - self.y, x - self.x)
        d = math.hypot(x - self.x, y - self.y)
        s = min(d, speed * self.dt)
        self.x += math.cos(a) * s
        self.y += math.sin(a) * s
        return d - s

    def wait(self, t):
        while t > 0:
            t -= self.dt
            yield

    def draw(self, surf):
        if self.tag:                      # Makima's leash
            chain(surf, self.owner.x, self.owner.y, self.x, self.y, 14)
        pic(surf, self.key, self.x, self.y, self.r, self.rot, self.flip, self.alpha)
        if self.over:
            self.over(surf)


class Fall:
    speed = 60.0
    """Gravity picks a new "down" for one foe: it drops that way until it hits a wall."""
    def __init__(self, owner, e, dx, dy, dmg, done=None):
        self.owner, self.e, self.dx, self.dy, self.dmg, self.done = owner, e, dx, dy, dmg, done
        self.v, self.t, self.alive, self.x, self.y = self.speed, 0.0, True, e.x, e.y
        self.vx = self.vy = 0.0

    def update(self, dt, enemies, world):
        e = self.e
        self.t += dt
        if not e.alive or e.in_air or e.grabbed_by or self.t > 1.6:
            self.alive = False
            return
        self.v += 2300 * dt
        e.x += self.dx * self.v * dt
        e.y += self.dy * self.v * dt
        e.vx, e.vy = self.dx * e.base_speed, self.dy * e.base_speed
        e.spin, e.spin_sink, e.spin_at = e.spin + 620 * dt if hasattr(e, "spin") else 0.0, 0.0, world["time"]
        self.x, self.y = e.x, e.y
        r = e.radius
        if (self.dx < 0 and e.x <= AR.left + r + 1) or (self.dx > 0 and e.x >= AR.right - r - 1) or (self.dy < 0 and e.y <= AR.top + r + 1) or (self.dy > 0 and e.y >= AR.bottom - r - 1):
            e.clamp_to_walls()
            self.alive = False
            boom(world, e.x + self.dx * r, e.y + self.dy * r, 70, (230, 226, 216), 8)
            self.owner.hit(e, self.dmg)
            e.vx, e.vy = -self.dx * e.base_speed, -self.dy * e.base_speed
            if self.done:
                self.done(e)

    def draw(self, surf):
        for k in range(1, 5):
            pygame.draw.circle(surf, (236, 232, 222), (int(self.x - self.dx * k * 16), int(self.y - self.dy * k * 16)), max(2, 14 - k * 3), 2)


# ---------------------------------------------------------------- the fighter base
FIRE = {"REZE", "BOMB", "YORU", "ASA", "GUNFIEND"}      # whose blasts are real explosions
UPRIGHT = {"door", "cloche", "snowball", "tank", "flesh"}


TEMPO = 0.96          # how fast moves play out (1 = as written)
REST = 0.85           # everybody waits this much longer between moves
READY_T = 0.26         # everybody stops and gets ready for this long before a move


class Decoy:
    """What a blinded fighter thinks it sees: the right person in the wrong place."""
    def __init__(self, real):
        self.real, self.t = real, 0.0
        self.x, self.y, self.vx, self.vy = real.x, real.y, 0.0, 0.0
        self.move()

    def move(self):
        self.t = random.uniform(0.45, 0.9)
        self.x, self.y = random.uniform(AR.left + 40, AR.right - 40), random.uniform(AR.top + 40, AR.bottom - 40)

    def __getattr__(self, k):
        return getattr(self.__dict__["real"], k)

    def receive_damage(self, *a, **k):
        return False

    def nothing(self, *a, **k):
        return False

    apply_stun = apply_daze = apply_knockback = clamp_to_walls = nothing


def sight(owner, enemies):
    """The foes as `owner` sees them (decoys while it is blind)."""
    if getattr(owner, "blind", 0) <= 0:
        return enemies
    d = owner.__dict__.setdefault("decoys", {})
    return [d.setdefault(e, Decoy(e)) if not isinstance(e, Decoy) else e for e in enemies]


class Kit(BaseFighter):
    COLLIDE_STATES = {"ROAM"}
    QUICK = {}            # move -> its own get-ready time (moves that already have a slow start)
    MOVES = {}            # form (= sprite key) -> move names. Methods are called m_<name>(self, target).

    def __init__(self, key, x, y, hp, color, radius=29, speed=220.0, cd=2.2):
        super().__init__(key, x, y, hp / HP_MULT, color, radius, speed)
        self.cd_max, self.cd_timer = cd * REST, 0.0
        self.tag, self.tag_t, self.ready, self.next_move, self.grow = None, 0.0, 0.0, None, 1.0
        self.g, self.bag, self.last = None, [], None
        self.dt, self.world, self.foes, self.age = 0.0, None, [], 0.0
        self.face_t, self.z, self.ghost = 0.0, 0.0, []      # face timer, height above ground, afterimages
        self.spin = 0.0
        self.angle = 0.0                                    # which way a held weapon points

    # -- hooks
    def passive(self, dt):
        pass

    def dying(self):
        """HP just hit 0. Bring yourself back (set hp) and return True, or return False."""
        return False

    def under(self, surf):
        pass

    def over(self, surf):
        pass

    # -- engine
    def update(self, dt, enemies, world):
        if not self.alive:
            return
        self.dt, self.world, self.age = dt, world, self.age + dt
        self.foes = [e for e in enemies if e.alive]
        if self.blind > 0:
            self.foes = sight(self, self.foes)
            for d in self.foes:
                d.t -= dt
                if d.t <= 0:
                    d.move()
        self.tag_t -= dt
        self.ghost = [(x, y, k, l - dt) for x, y, k, l in self.ghost if l > dt]
        if self.face_t > 0:
            self.face_t -= dt
            if self.face_t <= 0:
                self.look = None
        if self.grabbed_by:
            self.stop()
            return
        self.passive(dt)
        if not self.alive:
            return
        if self.stun_timer > 0:
            self.stun_timer -= dt
            self.stop()
            return
        if not self.foes:
            self.stop()
            self.move_and_bounce(dt)
            return
        if self.g is not None:
            self.state = "MOVE"
            self.dt = dt * TEMPO
            if self.tag_t > 0:
                self.tag_t = max(self.tag_t, 0.35)       # the name stays up as long as the move lasts
            if self.ready > 0:                       # getting ready: you can see it coming
                self.ready -= dt
                self.move_and_bounce(dt * 0.3)
                return
            if self.next_move:
                self.g, self.next_move = self.next_move(self.near()), None
            try:
                if next(self.g) == "roam":
                    self.move_and_bounce(dt)
            except StopIteration:
                self.stop()
            self.clamp_to_walls()
            return
        self.move_and_bounce(dt)
        self.cd_timer += dt * self.cd_rate()
        if self.cd_timer >= self.cd_max:
            self.cd_timer = 0.0
            self.start(self.choose())

    def choose(self):
        """Shuffled bag: random, but everything gets used."""
        if not self.bag:
            self.bag = list(self.MOVES[self.type])
            random.shuffle(self.bag)
            if len(self.bag) > 1 and self.bag[-1] == self.last:
                self.bag.insert(0, self.bag.pop())
        self.last = self.bag.pop()
        return self.last

    def start(self, move):
        self.g, self.next_move = (_ for _ in ()), getattr(self, "m_" + move)
        self.ready = self.QUICK.get(move, READY_T)
        self.state = "MOVE"
        text = NAMES.get(type(self).__name__, {}).get(move)
        if text:
            self.tag, self.tag_t = text, 1.35
        key = self.team_ref.info["key"] if getattr(self, "team_ref", None) else self.type
        speak(key, move, 2.5) or random.random() < 0.3 and speak(key, "attack", 2.5)

    def stop(self):
        if self.g is not None:
            try:
                self.g.close()
            except ValueError:            # it hurt itself in the middle of its own move
                pass
            self.g = None
        if self.state == "MOVE":
            self.state = "ROAM"
        self.z = 0.0
        self.in_air = False
        self.next_move, self.grow = None, 1.0

    def become(self, key, color=None, speed=None, cd=None, radius=None):
        """Change form."""
        self.type, self.look, self.face_t, self.bag = key, None, 0.0, []
        self.color = color or self.color
        self.base_speed = speed or self.base_speed
        self.cd_max = cd * REST if cd else self.cd_max
        if radius:
            self.radius = int(radius * self.boss_scale)

    def receive_damage(self, amount, attacker, world):
        self.world = world
        got = super().receive_damage(amount, attacker, world)
        if got and self.hp <= 0:
            if self.dying():
                self.kb_vx = self.kb_vy = 0.0
                self.stun_timer = 0.0
            else:
                self.stop()
        return got

    # -- things moves use
    def near(self):
        return min(self.foes, key=lambda e: dist(self, e))

    def hit(self, e, dmg, kx=0.0, ky=0.0, daze=0.0, stun=0.0):
        if isinstance(e, Decoy):                     # blind: only connects if somebody really is there
            e = e.real
            if dist(self, e) > self.radius + e.radius + 34:
                return False
        if not e.alive or e.in_air or not e.receive_damage(dmg * self.dmg_mult, self, self.world):
            return False
        self.landed(e, dmg)
        if kx or ky:
            e.apply_knockback(kx, ky, self, wall_damage=math.hypot(kx, ky) > 650)
        if daze:
            e.apply_daze(daze)
        if stun and e.alive and "update" not in e.__dict__:
            e.apply_stun(stun, self.world)
        return True

    def landed(self, e, dmg):
        pass

    def heal(self, n, show=True):
        n = min(n, self.max_hp - self.hp)
        if n >= 0.5 and self.alive:
            self.hp += n
            if show and n >= 3:
                say(self.world, self.x, self.y - 40, f"+{int(n)}", HP_GREEN, 18)

    def face(self, key, t=0.6):
        self.look, self.face_t = key, t

    def say(self, text, col=WHITE, size=18):
        say(self.world, self.x, self.y - self.radius * 1.5 - 14, text, col, size, 1.1)

    def wait(self, t, roam=False):
        while t > 0:
            t -= self.dt
            yield "roam" if roam else None

    def windup(self, t, e=None):
        """Pull back a little before striking."""
        a = aim(self, e) if e else self.angle
        while t > 0:
            t -= self.dt
            if e and e.alive:
                a = self.angle = aim(self, e)
            self.x -= math.cos(a) * 36 * self.dt
            self.y -= math.sin(a) * 36 * self.dt
            yield

    def step(self, a, speed):
        self.x += math.cos(a) * speed * self.dt
        self.y += math.sin(a) * speed * self.dt

    def trail(self):
        if not self.ghost or math.hypot(self.x - self.ghost[-1][0], self.y - self.ghost[-1][1]) > 20:
            self.ghost.append((self.x, self.y, self.type, 0.22))

    def dash(self, a, speed, t, dmg, kb=0.0, reach=6, home=0.0, e=None, daze=0.0, stun=0.0, stop=False):
        """Charge at angle a. Hits everyone it touches once. Leaves self.struck behind."""
        got = self.struck = []
        while t > 0:
            t -= self.dt
            if home and e is not None and e.alive and e not in got:
                d = (aim(self, e) - a + math.pi) % math.tau - math.pi
                a += max(-home * self.dt, min(home * self.dt, d))
            self.angle = a
            self.trail()
            self.step(a, speed)
            for f in self.foes:
                if f not in got and f.alive and dist(self, f) < self.radius + f.radius + reach:
                    got.append(f)
                    self.hit(f, dmg, math.cos(a) * kb, math.sin(a) * kb, daze, stun)
                    if stop:
                        return
            if self.clamp_to_walls():
                return
            yield

    def leap(self, x, y, t, height=150):
        """Jump somewhere (can't be hit in the air)."""
        x0, y0, u = self.x, self.y, 0.0
        x, y = inside(x, y, self.radius)
        self.in_air = True
        while u < 1:
            u = min(1.0, u + self.dt / t)
            self.x, self.y, self.z = x0 + (x - x0) * u, y0 + (y - y0) * u, math.sin(u * math.pi) * height
            yield
        self.z, self.in_air = 0.0, False

    def shoot(self, a, speed, dmg, **k):
        s = Shot(self, self.x + math.cos(a) * self.radius, self.y + math.sin(a) * self.radius, a, speed, dmg, **k)
        self.world["projectiles"].append(s)
        return s

    def mark(self, x, y, r, delay, dmg, **k):
        m = Mark(self, x, y, r, delay, dmg, **k)
        self.world["floor"].append(m)
        return m

    def summon(self, key, x, y, script, **k):
        c = Cameo(self, key, x, y, script, **k)
        self.world["hazards"].append(c)
        return c

    def blast(self, x, y, r, dmg, kb=500, **k):
        boom(self.world, x, y, r, (255, 170, 80) if self.type in FIRE else DUST)
        return area(self, self.foes, self.world, x, y, r, dmg, kb, **k)

    def points_right(self):
        return self.look == "MAKIMA_BANG" and any(f.alive for f in self.foes) and self.near().x > self.x

    # -- drawing
    def draw(self, surf, enemies):
        if not self.alive:
            return
        for x, y, k, l in self.ghost:
            pic(surf, k, x, y, self.radius, 0, False, 90 * l / 0.22)
        self.under(surf)
        if self.z > 4:
            pygame.draw.ellipse(surf, (60, 44, 48), (self.x - 20, self.y + self.radius * 0.7, 40, 12))
        if self.points_right():                 # this pose is drawn pointing left
            pic(surf, self.look, self.x, self.y - self.z, self.radius, 0, True)
        else:
            draw_ball_avatar(surf, self.type, int(self.x), int(self.y - self.z), int(self.radius * self.grow))
        if self.ready > 0 and self.next_move:
            u = 1 - self.ready / max(0.01, self.QUICK.get(self.last, READY_T))
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), int(self.radius * (2.5 - 1.0 * min(1, max(0, u)))), 2)
        self.over(surf)
        if self.stun_timer > 0:
            draw_dashed_circle(surf, MEDUSA_PURPLE, (int(self.x), int(self.y)), self.radius + 8, 3, 16)
