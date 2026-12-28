"""
TEAM COMBOS (2v2 only). Certain pairs on the same side share a joint super: when one of them has a full SUPER bar
and the partner has at least half, both bars are spent on one bigger move.

Add one:  @combo("KEY_A", "KEY_B", "NAME", "tag line")  on a Combo subclass (self.a = KEY_A's ball, self.b = KEY_B's).
"""
import math
import random

import pygame

from .audio import *
from .config import ARENA_RECT as AR, WHITE
from .fighters.aki import fox_bite
from .fighters.darkness import Line, disarm, shade
from .fighters.himeno import Swat, hand
from .fighters.santa import DOLLS
from .juice import Shock
from .kit import BLOOD, Bit, Fall, Mark, Shot, Cameo, aim, area, boom, chain, cut, dist, inside, pic, prop, say, splat
from .stages import FULL
from .supers import READY, Super, launch

COMBOS = {}          # frozenset of two roster keys -> class
PARTNER_NEEDS = 50   # SUPER the partner must have


def combo(a, b, name, tag):
    def deco(cls):
        cls.keys, cls.title, cls.tag = (a, b), name, tag
        COMBOS[frozenset((a, b))] = cls
        return cls
    return deco


def combo_for(a, b):
    return COMBOS.get(frozenset((a, b))) if a != b else None


def partners(key):
    """-> [(partner key, combo class)] for the Character Journal."""
    return [(next(k for k in pair if k != key), cls) for pair, cls in COMBOS.items() if key in pair]


def _caster(team, world):
    if any(f.core and f.alive and f.grabbed_by for f in team.fighters):
        return None
    return next((f for f in team.fighters if f.core and f.alive and not f.in_air and f.stun_timer <= 0 and f.blind <= 0 and f.state in READY), None)


def try_combo(world, team, sides):
    """team has a full bar. Fires its joint super if the partner is ready too."""
    side = next((s for s in sides if team in getattr(s, "subs", ())), None)
    if side is None or len(side.subs) != 2:
        return False
    mate = side.subs[1] if side.subs[0] is team else side.subs[0]
    cls = combo_for(team.info["key"], mate.info["key"])
    if cls is None or mate.meter < PARTNER_NEEDS:
        return False
    c1, c2 = _caster(team, world), _caster(mate, world)
    if c1 is None or c2 is None:
        return False
    mate.meter = 0.0
    launch(world, team, c1, cls)
    s = world["super"]
    s.team2, s.partner = mate, c2
    first = team.info["key"] == cls.keys[0]
    s.a, s.b = (c1, c2) if first else (c2, c1)
    s.ta, s.tb = (team, mate) if first else (mate, team)
    for t in (team, mate):
        t.stats["combos"] = t.stats.get("combos", 0) + 1
    return True


class Combo(Super):
    """A joint super, written as a script like the solo ones (Act in supers.py)."""
    dur, dim, is_combo = 99.0, 0.6, True

    def start(self, enemies, world):
        self.crew = [f for t in (self.ta, self.tb) for f in t.fighters if f.alive and f.core]
        self.world, self.dt, self.live = world, 0.0, [e for e in enemies if e.alive]
        for f in self.crew:
            f.stop()
            f.world, f.foes = world, self.live
        self.hold(*self.crew, armor=0.25)
        self.lift = {}                       # fighter -> how high it is drawn
        self.big = {}
        self.g = self.script(self.a, self.b, world)

    def update(self, dt, enemies, world):
        if not self.owner.alive:          # the partner can finish the job
            self.owner = next((f for f in self.crew if f.alive), self.owner)
        if not self.owner.alive:
            self.release(world)
            self.alive = False
            return
        super().update(dt, enemies, world)

    def tick(self, dt, live, world):
        self.dt, self.live = dt, live
        for f in self.crew:
            f.foes, f.dt = live, dt
            f.ghost = [(x, y, k, l - dt) for x, y, k, l in f.ghost if l > dt]
        try:
            next(self.g)
        except StopIteration:
            self.dur = self.t

    def release(self, world):
        super().release(world)
        for f in self.crew:
            f.look = None

    def wait(self, t):
        while t > 0:
            t -= self.dt
            yield

    def foe(self, x=None, y=None):
        return self.near(self.live, x, y)

    def any(self):
        return random.choice(self.live)

    def go(self, f, x, y, k=8):
        f.x += (x - f.x) * min(1, k * self.dt)
        f.y += (y - f.y) * min(1, k * self.dt)
        f.clamp_to_walls()

    def paint(self, surf):
        pass

    def paint_top(self, surf):
        pass

    def draw(self, surf):
        self.paint(surf)
        for f in self.crew:
            for x, y, k, l in f.ghost:
                pic(surf, k, x, y, f.radius, 0, False, 90 * l / 0.22)
            if f.alive and self.lift.get(f) is not False:
                pic(surf, f.look or f.type, f.x, f.y - self.lift.get(f, 0.0), f.radius * 1.1 * self.big.get(f, 1.0), 0, f.points_right())
        self.paint_top(surf)


@combo("DENJI", "POWER", "WRECKING BALL", "it was MY idea!")
class WreckingBall(Combo):
    """Denji hooks a chain on Power and swings her (and her hammer) around his head. Then he lets go."""
    r, a_ = None, 0.0

    def script(self, d, p, w):
        self.r, self.a_, got = 40.0, aim(d, p), {}
        say(w, p.x, p.y - 50, "WHAT ARE YOU DOING?!", (255, 190, 120), 18)
        t = 0.0
        while t < 2.6:
            t += self.dt
            self.r += (min(185, 60 + t * 90) - self.r) * min(1, 6 * self.dt)
            self.a_ += (5.5 + t * 2.4) * self.dt
            e = self.foe(d.x, d.y)
            a = aim(d, e)
            d.x += math.cos(a) * 130 * self.dt
            d.y += math.sin(a) * 130 * self.dt
            d.clamp_to_walls()
            p.x, p.y = d.x + math.cos(self.a_) * self.r, d.y + math.sin(self.a_) * self.r
            p.trail()
            p.clamp_to_walls()
            for f in self.live:
                if dist(p, f) < f.radius + 50 and self.t - got.get(f, -9) > 0.3:
                    got[f] = self.t
                    p.hit(f, 8, math.cos(self.a_ + 1.57) * 520, math.sin(self.a_ + 1.57) * 520)
            if int(t * 4) != int((t - self.dt) * 4):
                SFX_REV.play()
            yield
        e = self.foe(p.x, p.y)
        say(w, d.x, d.y - 50, "GO LONG!", (255, 210, 110), 24)
        self.r, u, x0, y0 = None, 0.0, p.x, p.y
        while u < 1:
            u = min(1.0, u + self.dt / 0.5)
            p.x, p.y = x0 + (e.x - x0) * u, y0 + (e.y - y0) * u
            self.lift[p] = math.sin(u * math.pi) * 200
            self.big[p] = 1 + math.sin(u * math.pi) * 0.7
            yield
        p.clamp_to_walls()
        boom(w, p.x, p.y, 240, (200, 40, 44), 18)
        area(p, self.live, w, p.x, p.y, 135, 34, 1100, 0.5)
        splat(w, p.x, p.y, 28)
        yield from self.wait(0.25)

    def paint(self, surf):
        if self.r:
            chain(surf, self.a.x, self.a.y, self.b.x, self.b.y, 18)

    def paint_top(self, surf):
        p = self.b
        a = self.a_ + 0.5 if self.r else math.pi / 2
        y = p.y - self.lift.get(p, 0)
        prop(surf, "blood_hammer", p.x + math.cos(a) * 50, y + math.sin(a) * 50, 112, a)


@combo("DENJI", "REZE", "NIGHT SWIM", "you jump, i explode")
class NightSwim(Combo):
    """Reze is the cannon. Denji is the cannonball."""
    def script(self, d, r, w):
        if r.type == "REZE":
            r.become("BOMB", (96, 110, 150), 265.0, 1.3, 26)
        for i in range(6):
            t = 0.0
            while t < 0.16:                      # she grabs him...
                t += self.dt
                self.go(r, d.x - 26, d.y, 24)
                yield
            e = self.any()
            a = aim(d, e)
            boom(w, r.x, r.y, 105, shake=9)
            area(r, self.live, w, r.x, r.y, 80, 5, 300)
            SFX_REV.play()
            got, t = set(), 0.0
            while t < 0.4:                       # ...and he goes
                t += self.dt
                d.x += math.cos(a) * 1350 * self.dt
                d.y += math.sin(a) * 1350 * self.dt
                d.trail()
                for f in self.live:
                    if f not in got and dist(d, f) < d.radius + f.radius + 14:
                        got.add(f)
                        d.hit(f, 9, math.cos(a) * 420, math.sin(a) * 420)
                        cut(w, f.x, f.y, a + 1.4, 140, (255, 190, 100))
                if d.clamp_to_walls():
                    break
                yield
        e = self.foe(d.x, d.y)
        t = 0.0
        while t < 0.45:
            t += self.dt
            self.go(d, e.x - 70, e.y, 11)
            self.go(r, e.x + 70, e.y, 11)
            yield
        x, y = (d.x + r.x) / 2, (d.y + r.y) / 2
        boom(w, x, y, 300, shake=19)
        for f in (d, r):
            area(f, self.live, w, x, y, 145, 15, 700)
        yield from self.wait(0.25)


@combo("MAKIMA", "QUANXI", "ONE ORDER", "kill them, please.")
class OneOrder(Combo):
    u = 0.0

    """Makima chains everyone up. Quanxi does the rest."""
    def script(self, m, q, w):
        m.look, self.u = "MAKIMA_HANDS", 0.0
        self.catch(self.live)
        self.tied = list(self.caught)
        while self.u < 1:
            self.u += self.dt / 0.4
            self.go(m, AR.centerx, AR.top + 100, 6)
            yield
        self.u, t = 1.0, 0.0
        while t < 0.45:                           # reels them into the middle
            t += self.dt
            for i, e in enumerate(self.tied):
                a = i * math.tau / max(1, len(self.tied))
                r = 0 if len(self.tied) == 1 else 90
                e.x += (AR.centerx + math.cos(a) * r - e.x) * min(1, 8 * self.dt)
                e.y += (AR.centery + 60 + math.sin(a) * r - e.y) * min(1, 8 * self.dt)
            yield
        for i in range(14):
            e = self.any()
            a = random.uniform(0, math.tau)
            q.ghost.append((q.x, q.y, q.type, 0.22))
            q.x, q.y = inside(e.x + math.cos(a) * 92, e.y + math.sin(a) * 92, q.radius)
            cut(w, e.x, e.y, a + 1.3, 190)
            SFX_SLASH.play()
            q.hit(e, 3.6)
            yield from self.wait(max(0.06, 0.17 - i * 0.01))
        m.look, self.u = "MAKIMA_BANG", 0.0
        self.go(q, m.x + 80, m.y + 10, 99)
        yield from self.wait(0.4)
        say(w, m.x, m.y - 60, "good.", WHITE, 26)
        for e in list(self.live):
            for j in range(4):
                cut(w, e.x, e.y, j * 0.8, 240, (255, 200, 200))
            boom(w, e.x, e.y, 120, (255, 70, 70), 15)
            splat(w, e.x, e.y, 22)
            m.hit(e, 24, (e.x - m.x) * 3, (e.y - m.y) * 3)
        yield from self.wait(0.25)

    def paint(self, surf):
        for e in getattr(self, "tied", ()):
            if self.u > 0 and e.alive:
                u = min(1, self.u)
                chain(surf, self.a.x, self.a.y, self.a.x + (e.x - self.a.x) * u, self.a.y + (e.y - self.a.y) * u, 18)


@combo("YORU", "FALLING", "WAR À LA CARTE", "served from above")
class WarMenu(Combo):
    """The Falling Devil decides where down is. Yoru decides what falls."""
    def script(self, y, f, w):
        for i, (dx, dy) in enumerate(((0, 1), (0, -1), (0, 1))):
            say(w, AR.centerx, AR.centery, "down." if dy > 0 else "up.", (245, 236, 220), 26)
            for e in self.live:
                w["hazards"].append(Fall(f, e, dx, dy, 8))
            t, n = 0.0, 0.0
            while t < 0.95:
                t += self.dt
                n -= self.dt
                self.go(y, AR.left + 70, AR.centery, 6)
                self.go(f, AR.right - 80, AR.centery, 6)
                if n <= 0:
                    n = 0.11
                    e = self.any()
                    w["floor"].append(Mark(y, e.x + random.uniform(-70, 70), e.y + random.uniform(-50, 50), 42, 0.45, 5.5, pic=random.choice(("missile", "shell", "cleaver", "grenade", "knife")), size=82, col=(255, 150, 90), kb=120))
                yield
        e = self.foe(AR.centerx, AR.centery)
        m = Mark(y, e.x, e.y, 135, 0.8, 32, pic="tank", size=230, col=(255, 110, 70), kb=1100, big=True, daze=0.6)
        w["floor"].append(m)
        say(w, y.x + 30, y.y - 56, "TANK.", (255, 200, 140), 28)
        yield from self.wait(1.0)


@combo("AKI", "QUANXI", "CLEAN CUT", "professionals")
class CleanCut(Combo):
    """They pass each other through the target, over and over, without saying a word."""
    def script(self, k, q, w):
        self.c = self.any()
        for i in range(7):
            e = self.c if self.c.alive and self.c in self.live else self.any()
            self.c = e
            a = i * 0.9
            t = 0.0
            p = [(k, k.x, k.y, a), (q, q.x, q.y, a + math.pi)]
            while t < 0.13:
                t += self.dt
                for f, x0, y0, b in p:
                    u = min(1, t / 0.13)
                    f.x, f.y = inside(x0 + (e.x + math.cos(b) * 135 - x0) * u, y0 + (e.y + math.sin(b) * 135 - y0) * u, f.radius)
                    f.trail()
                yield
            for f, _, _, b in p:
                f.hit(e, 5)
                cut(w, e.x, e.y, b + 0.35 * (1 if f is k else -1), 230)
            for g in self.live:
                if g is not e and dist(g, e) < 120:
                    q.hit(g, 5)
            SFX_SLASH.play()
            yield from self.wait(0.13)
        e = self.c if self.c in self.live else self.any()
        say(w, k.x, k.y - 56, "KON.", (255, 190, 120), 30)
        w["hazards"].append(fox_bite(k, e.x, e.y, 32, 0.55, 118))
        yield from self.wait(0.9)

    def paint_top(self, surf):
        for f in (self.a, self.b):
            if f.alive:
                a = aim(f, self.c) if hasattr(self, "c") else 0
                prop(surf, "katana", f.x + math.cos(a) * 46, f.y + math.sin(a) * 46, 92, a)


@combo("AKI", "POWER", "HAYAKAWA FAMILY", "be home by dinner")
class Family(Combo):
    """A snowball fight. All three of them."""
    def script(self, k, p, w):
        dj = self.dj = [AR.centerx, AR.bottom + 40]
        t, n, i = 0.0, 0.5, 0
        spots = ((AR.left + 60, AR.top + 90), (AR.right - 60, AR.top + 90), (AR.centerx, AR.bottom - 60))
        while t < 3.0:
            t += self.dt
            n -= self.dt
            self.go(k, *spots[0], 6)
            self.go(p, *spots[1], 6)
            dj[1] += (spots[2][1] - dj[1]) * min(1, 6 * self.dt)
            for f, ph in ((k, 0), (p, 2)):
                self.lift[f] = abs(math.sin(t * 7 + ph)) * 10
            if n <= 0:
                n, i = 0.075, i + 1
                e = self.any()
                x, y = ((k.x, k.y), (p.x, p.y), dj)[i % 3]
                a = math.atan2(e.y + e.vy * 0.2 - y, e.x + e.vx * 0.2 - x) + random.uniform(-0.15, 0.15)
                w["projectiles"].append(Shot((k, p)[i % 2], x, y, a, 700, 4.6, "snowball", 26 + i % 3 * 5, 13, kb=110))
                SFX_WHOOSH.play()
            yield
        e = self.foe(AR.centerx, AR.centery)
        w["floor"].append(Mark(p, e.x, e.y, 135, 0.7, 27, pic="snowball", size=240, col=(220, 236, 255), kb=1000, big=True))
        yield from self.wait(0.9)

    def paint(self, surf):
        for i in range(30):
            x = FULL.left + (i * 97 + math.sin(self.t + i) * 30) % FULL.width
            y = FULL.top + (i * 53 + self.t * (60 + i % 5 * 20)) % FULL.height
            pygame.draw.circle(surf, WHITE, (int(x), int(y)), 2 + i % 3)
        if hasattr(self, "dj"):
            pic(surf, "DENJI", self.dj[0], self.dj[1] - abs(math.sin(self.t * 7 + 1)) * 10, 31)

@combo("HIMENO", "AKI", "EASY REVENGE!", "hold it down for me, Aki")
class EasyRevenge(Combo):
    """The Ghost holds everyone still. Aki takes his time."""
    dim = 0.7

    def script(self, h, k, w):
        self.held_, self.sw = [], None
        say(w, h.x, h.y - 54, "Ghost!", (180, 220, 230), 22)
        for e in self.live:
            w["hazards"].append(Swat(h, *inside(e.x + e.vx * 0.35, e.y + e.vy * 0.35), random.uniform(0, 6.2), 0.35, 8, 46, 0))
        yield from self.wait(0.5)
        self.catch(self.live)
        self.held_ = list(self.caught)
        t = 0.0
        while t < 0.3:
            t += self.dt
            self.go(h, AR.centerx, AR.bottom - 80, 8)
            yield
        for i in range(8):
            e = self.held_[i % len(self.held_)] if self.held_ else self.any()
            if not e.alive:
                e = self.any()
            a = random.uniform(0, math.tau)
            x0, y0 = k.x, k.y
            x1, y1 = inside(e.x + math.cos(a) * 84, e.y + math.sin(a) * 84, k.radius)
            t = 0.0
            self.sw = a + math.pi
            while t < 0.1:
                t += self.dt
                u = min(1, t / 0.1)
                k.x, k.y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                k.trail()
                yield
            k.hit(e, 6)
            cut(w, e.x, e.y, a + 1.2, 190)
            SFX_SLASH.play()
            yield from self.wait(0.07)
        say(w, k.x, k.y - 54, "KON.", (255, 190, 120), 30)
        for e in list(self.live)[:3]:
            w["hazards"].append(fox_bite(k, e.x, e.y, 25, 0.5, 96))
        yield from self.wait(0.85)

    def paint_top(self, surf):
        for e in getattr(self, "held_", ()):
            if e.alive:
                for a in (0.4, math.pi - 0.4):
                    hand(surf, e.x, e.y, a, 36, 200)
        if getattr(self, "sw", None) is not None and self.b.alive:
            prop(surf, "katana", self.b.x + math.cos(self.sw) * 38, self.b.y + math.sin(self.sw) * 38, 80, self.sw)


@combo("DARKNESS", "SANTA", "TRIP TO HELL", "bring everyone. all of them.")
class TripToHell(Combo):
    """Santa sends the whole fight to hell, and the owner is home."""
    dim = 0.93

    def script(self, d, s, w):
        self.doors, self.hid = 0.0, True
        say(w, s.x, s.y - 54, "Hell Devil. All of us.", (240, 170, 150), 20)
        self.lift[d] = False
        t = 0.0
        while t < 0.9:
            t += self.dt
            self.doors = t / 0.9
            self.go(s, AR.centerx, AR.bottom - 80, 7)
            yield
        for e in list(self.live):
            w["hazards"].append(Fall(s, e, 0, 1, 12))
        yield from self.wait(0.6)
        self.lift[d], self.big[d] = 0.0, 1.7
        d.x, d.y = AR.centerx, AR.centery - 90
        for e in list(self.live):
            disarm(d, e, w, 15, 6.0)
        yield from self.wait(0.45)
        for i in range(10):
            e = self.any()
            w["floor"].append(Line(d, e.x + e.vx * 0.2, e.y + e.vy * 0.2, random.uniform(0, 3.14), 0.34, 5.5))
            if i % 2:
                a = random.uniform(0, 6.2)
                w["hazards"].append(Cameo(s, random.choice(DOLLS), e.x + math.cos(a) * 200, e.y + math.sin(a) * 200, s.rush("", 4, 0.1), r=18))
            yield from self.wait(0.14)
        yield from self.wait(0.45)
        for e in list(self.live):
            cut(w, e.x, e.y, 0.0, 340)
            splat(w, e.x, e.y, 26)
            d.hit(e, 18, (e.x - d.x) * 4, (e.y - d.y) * 4)
        w["shake"] = 16
        yield from self.wait(0.3)

    def paint(self, surf):
        k = getattr(self, "doors", 0)
        for i in range(18):
            u = (i % 6 + 0.5) / 6
            y = FULL.top + 26 + (i // 6) * 62
            prop(surf, "door", FULL.left + FULL.width * u + (i // 6 % 2) * 22, y - (1 - k) * 220, 74, 0.06 * math.sin(self.t + i), False, 190)
        if self.lift.get(self.a) is not False:
            shade(surf, self.a.x, self.a.y, 150, 230)


assert all(len(k) == 2 for k in COMBOS)
