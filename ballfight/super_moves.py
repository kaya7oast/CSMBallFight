"""One SUPER per fighter. Scripts, like the moves in fighters/ (see Act in supers.py)."""
import math
import random

import pygame

from .audio import *
from .config import ARENA_RECT as AR, WHITE
from .effects import FloatingPopup
from .fighters.aki import fox_bite, curse_grab
from .fighters.darkness import Line, disarm, shade
from .fighters.himeno import Swat, hand
from .fighters.makima import PEOPLE
from .fighters.santa import DOLLS, Reach
from .fighters.yoru import tank_run
from .fonts import get_font
from .juice import Shock, glow
from .kit import BLOOD, DUST, INK, Bit, Cameo, Fall, Mark, Shot, aim, area, beam, boom, chain, cut, dist, inside, pic, prop, say, splat
from .stages import FULL
from .supers import FULLBODY, Act, super_move

FULLBODY.update({"DENJI": "DENJI_FULL", "AKI": "AKI_FULL", "REZE": "REZE_FULL", "BOMB": "BOMB_FULL", "QUANXI": "QUANXI_FULL",
                 "FALLING": "FALLING_FULL", "YORU": "YORU_MOTHER", "ASA": "ASA_FULL", "CSM": "CSM_FULL", "BLACK_CSM": "BLACK_FULL",
                 "POWER": "POWER_FULL", "GUNFIEND": "GUNFIEND_FULL", "MAKIMA": "MAKIMA_FULL", "HIMENO": "HIMENO_FULL",
                 "DOLL": "DOLL_FULL", "HELLDOLL": "HELLDOLL_FULL", "DARKNESS": "DARKNESS_SIDE", "GHOST": "GHOST"})


@super_move("DENJI", "BEAM RODEO", "giddy up, shark boy!")
class Denji(Act):
    """Rides Beam through everybody. The real Chainsaw Man doesn't need a ride."""
    def __init__(self, team, caster):
        super().__init__(team, caster)
        self.black = caster.type == "BLACK_CSM"
        if self.black:
            self.title, self.tag = "ERASED", "nobody will remember you"
        self.dirx = 1

    def script(self, o, w):
        if self.black:
            yield from self.erase(o, w)
            return
        say(w, o.x, o.y - 50, "LORD CHAINSAW!!", (150, 200, 255), 20)
        self.show = False
        yield from self.wait(0.25)
        for i in range(6):
            e = self.any()
            a = aim(o, e)
            self.dirx = 1 if math.cos(a) >= 0 else -1
            SFX_REV.play()
            got, t = set(), 0.0
            while t < 0.52:
                t += self.dt
                o.x += math.cos(a) * 1080 * self.dt
                o.y += math.sin(a) * 1080 * self.dt
                o.trail()
                o.ghost = o.ghost[-6:]
                for f in self.live:
                    if f not in got and dist(o, f) < 58 + f.radius:
                        got.add(f)
                        o.hit(f, 8, math.cos(a) * 320, math.sin(a) * 320)
                        cut(w, f.x, f.y, a + 1.3, 130, (255, 190, 90))
                if o.clamp_to_walls() and t > 0.1:
                    break
                yield
            yield from self.wait(0.05)
        e = self.foe()
        t = 0.0
        while t < 0.4:
            t += self.dt
            self.move(e.x, e.y - 90, 12)
            self.size = 1 + t
            yield
        o.x, o.y = inside(e.x, e.y, o.radius)
        boom(w, o.x, o.y, 170, DUST, 15)
        area(o, self.live, w, o.x, o.y, 125, 25, 900)
        splat(w, o.x, o.y, 24)
        yield from self.wait(0.15)

    def erase(self, o, w):
        n = 0
        while n < 9:
            e = self.any()
            a = random.uniform(0, math.tau)
            for k in range(5):
                o.ghost.append((o.x + (e.x - o.x) * k / 5, o.y + (e.y - o.y) * k / 5, o.type, 0.22))
            o.x, o.y = inside(e.x + math.cos(a) * 84, e.y + math.sin(a) * 84, o.radius)
            for k in range(2):
                cut(w, e.x, e.y, a + 1.2 + k, 220, (255, 80, 80))
            SFX_SLASH.play()
            o.hit(e, 6)
            splat(w, e.x, e.y, 8)
            n += 1
            yield from self.wait(0.17)
        e = self.foe()
        o.x, o.y = inside(e.x, e.y - 60, o.radius)
        t = 0.0
        while t < 0.45:
            t += self.dt
            self.size = 1 + t * 1.3
            yield
        boom(w, e.x, e.y, 180, (255, 90, 80), 16)
        if o.hit(e, 28):
            o.heal(45)
        splat(w, e.x, e.y, 34)
        yield from self.wait(0.2)

    def paint(self, surf):
        o = self.o
        for x, y, k, l in o.ghost:
            pic(surf, "BLACK_CSM" if self.black else "BEAM_RIDE", x, y, 41 if not self.black else o.radius, 0, self.dirx < 0, 80 * l / 0.22)
        o.ghost = [(x, y, k, l - self.dt) for x, y, k, l in o.ghost if l > self.dt]
        if not self.black:
            pic(surf, "BEAM_RIDE", o.x, o.y + math.sin(self.t * 22) * 5, 46 * self.size, math.sin(self.t * 15) * 7, self.dirx < 0)


@super_move("POWER", "1000-TERA BLOOD RAIN", "all of it is MY blood!")
class Power(Act):
    mult = 0.8

    def script(self, o, w):
        say(w, o.x, o.y - 60, "BEHOLD!!", (255, 200, 90), 26)
        self.pool = 0.0
        t, n = 0.0, 0.0
        while t < 2.7:
            t += self.dt
            n -= self.dt
            self.move(AR.centerx, AR.top + 110, 5)
            self.pool = min(1.0, t / 0.5)
            self.rot = math.sin(t * 16) * 6
            if n <= 0 and t > 0.4:
                n = 0.075
                e = self.any()
                j = random.choice((14, 90))
                w["floor"].append(Mark(o, e.x + e.vx * 0.35 + random.uniform(-j, j), e.y + e.vy * 0.35 + random.uniform(-j, j), 34, 0.42, 5, pic="blood_spear", size=104, col=BLOOD, kb=70, hold=0.4, flat=True))
            yield
        e = self.foe()
        m = Mark(o, e.x, e.y, 118, 0.85, 34, pic="blood_hammer", size=250, col=BLOOD, kb=1000, big=True, hold=0.35, stun=0.4)
        w["floor"].append(m)
        t = 0.0
        while t < 0.8:
            t += self.dt
            a = aim(m, self.foe())
            k = min(110 * self.dt, dist(m, self.foe()))
            m.x, m.y = m.x + math.cos(a) * k, m.y + math.sin(a) * k
            yield
        yield from self.wait(0.4)
        o.heal(12)

    def paint(self, surf):
        if getattr(self, "pool", 0):
            o = self.o
            prop(surf, "blood_pool", o.x, o.y - 72, 60 + 190 * self.pool, 0)


@super_move("AKI", "EVERY CONTRACT", "two years left. fine.")
class Aki(Act):
    mult = 0.85

    def __init__(self, team, caster):
        super().__init__(team, caster)
        self.gun = caster.type == "GUNFIEND"
        if self.gun:
            self.title, self.tag = "SNOWBALL FIGHT", "he looks so happy in there"

    def script(self, o, w):
        if self.gun:
            yield from self.snow(o, w)
            return
        for i in range(3):
            e = self.any()
            say(w, o.x, o.y - 60, "KON.", (255, 190, 120), 26)
            w["hazards"].append(fox_bite(o, e.x + e.vx * 0.3, e.y + e.vy * 0.3, 15, 0.5, 90))
            yield from self.wait(0.42)
        yield from self.wait(0.35)
        for i in range(3):
            e = self.foe()
            a = aim(o, e)
            t = 0.0
            while t < 0.3 and dist(o, e) > o.radius + e.radius + 8:
                t += self.dt
                o.x += math.cos(aim(o, e)) * 1000 * self.dt
                o.y += math.sin(aim(o, e)) * 1000 * self.dt
                yield
            say(w, e.x, e.y - 54, ("one...", "two...", "THREE.")[i], (200, 170, 250), 20 + i * 4, 0.34 + i * 0.3)
            o.hit(e, 4)
            cut(w, e.x, e.y, a, 120, (190, 150, 240))
            yield from self.wait(0.12)
        for e in self.live[:4]:
            w["hazards"].append(curse_grab(o, e, 34))
        yield from self.wait(0.95)

    def snow(self, o, w):
        self.flakes = 1
        t, n = 0.0, 0.0
        while t < 2.6:
            t += self.dt
            n -= self.dt
            self.move(AR.centerx, AR.centery, 4)
            self.lift = abs(math.sin(t * 8)) * 12
            if n <= 0:
                n = 0.08
                e = self.any()
                w["projectiles"].append(Shot(o, o.x, o.y, aim(o, e) + random.uniform(-0.35, 0.35), 620, 6.5, "snowball", 28, 12, kb=130))
                SFX_GUN.play()
            yield
        self.lift, e = 0.0, self.foe()
        m = Mark(o, e.x, e.y, 120, 0.7, 27, pic="snowball", size=190, col=(220, 236, 255), kb=900, big=True)
        w["floor"].append(m)
        yield from self.wait(0.8)

    def paint(self, surf):
        if getattr(self, "flakes", 0):
            for i in range(26):
                x = FULL.left + (i * 97 + math.sin(self.t + i) * 30) % FULL.width
                y = FULL.top + (i * 53 + self.t * (60 + i % 5 * 20)) % FULL.height
                pygame.draw.circle(surf, WHITE, (int(x), int(y)), 2 + i % 3)


@super_move("REZE", "BOOM.", "should've run away with me")
class Reze(Act):
    def script(self, o, w):
        if o.type == "REZE":
            o.become("BOMB", (96, 110, 150), 265.0, 1.3, 26)
            say(w, o.x, o.y - 50, "*click*", (255, 220, 140), 24)
            yield from self.wait(0.3)
            boom(w, o.x, o.y, 130, shake=10)
        e = self.any()
        for i in range(9):                              # blast after blast, chasing people around
            e = self.any()
            a = aim(o, e) + random.uniform(-0.25, 0.25)
            boom(w, o.x, o.y, 74, shake=6)
            area(o, self.live, w, o.x, o.y, 64, 5, 240)
            t, got = 0.0, False
            while t < 0.17:
                t += self.dt
                o.x += math.cos(a) * 1150 * self.dt
                o.y += math.sin(a) * 1150 * self.dt
                o.clamp_to_walls()
                yield
        t = 0.0
        while t < 0.45:                                 # up...
            t += self.dt
            self.lift = 900 * (t / 0.45) ** 2
            yield
        self.show, self.spot = False, [self.foe().x, self.foe().y]
        t = 0.0
        while t < 0.75:
            t += self.dt
            e = min(self.live, key=lambda f: math.hypot(f.x - self.spot[0], f.y - self.spot[1]))
            d = math.hypot(e.x - self.spot[0], e.y - self.spot[1]) or 1
            k = min(d, 165 * self.dt)
            self.spot[0] += (e.x - self.spot[0]) / d * k
            self.spot[1] += (e.y - self.spot[1]) / d * k
            yield
        o.x, o.y = inside(*self.spot, o.radius)         # ...and down, with company
        self.show, t = True, 0.0
        while t < 0.2:
            t += self.dt
            self.lift = 900 * (1 - t / 0.2)
            yield
        self.lift, self.spot = 0.0, None
        boom(w, o.x, o.y, 320, shake=20)
        area(o, self.live, w, o.x, o.y, 172, 50, 1200, 0.8)
        for k in range(8):
            a = k * math.tau / 8
            w["floor"].append(Mark(o, o.x + math.cos(a) * 160, o.y + math.sin(a) * 160, 44, 0.22 + 0.03 * k, 6, col=(255, 170, 80), kb=200))
        yield from self.wait(0.55)

    def paint(self, surf):
        s = getattr(self, "spot", None)
        if s:
            pygame.draw.circle(surf, (255, 110, 70), (int(s[0]), int(s[1])), 172, 4)
            pygame.draw.circle(surf, (255, 200, 120), (int(s[0]), int(s[1])), int(172 * (0.5 + 0.5 * math.sin(self.t * 16) ** 2)), 2)

    def paint_top(self, surf):
        if getattr(self, "spot", None) and self.show and self.lift:
            for k in (-1, 1):
                prop(surf, "missile", self.o.x + k * 42, self.o.y - self.lift, 92, math.pi / 2)
            for k in range(5):
                glow(surf, self.o.x, self.o.y - self.lift - 30 - k * 26, 60 - k * 8, (255, 150, 70), 0.9 - k * 0.14)


@super_move("YORU", "COME TO MOTHER", "gun. tank. fire.")
class Yoru(Act):
    mult = 0.85

    def script(self, o, w):
        if o.type == "ASA":
            o.become("YORU", (226, 120, 60), 225.0, 1.75)
        o.look, o.face_t = "YORU_MOTHER", 0
        say(w, o.x, o.y - 60, "my children...", (255, 210, 170), 20)
        self.gun, self.lib, self.beam = [AR.centerx, AR.top - 160, 0.0], None, None
        w["hazards"].append(tank_run(o, 11, 13, 3))
        t, n = 0.0, 0.0
        while t < 2.3:
            t += self.dt
            n -= self.dt
            g = self.gun
            self.move(AR.centerx, AR.bottom - 80, 5)
            g[1] += (AR.top + 96 - g[1]) * min(1, 5 * self.dt)
            g[0] = AR.centerx + math.sin(t * 2.4) * 130
            if n <= 0 and t > 0.45:
                n = 0.06
                e = self.any()
                a = math.atan2(e.y - g[1] - 20, e.x - g[0]) + random.uniform(-0.22, 0.22)
                w["projectiles"].append(Shot(o, g[0], g[1] + 20, a, 940, 3.4, "bullet", 30, 9))
                g[2] = 1.0
                SFX_GUN.play()
            g[2] *= 0.8
            yield
        t = 0.0
        while t < 0.3:
            t += self.dt
            self.gun[1] -= 900 * self.dt
            yield
        self.gun = None
        o.look = "YORU_BANG"
        e = self.foe()
        self.lib = [e.x, e.y]
        SFX_WARN.play()
        t = 0.0
        while t < 0.95:                                 # Liberty looks down and takes aim
            t += self.dt
            e = min(self.live, key=lambda f: math.hypot(f.x - self.lib[0], f.y - self.lib[1]))
            d = math.hypot(e.x - self.lib[0], e.y - self.lib[1]) or 1
            k = min(d, 175 * self.dt)
            self.lib = [self.lib[0] + (e.x - self.lib[0]) / d * k, self.lib[1] + (e.y - self.lib[1]) / d * k]
            self.u = t / 0.95
            yield
        say(w, o.x, o.y - 60, "BANG.", WHITE, 34)
        self.beam = 1.0
        x, y = self.lib
        boom(w, x, y, 260, shake=20)
        area(o, self.live, w, x, y, 112, 36, 1000, 0.6)
        while self.beam > 0:
            self.beam -= self.dt * 2.4
            yield

    def paint(self, surf):
        g = getattr(self, "gun", None)
        if g:
            pic(surf, "GUN", g[0], g[1] - g[2] * 6, 92)
            if g[2] > 0.4:
                glow(surf, g[0], g[1] + 30, 60, (255, 190, 90), g[2])
        s = getattr(self, "lib", None)
        if s:
            x, y = int(s[0]), int(s[1])
            u = getattr(self, "u", 0.0)
            pic(surf, "LIBERTY", AR.centerx, AR.top + 60, 78, 0, False, int(235 * min(1, u * 3)))
            if self.beam is None:
                r = int(112 + 90 * (1 - u))
                pygame.draw.circle(surf, (255, 90, 80), (x, y), 112, 3)
                pygame.draw.circle(surf, (255, 200, 150), (x, y), r, 2)
                for k in range(4):
                    a = k * math.pi / 2 + u * 2
                    pygame.draw.line(surf, (255, 90, 80), (x + math.cos(a) * 60, y + math.sin(a) * 60), (x + math.cos(a) * 128, y + math.sin(a) * 128), 4)
                pygame.draw.line(surf, (255, 90, 80), (x, FULL.top), (x, y), 2)
            else:
                if self.beam > 0:
                    beam(surf, x, FULL.top - 30, x, y + 24, 260 * self.beam, 255)


@super_move("MAKIMA", "PUBLIC SAFETY", "this is an order.")
class Makima(Act):
    mult = 0.7

    def script(self, o, w):
        o.look = "MAKIMA_HANDS"
        say(w, o.x, o.y - 62, "Everyone.", (255, 210, 190), 22)
        self.crew = []
        keys = list(PEOPLE)
        random.shuffle(keys)
        for k in keys:                                 # all of them, one after another
            t = 0.0
            c = Cameo(o, k, o.x, o.y, PEOPLE[k], r=25, tag=True)
            w["hazards"].append(c)
            while t < 0.36:
                t += self.dt
                self.move(AR.centerx, AR.top + 90, 5)
                yield
        yield from self.wait(0.75)
        o.look = "MAKIMA_BANG"
        self.lock = 0.0
        while self.lock < 1:
            self.lock += self.dt / 0.7
            yield
        self.lock = None
        say(w, o.x, o.y - 62, "bang.", WHITE, 36)
        for e in list(self.live):                       # nobody gets missed
            boom(w, e.x, e.y, 130, (255, 90, 90), 16)
            splat(w, e.x, e.y, 26)
            o.hit(e, 25, (e.x - o.x) * 3, (e.y - o.y) * 3)
        o.people = min(10, o.people + 2)
        yield from self.wait(0.35)

    def paint(self, surf):
        o, k = self.o, getattr(self, "lock", None)
        prop(surf, "halo", o.x, o.y - 58 + math.sin(self.t * 3) * 3, 62)
        if k is not None:
            for e in self.live:
                r = int(26 + 90 * (1 - k))
                pygame.draw.circle(surf, (240, 80, 80), (int(e.x), int(e.y)), r, 3)
                pygame.draw.line(surf, (240, 80, 80), (o.x, o.y), (e.x, e.y), 1 + int(k * 3))


@super_move("QUANXI", "HALLOWEEN!", "halloween halloween halloween")
class Quanxi(Act):
    """Cosmo explains the whole universe to everybody. It doesn't fit."""
    dim = 0.72
    heads, know = (), 0.0
    KNOW = ("pi = 3.14159...", "all of history", "E = mc2", "every language", "why cats purr", "the end of time", "the taste of blue", "tax law", "8 billion names",
            "how magnets work", "DNA", "quantum foam", "your 3rd birthday", "every recipe", "the ocean floor", "what fish think", "black holes", "chess, solved")

    def script(self, o, w):
        self.mind, self.flash, self.hush, self.rain, self.seed = 0.0, 0.0, False, [], 0.0
        self.catch(self.live)
        self.heads = list(self.caught) or [self.foe()]
        e0 = self.heads[0]
        a = math.atan2(AR.centery - e0.y, AR.centerx - e0.x)
        self.cos = [e0.x + math.cos(a) * 230, e0.y + math.sin(a) * 230]
        t = 0.0
        while t < 1.0:                                  # Cosmo wanders over. She only wants to show you something
            t += self.dt
            u = min(1.0, t / 0.85)
            d = 230 - 178 * u * u * (3 - 2 * u)
            self.cos = [e0.x + math.cos(a) * d, e0.y + math.sin(a) * d]
            self.move(e0.x - math.cos(a) * 190, e0.y - math.sin(a) * 190, 5)
            yield
        SFX_CHARGE.play()
        self.flash = 1.0                                # one finger on the forehead
        yield from self.wait(0.1)
        self.mind = 1.0
        t, n = 0.0, 0.0
        while t < 2.9:                                  # and then you know everything
            t += self.dt
            n -= self.dt
            self.flash = max(0.0, self.flash - self.dt * 2.2)
            self.know = t / 2.9
            self.seed += self.dt * (0.5 + 2.6 * self.know ** 2)
            if n <= 0:
                n = 0.17 - 0.12 * self.know
                word = "HALLOWEEN" if random.random() < (self.know - 0.35) * 1.7 else random.choice(self.KNOW)
                self.rain.append([word, random.uniform(0, math.tau), 0.0, random.uniform(0.75, 1.1)])
                SFX_CLICK.play()
            for r in self.rain:
                r[2] += self.dt * (0.75 + 0.9 * self.know)
            self.rain = [r for r in self.rain if r[2] < 1]
            yield
        self.hush, self.rain = True, []                 # until there is only one thing left
        yield from self.wait(0.95)
        self.mind, self.hush, self.flash = 0.0, False, 1.0
        SFX_EVENT.play()
        from .juice import BigText
        w["effects_top"].append(BigText("HALLOWEEN!", (255, 150, 60), None, 54, 1.4, "that is all that is left in there"))
        w["cam"].hitstop(0.18)
        w["shake"] = 20
        dmg = 70 if len(self.heads) == 1 else 50
        for e in self.heads:                            # Quanxi walks through while nobody is home
            if not e.alive:
                continue
            q = aim(o, e)
            o.ghost.append((o.x, o.y, o.type, 0.22))
            o.x, o.y = inside(e.x + math.cos(q) * 110, e.y + math.sin(q) * 110, o.radius)
            cut(w, e.x, e.y, q, 420)
            for j in range(3):
                cut(w, e.x, e.y, q + 0.5 + j * 0.7, 230)
            splat(w, e.x, e.y, 26)
            SFX_SLASH.play()
            e.receive_damage(dmg * (1.4 if e.type == "HELLDOLL" else 1.0), o, w)      # that is how Santa lost, after all
            e.locked = 5.0
            w["hazards"].append(Halloween(o, e))
        t = 0.0
        while t < 0.55:
            t += self.dt
            self.flash = max(0.0, self.flash - self.dt * 4)
            yield

    def paint(self, surf):
        c = getattr(self, "cos", None)
        if c and not self.mind:
            glow(surf, c[0], c[1], 80, (255, 150, 210), 0.6)
            pic(surf, "COSMO", c[0], c[1] + math.sin(self.t * 9) * 4, 36, math.sin(self.t * 5) * 8)

    def paint_top(self, surf):
        from .finishers import art
        cx, cy = FULL.centerx, FULL.centery
        if getattr(self, "mind", 0):
            clip = surf.get_clip()
            surf.set_clip(FULL.clip(clip))
            surf.fill((10, 7, 16))
            if self.hush:                               # silence
                art(surf, "scenes/desk", cx, cy, h=FULL.h, anchor="center")
            else:
                size = 720                              # a library with no end, and you are falling down it
                v = self.seed * 620 % size
                for i in range(2):
                    art(surf, "scenes/shelves", cx, FULL.top - v + i * size, h=size + 2, anchor="midtop")
                for i in range(16):                     # and all of its books
                    z = (i * i * 0.137 + self.seed * 0.5) % 1
                    k = z ** 2.2
                    a = i * 2.4 + self.seed * 0.35
                    prop(surf, f"book{i % 3 + 1}", cx + math.cos(a) * (34 + 380 * k), cy + math.sin(a) * (46 + 500 * k), int(12 + 100 * k) // 8 * 8 + 8, a + z * 2)
                n = len(self.heads)
                for k, e in enumerate(self.heads):      # you, very small, in the middle of it
                    j = 1 + 6 * self.know
                    x = cx + (k - (n - 1) / 2) * 96 + random.uniform(-j, j)
                    glow(surf, x, cy, 84, (255, 190, 130), 0.35 + 0.5 * self.know)
                    pic(surf, getattr(e, "type", "DENJI"), x, cy + random.uniform(-j, j), 34 - 3 * min(3, n), math.sin(self.t * (4 + 20 * self.know)) * 14 * self.know)
                for word, a, u, s in self.rain:         # everything there is to know, coming in
                    k = (1 - u) ** 1.5
                    hal = word == "HALLOWEEN"
                    f = get_font(max(8, int((14 + 20 * k) * s) // 3 * 3))
                    q = f.render(word, True, (12, 8, 14))
                    x, y = int(cx + math.cos(a) * 250 * k), int(cy + math.sin(a) * 330 * k)
                    for dx, dy in ((2, 2), (-2, 0), (0, -2)):
                        surf.blit(q, q.get_rect(center=(x + dx, y + dy)))
                    t = f.render(word, True, (255, 150, 60) if hal else (248, 240, 224))
                    t.set_alpha(int(255 * min(1, u / 0.12)))
                    surf.blit(t, t.get_rect(center=(int(cx + math.cos(a) * 250 * k), int(cy + math.sin(a) * 330 * k))))
            surf.set_clip(clip)
        f = getattr(self, "flash", 0)
        if f > 0:
            v = pygame.Surface(FULL.size)
            v.fill((255, 246, 236))
            v.set_alpha(int(255 * min(1, f)))
            surf.blit(v, FULL)


class Halloween:
    """Five seconds of nothing but this."""
    def __init__(self, owner, e):
        self.owner, self.e, self.t, self.n, self.alive, self.x, self.y = owner, e, 0.0, 0.7, True, e.x, e.y

    def update(self, dt, enemies, world):
        self.t += dt
        self.n -= dt
        if self.n <= 0:
            self.n = 0.75
            say(world, self.e.x, self.e.y - 50, "halloween!", random.choice(((255, 170, 80), (200, 150, 255), (150, 230, 160))), 19, 0.8)
        self.alive = self.e.alive and self.e.locked > 0

    def draw(self, surf):
        pass


class Block:
    """An apartment block, thrown."""
    def __init__(self, owner, x, y, tx, ty, dmg):
        self.owner, self.x, self.y, self.tx, self.ty, self.dmg = owner, x, y, tx, ty, dmg
        self.a, self.v, self.alive = math.atan2(ty - y, tx - x), 500.0, True

    def update(self, dt, enemies, world):
        self.v += 3600 * dt
        d = math.hypot(self.tx - self.x, self.ty - self.y)
        self.x += math.cos(self.a) * self.v * dt
        self.y += math.sin(self.a) * self.v * dt
        if d > self.v * dt:
            return
        self.alive = False
        o, x, y = self.owner, self.tx, self.ty
        boom(world, x, y, 250, DUST, 26)
        world["cam"].hitstop(0.16)
        area(o, [e for e in enemies if e.alive], world, x, y, 122, self.dmg, 900, stun=0.6)
        for k in range(9):                               # and then all the pieces of it
            a = self.a + math.pi + (k - 4) * 0.42 + random.uniform(-0.1, 0.1)
            world["hazards"].append(Shot(o, x + math.cos(a) * 60, y + math.sin(a) * 60, a, random.uniform(330, 520), 6, pic=random.choice(("chunk", "chunk", "knife", "fork")), size=random.choice((44, 56, 70)), r=17, spin=300))

    def draw(self, surf):
        prop(surf, "block", self.x - math.cos(self.a) * 120, self.y - math.sin(self.a) * 120, 330, self.a + math.pi / 2)


class Hunt:
    """Nobody can see it. Every couple of seconds it is right there."""
    def __init__(self, owner):
        self.owner, self.t, self.n, self.alive, self.x, self.y, self.eyes = owner, 0.0, 1.6, True, owner.x, owner.y, None

    def update(self, dt, enemies, world):
        self.t += dt
        self.n -= dt
        prey = [e for e in enemies if e.alive and e.blind > 0 and not e.in_air]
        if self.eyes:
            e, a, k = self.eyes
            self.eyes = (e, a, k - dt)
            if k - dt <= 0:
                self.eyes = None
                if e.alive and not e.in_air:
                    cut(world, e.x, e.y, a + 1.57, 240)
                    SFX_SLASH.play()
                    if self.owner.hit(e, 6, math.cos(a) * -240, math.sin(a) * -240):
                        splat(world, e.x, e.y, 12)
        elif self.n <= 0 and prey:
            self.n = 1.9
            self.eyes = (random.choice(prey), random.uniform(0, math.tau), 0.4)
        self.alive = self.owner.alive and self.t < 9.0 and (bool(prey) or self.t < 0.5)

    def draw(self, surf):
        if self.eyes:
            e, a, k = self.eyes
            x, y = e.x + math.cos(a) * 62, e.y + math.sin(a) * 62
            shade(surf, x, y, 74, 230)
            pic(surf, "DARKNESS", x, y, 36, 0, False, 235 * min(1, (0.4 - k) / 0.18))


@super_move("FALLING", "FULL COURSE", "up is wherever I say it is.")
class Falling(Act):
    """She throws gravity around like a toy, then picks up a building and throws that."""
    def script(self, o, w):
        self.bx = self.by = self.tx = self.ty = 0.0
        self.up, self.ba, self.panel = None, 0.0, 0.0
        t = 0.0
        while t < 0.4:
            t += self.dt
            self.move(AR.centerx, AR.centery, 8)
            self.size = 1 + 0.35 * min(1, t / 0.4)
            yield
        last = None
        for i in range(6):                              # slam. slam. slam.
            d = random.choice([q for q in ((0, -1), (1, 0), (0, 1), (-1, 0)) if q != last])
            last = d
            say(w, o.x, o.y - 74, {(0, -1): "up", (0, 1): "down", (1, 0): "right", (-1, 0): "left"}[d], (150, 200, 255), 24, 0.4)
            SFX_WHOOSH.play()
            for e in self.live:
                f = Fall(o, e, d[0], d[1], 3.6)
                f.v = 1050.0
                w["hazards"].append(f)
            t = 0.0
            while t < 0.36:
                t += self.dt
                self.rot = -d[0] * 16 * math.sin(min(1, t / 0.2) * math.pi)
                self.lift = -d[1] * 14 * math.sin(min(1, t / 0.2) * math.pi)
                yield
        self.rot = self.lift = 0.0
        e = self.foe()
        side = -1 if e.x > AR.centerx else 1            # the building comes out of the ground on the far side
        self.bx, t, n = AR.centerx + side * 158, 0.0, 0.0
        SFX_CHARGE.play()
        while t < 1.15:
            t += self.dt
            n -= self.dt
            u = min(1.0, t / 1.05)
            self.up = u
            self.move(AR.centerx + side * 60, AR.bottom - 120, 6)
            self.by = AR.centery + 60 - 200 * u * u * (3 - 2 * u)
            self.ba = -side * 0.12 * math.sin(t * 5) * (1 - u)
            w["shake"] = max(w["shake"], 5)
            if n <= 0:
                n = 0.09
                splat(w, self.bx + random.uniform(-60, 60), AR.centery + 200, 4, DUST, 260)
            yield
        t = 0.0
        while t < 0.85:                                 # EAT THIS.
            t += self.dt
            e = self.foe()
            if t < 0.62:
                self.tx, self.ty = inside(e.x + e.vx * 0.2, e.y + e.vy * 0.2, 60)
            goal = math.atan2(self.ty - self.by, self.tx - self.bx) + math.pi / 2
            d = (goal - self.ba + math.pi) % math.tau - math.pi
            self.ba += d * min(1, 7 * self.dt)
            self.panel = min(1.0, t / 0.12, (0.85 - t) / 0.1)
            yield
        self.up = None
        SFX_WHOOSH.play()
        w["hazards"].append(Block(o, self.bx, self.by, self.tx, self.ty, 40))
        yield from self.wait(1.5)

    def paint(self, surf):
        if getattr(self, "up", None) is None:
            return
        shade(surf, self.bx, AR.centery + 200, 90, 170)
        if self.tx:
            r = int(122 + 4 * math.sin(self.t * 24))
            shade(surf, self.tx, self.ty, r, 150)
            pygame.draw.circle(surf, (236, 96, 70), (int(self.tx), int(self.ty)), r, 3)

    def paint_top(self, surf):
        if getattr(self, "up", None) is None:
            return
        prop(surf, "block", self.bx, self.by, 130 + 200 * self.up, self.ba)
        for i in range(6):                              # bits of the street float up with it
            a = i * 1.05 + self.t
            prop(surf, "chunk", self.bx + math.cos(a) * 92, self.by + 130 + math.sin(a * 1.3) * 40, 26 + 6 * (i % 3), a)
        if self.panel > 0:
            from .finishers import art
            left = self.bx < AR.centerx                  # on her side, so it never covers whoever is about to be hit
            x = AR.left + 50 - 130 * (1 - self.panel) if left else AR.right - 50 + 130 * (1 - self.panel)
            art(surf, "scenes/eat_this", x, AR.bottom - 172, h=330, anchor="center")
            pygame.draw.rect(surf, INK, (x - 47, AR.bottom - 338, 94, 332), 3)


@super_move("HIMENO", "GHOST DEVIL", "here. have my other eye.")
class Himeno(Act):
    """The Ghost rises over the arena. Its arms go in one by one, and come out all at once."""
    dim = 0.74

    def script(self, o, w):
        self.rise, self.stuck = 0.0, []
        say(w, o.x, o.y - 56, "Ghost. All yours.", (180, 220, 230), 20)
        t = 0.0
        while t < 0.7:
            t += self.dt
            self.rise = min(1.0, t / 0.6)
            self.move(AR.centerx, AR.bottom - 80, 5)
            yield
        self.catch(self.live)
        held = list(self.caught) or [self.foe()]
        t = 0.0
        while t < 0.45:                                 # nobody is holding you. you just can't move
            t += self.dt
            for i, e in enumerate(held):
                x = AR.centerx + (i - (len(held) - 1) / 2) * 110
                e.x += (x - e.x) * min(1, 7 * self.dt)
                e.y += (AR.centery + 40 - e.y) * min(1, 7 * self.dt)
            yield
        n = 7
        for i in range(n):                              # one... after... another
            for e in held:
                if e.alive:
                    a = i * 2.4 + 0.4
                    self.stuck.append([e, a, 0.0])
            SFX_WHOOSH.play()
            t = 0.0
            while t < 0.27 - i * 0.012:
                t += self.dt
                for q in self.stuck:
                    was, q[2] = q[2], min(1.0, q[2] + self.dt / 0.09)
                    if was < 1 <= q[2] and q[0].alive:
                        SFX_SLASH.play()
                        o.hit(q[0], 4.2)
                        splat(w, q[0].x + math.cos(q[1]) * 20, q[0].y + math.sin(q[1]) * 20, 12)
                        w["shake"] = max(w["shake"], 6)
                yield
        t = 0.0
        while t < 0.55:                                 # holds you up for it to look at
            t += self.dt
            for e in held:
                e.y -= 130 * self.dt
                e.clamp_to_walls()
            yield
        t = 0.0
        while t < 0.16:                                 # and lets go, in every direction
            t += self.dt
            for q in self.stuck:
                q[2] = 1 - t / 0.16
            yield
        self.stuck = []
        for e in held:
            if e.alive:
                splat(w, e.x, e.y, 30)
                w["effects"].append(Shock(e.x, e.y, 150, (190, 226, 234), 0.45))
                o.hit(e, 31)
        w["shake"] = 18
        w["cam"].hitstop(0.12)
        SFX_BOOM.play()
        yield from self.wait(0.4)

    def paint(self, surf):
        r = getattr(self, "rise", 0)
        if r:
            y = AR.top + 104 + (1 - r) * -200 + math.sin(self.t * 2) * 6
            shade(surf, AR.centerx, y - 20, 240, 200 * r)
            pic(surf, "GHOST_BIG", AR.centerx, y, 122, 0, False, 245 * r)

    def paint_top(self, surf):
        for e, a, u in getattr(self, "stuck", ()):
            if e.alive:                                 # the hand ends up on the other side
                d = 420 * (1 - u) - 62 * u
                hand(surf, e.x - math.cos(a) * d, e.y - math.sin(a) * d, a, 42, 240)


@super_move("DARKNESS", "ASTRONAUTS", "they are praying for you.")
class Darkness(Act):
    """The lights go out. Two rows of astronauts, cut in half. Then nobody can see anything for ten seconds."""
    dim, armor = 0.95, 0.15

    def script(self, o, w):
        self.show, self.walk, self.rows, self.black = False, 0.0, 0, 0.0
        for i in range(6):                              # one pair at a time, far to near
            self.rows = i + 1
            SFX_CLICK.play()
            yield from self.wait(0.16)
        t = 0.0
        while t < 1.3:                                  # it walks up the aisle, and the dark comes with it
            t += self.dt
            self.walk = t / 1.3
            self.black = max(0.0, (t - 0.75) / 0.55)
            for e in self.live:
                e.hexed = max(e.hexed, 0.3)
            yield
        self.walk, self.rows, self.black = None, 0, 1.0
        SFX_SLASH.play()
        for e in self.live:                             # the last thing you see is your own arms
            disarm(o, e, w, 12, 5.0)
            e.blind = max(e.blind, 10.0)
            say(w, e.x, e.y - 54, "I can't see...", (214, 210, 226), 18, 1.6)
        yield from self.wait(0.9)
        t = 0.0
        while t < 0.4:
            t += self.dt
            self.black = 1 - t / 0.4
            yield
        self.black = 0.0
        self.show = True
        o.x, o.y = AR.centerx, AR.centery - 40
        for i in range(5):
            e = self.any()
            w["floor"].append(Line(o, e.x + e.vx * 0.2, e.y + e.vy * 0.2, random.uniform(0, 3.14), 0.42, 6))
            yield from self.wait(0.2)
        yield from self.wait(0.5)
        w["hazards"].append(Dusk(o, 10.0 - 2.2))
        w["hazards"].append(Hunt(o))

    def paint(self, surf):
        for i in range(getattr(self, "rows", 0)):
            u = (i + 1) / 6                             # 0 = far away, 1 = right here
            y = AR.top + 120 + 500 * u ** 1.6
            r = 14 + 50 * u ** 1.5
            dx = 46 + 165 * u ** 1.3
            pic(surf, "ASTRONAUT", AR.centerx - dx, y, r)
            pic(surf, "LEGS", AR.centerx + dx, y, r)
        k = getattr(self, "walk", 0)
        if k:
            pic(surf, "DARKNESS_FULL", AR.centerx, AR.top + 90 + 220 * k, 26 + 110 * k ** 2, 0, False, 255 * min(1, k * 2.5))

    def paint_top(self, surf):
        b = getattr(self, "black", 0)
        if b > 0:
            v = pygame.Surface(FULL.size)
            v.fill((3, 1, 6))
            v.set_alpha(int(255 * min(1, b)))
            surf.blit(v, FULL)
            if b >= 1:                                  # only eyes
                for i in range(7):
                    x, y = AR.left + 60 + i * 67 % 400, AR.top + 90 + i * 173 % 520
                    if math.sin(self.t * 5 + i * 1.9) > -0.2:
                        for q in (-7, 7):
                            pygame.draw.circle(surf, (232, 228, 240), (int(x + q), int(y)), 3)


class Dusk:
    """What is left of the dark: the arena stays dim while people are blind."""
    under = True

    def __init__(self, owner, life):
        self.owner, self.life, self.t, self.alive, self.x, self.y = owner, life, 0.0, True, AR.centerx, AR.centery

    def update(self, dt, enemies, world):
        self.t += dt
        world["dim"] = max(world["dim"], 0.62 * min(1, self.t / 0.3, max(0, (self.life - self.t) / 0.5)))
        self.alive = self.t < self.life and any(e.alive and e.blind > 0 for e in enemies)

    def draw(self, surf):
        pass


@super_move("SANTA", "EVERYONE IS SANTA CLAUS", "every one of them.")
class Santa(Act):
    mult = 1.0

    def script(self, o, w):
        say(w, o.x, o.y - 58, "come.", (236, 222, 206), 24)
        self.mob, n, t = [], 0.0, 0.0
        while t < 2.7:                                  # they come out of every wall
            t += self.dt
            n -= self.dt
            self.move(AR.centerx, AR.top + 90, 4)
            if n <= 0 and t < 2.3:
                n = 0.075
                a = random.uniform(0, math.tau)
                self.mob.append([random.choice(DOLLS), AR.centerx + math.cos(a) * 330, AR.centery + math.sin(a) * 420, self.any(), 0.0])
            for m in list(self.mob):
                m[4] += self.dt
                f = m[3] if m[3].alive else self.foe()
                a = math.atan2(f.y - m[2], f.x - m[1])
                m[1] += math.cos(a) * 430 * self.dt
                m[2] += math.sin(a) * 430 * self.dt
                if math.hypot(f.x - m[1], f.y - m[2]) < f.radius + 14:
                    o.hit(f, 3.1)
                    f.cd_slow_timer = 1.0
                    w["effects_top"].append(Bit(random.choice(("DOLL_ARM", "DOLL_HEAD")), m[1], m[2], 14))
                    self.mob.remove(m)
            yield
        self.mob = []
        yield from self.wait(0.25)

    def paint(self, surf):
        for k, x, y, f, t in getattr(self, "mob", ()):
            pic(surf, k, x, y - abs(math.sin(t * 13)) * 6, 19, math.sin(t * 15) * 14)
