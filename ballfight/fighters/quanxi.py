"""
QUANXI (262 HP), the first devil hunter. The fastest thing in the game, and she never comes alone.
- STILL CUT: she walks through everybody. Nothing happens. Then all the cuts happen.
- Passive GIRLFRIENDS: Pingtsi, Long and Tsugihagi take turns helping. Pingtsi finds weak spots (+20% damage taken),
  Long breathes fire, Tsugihagi just hits people. Cosmo saves herself for the SUPER.
- Passive UNTOUCHABLE: 10% of hits simply miss her.
"""
from ..kit import *

BOW = (226, 226, 236)
sprite("QUANXI", "quanxi", BOW, 1.5, "Quanxi")
sprite("QUANXI_FULL", "quanxi_full", BOW, 1.95)
sprite("PINGTSI", "pingtsi", (104, 120, 190), 1.4, "Pingtsi")
sprite("LONG", "long", (190, 60, 70), 1.4, "Long")
sprite("TSUGIHAGI", "tsugihagi", (230, 200, 110), 1.4, "Tsugihagi")
sprite("COSMO", "cosmo", (240, 130, 190), 1.5, "Cosmo")
GIRLS = ("PINGTSI", "LONG", "TSUGIHAGI")


class Quanxi(Kit):
    MOVES = {"QUANXI": ["still", "volley", "blink", "rain", "dance"]}

    def __init__(self, x, y):
        super().__init__("QUANXI", x, y, 262, BOW, 24, 280.0, 2.55)
        self.spots, self.turn, self.next, self.weak, self.cuts = [[x, y] for _ in GIRLS], 0, 3.5, {}, []

    def receive_damage(self, amount, attacker, world):
        if attacker is not None and self.g is None and "update" not in self.__dict__ and self.stun_timer <= 0 and random.random() < 0.1:
            self.ghost.append((self.x, self.y, self.type, 0.22))
            return False
        return super().receive_damage(amount, attacker, world)

    def passive(self, dt):
        for f in list(self.weak):
            self.weak[f] -= dt
            if self.weak[f] <= 0 or not f.alive:
                del self.weak[f]
        for c in self.cuts:                                  # the cuts that haven't happened yet
            c[1] -= dt
            if c[1] <= 0 and c[0].alive:
                for k in range(4):
                    cut(self.world, c[0].x + random.uniform(-14, 14), c[0].y + random.uniform(-14, 14), random.uniform(0, 3.1), 170)
                SFX_SLASH.play()
                self.world["cam"].hitstop(0.06)
                self.hit(c[0], c[2])
                splat(self.world, c[0].x, c[0].y, 10)
        self.cuts = [c for c in self.cuts if c[1] > 0 and c[0].alive]
        for i, p in enumerate(self.spots):                    # they follow her around
            a = self.age * 0.7 + i * math.tau / 3
            tx, ty = self.x + math.cos(a) * 70, self.y + math.sin(a) * 58 + 10
            p[0] += (tx - p[0]) * min(1, 3.2 * dt)
            p[1] += (ty - p[1]) * min(1, 3.2 * dt)
        self.next -= dt
        if self.next <= 0 and self.foes:
            self.next = 3.3
            i = self.turn % 3
            self.turn += 1
            self.summon(GIRLS[i], *self.spots[i], getattr(self, "g_" + GIRLS[i].lower()), r=25).slot = i
            say(self.world, *self.spots[i], ("Pingtsi!", "Long!", "Tsugihagi!")[i], (255, 240, 210), 16, 0.9)

    def hit(self, e, dmg, *a, **k):
        return super().hit(e, dmg * (1.2 if e in self.weak else 1.0), *a, **k)

    # ---- the girls
    def g_pingtsi(self, c):
        e = c.near()
        t = 0.0
        while t < 0.5 and dist(c, e) > e.radius + 40:
            t += c.dt
            c.go(e.x, e.y, 520)
            yield
        say(c.world, c.x, c.y - 38, "weak spot's right there~", (190, 200, 255), 14)
        self.weak[e] = 5.0
        yield from c.wait(0.6)

    def g_long(self, c):
        e = c.near()
        while dist(c, e) > 130 and c.t < 0.7:
            c.go(e.x, e.y, 480)
            yield
        for i in range(9):
            e = c.near()
            c.world["projectiles"].append(Flame(self, c.x, c.y - 8, aim(c, e) + random.uniform(-0.26, 0.26)))
            yield from c.wait(0.07)

    def g_tsugihagi(self, c):
        e = c.near()
        while c.t < 0.9 and dist(c, e) > e.radius + 26:
            c.go(e.x, e.y, 700)
            yield
        if dist(c, e) < e.radius + 44:
            a = aim(c, e)
            boom(c.world, e.x, e.y, 60, (255, 230, 150), 8)
            self.hit(e, 17, math.cos(a) * 1000, math.sin(a) * 1000)
        yield from c.wait(0.25)

    # ---- Quanxi
    def m_still(self, e):
        for f in sorted(self.foes, key=lambda f: dist(self, f))[:4]:
            x0, y0, a = self.x, self.y, aim(self, f)
            self.x, self.y = inside(f.x + math.cos(a) * 90, f.y + math.sin(a) * 90, self.radius)
            for k in range(5):
                self.ghost.append((x0 + (self.x - x0) * k / 5, y0 + (self.y - y0) * k / 5, self.type, 0.22))
            self.cuts.append([f, 0.95, 16])
            SFX_WHOOSH.play()
            yield from self.wait(0.09)
        yield from self.wait(0.5)

    def m_volley(self, e):
        for i in range(5):
            f = random.choice(self.foes)
            self.shoot(aim(self, f) + random.uniform(-0.5, 0.5), 700, 7, pic="arrow", size=48, r=10, home=3.2, target=f, kb=60)
            SFX_WHOOSH.play()
            yield from self.wait(0.12, True)

    def m_rain(self, e):
        for i in range(5):
            f = random.choice(self.foes)
            self.mark(f.x + f.vx * 0.4 + random.uniform(-46, 46), f.y + f.vy * 0.4 + random.uniform(-46, 46), 38, 0.6, 11, pic="arrow", size=80, col=(230, 230, 240), kb=60, hold=0.25, flat=True)
            yield from self.wait(0.15, True)

    def m_blink(self, e):
        for i in range(3):
            f = random.choice(self.foes)
            a = random.uniform(0, math.tau)
            self.ghost.append((self.x, self.y, self.type, 0.22))
            self.x, self.y = inside(f.x + math.cos(a) * 66, f.y + math.sin(a) * 66, self.radius)
            self.angle = aim(self, f)
            cut(self.world, f.x, f.y, a + 1.2, 130)
            SFX_SLASH.play()
            self.hit(f, 9.5)
            yield from self.wait(0.24)

    def m_dance(self, e):
        """Four swords, one circle."""
        t, tick = 0.0, 0.0
        while t < 0.9:
            t += self.dt
            tick -= self.dt
            self.angle += 17 * self.dt
            self.step(aim(self, self.near()), 340)
            self.trail()
            if tick <= 0:
                tick = 0.16
                for f in self.foes:
                    if dist(self, f) < 84 + f.radius:
                        self.hit(f, 5, (f.x - self.x) * 2, (f.y - self.y) * 2)
            yield

    def under(self, surf):
        out = {c.slot for c in (self.world["hazards"] if self.world else ()) if hasattr(c, "slot") and c.owner is self}
        for i, p in enumerate(self.spots):
            if i not in out:
                pic(surf, GIRLS[i], p[0], p[1] - abs(math.sin(self.age * 5 + i)) * 4, 17)

    def over(self, surf):
        if self.g is not None:
            for k in (0, math.pi):
                a = self.angle + k
                prop(surf, "katana", self.x + math.cos(a) * 52, self.y + math.sin(a) * 52, 82, a)
        for f in self.weak:
            r = f.radius + 12 + math.sin(self.age * 8) * 3
            for k in range(4):
                a = k * math.pi / 2 + self.age
                pygame.draw.line(surf, (255, 90, 90), (f.x + math.cos(a) * r, f.y + math.sin(a) * r), (f.x + math.cos(a) * (r + 12), f.y + math.sin(a) * (r + 12)), 4)


class Flame:
    def __init__(self, owner, x, y, a):
        self.owner, self.x, self.y, self.t, self.alive, self.got = owner, x, y, 0.0, True, set()
        self.vx, self.vy = math.cos(a) * 330, math.sin(a) * 330
        self.rot = random.randrange(4) * 90

    def update(self, dt, enemies, world):
        self.t += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        for e in enemies:
            if e.alive and e not in self.got and not e.in_air and dist(self, e) < e.radius + 14:
                self.got.add(e)
                self.owner.hit(e, 4)
        self.alive = self.t < 0.62

    def draw(self, surf):
        k = self.t / 0.62
        c = Clip("boom", self.x, self.y, 52 + 70 * k, self.rot)
        img = c.frame(min(13, int(3 + k * 11)))
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


fighter("QUANXI", [("Quanxi", (112, 116, 140))], BOW, Quanxi, (BOW, (240, 130, 190)))
