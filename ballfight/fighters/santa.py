"""
SANTA CLAUS (345 HP). Contracts with the Doll, Curse and Hell Devils, and she is more than one person.
- Passive DOLLS: every few seconds somebody she touched turns up to help (4 at most). One of them takes half of a big hit.
- DOLL form below 60% HP: all those arms.
- Below 30% she eats the Darkness Devil's flesh. In the dark she heals the whole time, unless you keep hitting her.
"""
from ..kit import *
from .aki import curse_grab
from .darkness import shade

RUST, BONE, HELLC = (196, 128, 62), (206, 200, 196), (150, 130, 160)
sprite("SANTA", "santa_coat", RUST, 1.55, "Santa Claus")         # her actual body. Everybody else is a pawn
sprite("SANTA_PAWN", "santa", RUST, 1.5, "Doll")
sprite("DOLL", "doll", BONE, 1.95, "Santa Claus")
sprite("DOLL_FULL", "doll_full", BONE, 1.95)
sprite("HELLDOLL", "helldoll", HELLC, 2.25, "Santa Claus")
sprite("HELLDOLL_FULL", "helldoll_full", HELLC, 1.95)
sprite("SANTA_OLD", "santa_old", BONE, 1.5, "Doll")
sprite("SANTA_BOY", "santa_boy", BONE, 1.5, "Doll")
sprite("DOLL_HEAD", "doll_head", BONE, 1.4, "Doll")
sprite("DOLL_ARM", "doll_arm", BONE, 1.6)
DOLLS = ("SANTA_OLD", "SANTA_BOY", "SANTA_PAWN", "DOLL_HEAD")


class Santa(Kit):
    MOVES = {"SANTA": ["touch", "send", "nail", "hell", "send"], "DOLL": ["arms", "heads", "crawl", "hug", "send"],
             "HELLDOLL": ["impale", "arms", "crawl", "heads", "hell"]}

    def __init__(self, x, y):
        super().__init__("SANTA", x, y, 345, RUST, 24, 205.0, 1.95)
        self.dolls, self.next, self.calm, self.nails, self.nail, self.punch = [], 2.0, 9.0, {}, False, []

    def passive(self, dt):
        self.next -= dt
        self.calm += dt
        if self.next <= 0 and len(self.dolls) < 4:
            self.next = 3.0
            self.dolls.append([random.choice(DOLLS), self.x, self.y])
        for i, d in enumerate(self.dolls):
            a = self.age * 0.8 + i * math.tau / 4
            d[1] += (self.x + math.cos(a) * 54 - d[1]) * min(1, 3.4 * dt)
            d[2] += (self.y + math.sin(a) * 46 + 6 - d[2]) * min(1, 3.4 * dt)
        if self.g is None and self.type == "SANTA" and self.hp < self.max_hp * 0.6:
            self.change("DOLL", BONE, 235.0, 1.65, 27, "I am Santa Claus.")
            self.dmg_mult = 1.1
        elif self.g is None and self.type == "DOLL" and self.hp < self.max_hp * 0.3:
            self.change("HELLDOLL", HELLC, 215.0, 1.5, 31, "the darkness... it's wonderful!")
            self.dmg_mult = 1.1
            self.hp = min(self.max_hp, self.hp + 40)
        if self.type == "HELLDOLL" and self.calm > 0.9:
            self.heal(6.0 * dt, False)

    def change(self, key, col, sp, cd, r, text):
        self.become(key, col, sp, cd, r)
        self.world["effects"].append(Shock(self.x, self.y, 130, (40, 30, 46), 0.5))
        splat(self.world, self.x, self.y, 16)
        self.say(text, (232, 220, 226), 17)
        for _ in range(3):
            self.world["effects_top"].append(Bit("DOLL_ARM", self.x, self.y, 15))

    def receive_damage(self, amount, attacker, world):
        self.calm = 0.0
        if self.dolls and amount >= 11 and self.armor > 0 and not self.in_air:
            d = self.dolls.pop()
            world["effects_top"].append(Bit("DOLL_HEAD", d[1], d[2], 14))
            world["effects_top"].append(Bit("DOLL_ARM", d[1], d[2], 14))
            amount *= 0.6
        return super().receive_damage(amount, attacker, world)

    # ---- moves
    def rush(self, key, dmg, grab=0.4):
        """A doll runs over and grabs somebody."""
        def script(c):
            while c.t < 1.7:
                f = c.near()
                c.go(f.x, f.y, 330)
                c.rot = math.sin(c.t * 16) * 14
                if dist(c, f) < f.radius + 17 and not f.in_air:
                    self.hit(f, dmg, stun=grab)
                    c.world["effects_top"].append(Bit("DOLL_ARM", c.x, c.y, 14))
                    return
                yield
        return script

    def m_send(self, e):
        self.say("go on, children.", (236, 222, 206), 15)
        gang = self.dolls or [[random.choice(DOLLS), self.x, self.y]]
        self.dolls = []
        for k, x, y in gang:
            self.summon(k, x, y, self.rush(k, 9), r=18)
            yield from self.wait(0.13, True)

    def m_touch(self, e):
        """One hand on your shoulder, and you are a doll."""
        yield from self.windup(0.15, e)
        yield from self.dash(aim(self, e), 690, 0.5, 10, 0, home=6, e=e, stun=1.8, stop=True)
        for f in self.struck[:1]:
            f.sealed = max(f.sealed, 1.8)
            say(self.world, f.x, f.y - 50, "santa claus...", (236, 226, 210), 17, 1.2)
            if len(self.dolls) < 4:
                self.dolls.append([random.choice(DOLLS), f.x, f.y])

    def m_nail(self, e):
        self.nail = True
        yield from self.windup(0.18, e)
        yield from self.dash(aim(self, e), 800, 0.36, 8, 40, home=6, e=e, reach=14, stop=True)
        for f in self.struck[:1]:
            n = self.nails[f] = self.nails.get(f, 0) + 1
            say(self.world, f.x, f.y - 54, ("one...", "two...", "THREE.")[n - 1], (200, 170, 250), 18 + n * 3, 1.0)
            if n >= 3:
                self.nails[f] = 0
                self.world["hazards"].append(curse_grab(self, f, 36))

    def m_hell(self, e):
        """Hell Devil: the floor under you belongs to somebody else now."""
        self.say("Hell Devil. Take them.", (240, 160, 140), 16)
        for f in self.foes[:3]:
            self.mark(f.x + f.vx * 0.4, f.y + f.vy * 0.4, 60, 0.85, 18, pic="door", size=112, col=(214, 80, 70), kb=0, stun=0.6, hold=0.35)
        yield from self.wait(0.7)

    def m_arms(self, e):
        for i in range(5):
            e = self.near()
            a = self.angle = aim(self, e)
            self.step(a, 1000)
            self.punch.append([a + random.uniform(-0.5, 0.5), 0.0])
            for f in self.foes:
                d = (aim(self, f) - a + math.pi) % math.tau - math.pi
                if dist(self, f) < 88 + f.radius and abs(d) < 0.9:
                    self.hit(f, 7.4, math.cos(a) * (480 if i == 4 else 20), math.sin(a) * (480 if i == 4 else 20))
            t = 0.0
            while t < 0.15:
                t += self.dt
                self.step(a, 170)
                yield

    def m_heads(self, e):
        for i in range(3):
            f = random.choice(self.foes)
            a = aim(self, f) + random.uniform(-0.3, 0.3)
            self.world["projectiles"].append(Head(self, self.x, self.y, a, 13))
            SFX_WHOOSH.play()
            yield from self.wait(0.24, True)

    def m_crawl(self, e):
        for _ in range(3):
            e = self.near()
            yield from self.windup(0.12, e)
            yield from self.dash(aim(self, e), 860, 0.36, 9, 330, home=3, e=e, reach=10)

    def m_hug(self, e):
        yield from self.dash(aim(self, e), 760, 0.5, 6, 0, home=6, e=e, stun=1.0, stop=True)
        for f in self.struck[:1]:
            for _ in range(5):
                if f.alive and dist(self, f) < 90:
                    self.punch.append([random.uniform(0, math.tau), 0.0])
                    self.hit(f, 4)
                yield from self.wait(0.13)

    def m_impale(self, e):
        for i in range(4):
            f = random.choice(self.foes)
            self.world["floor"].append(Reach(self, f.x + f.vx * 0.3, f.y + f.vy * 0.3, 0.34, 11))
            yield from self.wait(0.17)
        yield from self.wait(0.4)

    def stop(self):
        self.nail = False
        super().stop()

    def under(self, surf):
        if self.type == "HELLDOLL":
            shade(surf, self.x, self.y, 78, 190)
        for k, x, y in self.dolls:
            pic(surf, k, x, y - abs(math.sin(self.age * 6 + x * 0.05)) * 4, 13)

    def over(self, surf):
        for p in self.punch:
            p[1] += self.dt / 0.16
            r = 30 + 46 * math.sin(min(1, p[1]) * math.pi)
            arm(surf, self.x + math.cos(p[0]) * r, self.y + math.sin(p[0]) * r, p[0], 23)
        self.punch = [p for p in self.punch if p[1] < 1]
        if self.nail:
            prop(surf, "nail", self.x + math.cos(self.angle) * 38, self.y + math.sin(self.angle) * 38, 58, self.angle)


def arm(surf, x, y, a, r=23):
    """A doll's arm, fist first. (The picture's fist is at the top left.)"""
    pic(surf, "DOLL_ARM", x, y, r, 140 - math.degrees(a) - 0)


class Head(Shot):
    def __init__(self, owner, x, y, a, dmg):
        super().__init__(owner, x, y, a, 520, dmg, r=13, kb=200, home=1.6)

    def draw(self, surf):
        pic(surf, "DOLL_HEAD", self.x, self.y, 13, self.t * 700)


class Reach:
    """An arm that keeps getting longer until it goes through you."""
    def __init__(self, owner, x, y, delay, dmg):
        self.owner, self.delay, self.dmg = owner, delay, dmg
        self.x, self.y = inside(x, y, 10)
        self.t, self.alive = 0.0, True

    def update(self, dt, enemies, world):
        was = self.t
        self.t += dt
        if was < self.delay <= self.t:
            SFX_SLASH.play()
            o = self.owner
            a = aim(o, self)
            ln = dist(o, self) + 40
            for e in enemies:
                u = (e.x - o.x) * math.cos(a) + (e.y - o.y) * math.sin(a)
                if e.alive and not e.in_air and 0 < u < ln + e.radius and abs(-(e.x - o.x) * math.sin(a) + (e.y - o.y) * math.cos(a)) < e.radius + 9:
                    o.hit(e, self.dmg, math.cos(a) * 240, math.sin(a) * 240)
                    splat(world, e.x, e.y, 8)
        self.alive = self.t < self.delay + 0.26 and self.owner.alive

    def draw(self, surf):
        o = self.owner
        a = aim(o, self)
        if self.t < self.delay:
            pygame.draw.line(surf, (220, 190, 200), (o.x, o.y), (self.x, self.y), 1)
            return
        k = min(1.0, (self.t - self.delay) / 0.06)
        n = max(1, int(dist(o, self) * k / 34))
        for i in range(n + 1):
            arm(surf, o.x + math.cos(a) * (30 + i * 34), o.y + math.sin(a) * (30 + i * 34), a, 22)


fighter("SANTA", [("Santa Claus", (150, 88, 40))], RUST, Santa, (RUST, BONE))
