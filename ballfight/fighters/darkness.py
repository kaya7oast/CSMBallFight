"""
THE DARKNESS DEVIL (345 HP). A primal fear. It has never died, and it is not in a hurry.
- Passive PRIMAL FEAR: attack bars fill 40% slower while you are close to it, and it can't be pushed around.
- Passive DON'T STAY: the ring around it fills while somebody stands inside. Full = your arms are gone.
- ARMS: you look down and they are gone. No arms = 35% less damage for a while.
- CROAK: everything goes quiet. You can't move, your bars freeze.
"""
from ..kit import *

DARK = (150, 146, 166)
AURA = 135
sprite("DARKNESS", "darkness", DARK, 1.95, "Darkness Devil")
sprite("DARKNESS_SIDE", "darkness_side", DARK, 1.95)
sprite("DARKNESS_FULL", "darkness_full", DARK, 2.0)
sprite("ASTRONAUT", "astronaut", (200, 200, 210), 1.8)
sprite("LEGS", "legs", (200, 200, 210), 1.8)
for _i in (1, 2, 3):
    sprite(f"ARM{_i}", f"arm{_i}", (180, 30, 40), 2.0)


def disarm(owner, e, world, dmg, t=4.0):
    """Off they come."""
    if not owner.hit(e, dmg):
        return
    for k in random.sample((1, 2, 3), 2):
        world["effects_top"].append(Bit(f"ARM{k}", e.x, e.y - 8, 21))
    splat(world, e.x, e.y, 18)
    if getattr(e, "armless", 0) <= 0:
        e.boost *= 0.65
    e.armless = max(getattr(e, "armless", 0), t)
    say(world, e.x, e.y - 54, "ARMS?!", (236, 236, 246), 19, 1.0)


class Darkness(Kit):
    MOVES = {"DARKNESS": ["arms", "step", "croak", "lines", "night", "step"]}

    def __init__(self, x, y):
        super().__init__("DARKNESS", x, y, 345, DARK, 28, 140.0, 1.5)
        self.fade, self.reach, self.dmg_mult, self.dread = 255, 0.0, 1.14, 0.0

    def passive(self, dt):
        for f in self.foes:
            if dist(self, f) < AURA:
                f.hexed = max(f.hexed, 0.15)
        close = [f for f in self.foes if dist(self, f) < AURA and not f.in_air]
        self.dread = max(0.0, self.dread + (dt / 2.5 if close else -dt / 2.2))
        if self.dread >= 1 and self.stun_timer <= 0:
            self.dread = 0.0
            SFX_SLASH.play()
            self.world["effects"].append(Shock(self.x, self.y, AURA, (226, 222, 236), 0.3))
            for f in close:
                cut(self.world, f.x, f.y, random.uniform(0, 3.1), 190)
                disarm(self, f, self.world, 5, 2.5)

    def apply_knockback(self, *a, **k):
        pass

    def m_arms(self, e):
        t = 0.0
        while t < 0.75:                                   # hands together
            t += self.dt
            self.reach = t / 0.75
            yield
        self.reach = 0.0
        SFX_SLASH.play()
        got = [f for f in self.foes if dist(self, f) < 185]
        for f in got or [self.near()]:
            disarm(self, f, self.world, 17 if got else 10)
        self.world["shake"] = max(self.world["shake"], 9)
        yield from self.wait(0.3)

    def m_step(self, e):
        for _ in range(3):
            e = self.near()
            t = 0.0
            while t < 0.2:
                t += self.dt
                self.fade = 255 * (1 - t / 0.2)
                yield
            a = random.uniform(0, math.tau)
            self.x, self.y = inside(e.x + math.cos(a) * 74, e.y + math.sin(a) * 74, self.radius)
            t = 0.0
            while t < 0.14:
                t += self.dt
                self.fade = 255 * min(1, t / 0.14)
                yield
            self.fade = 255
            cut(self.world, e.x, e.y, a + 1.57, 170)
            SFX_SLASH.play()
            if dist(self, e) < 120:
                self.hit(e, 11, math.cos(a) * -260, math.sin(a) * -260)
            yield from self.wait(0.12)

    def m_croak(self, e):
        self.say("ribbit.", (220, 230, 214), 24)
        yield from self.wait(0.45)
        self.world["effects"].append(Shock(self.x, self.y, 250, (30, 26, 36), 0.6))
        for f in self.foes:
            if dist(self, f) < 260 and self.hit(f, 7, stun=0.95):
                f.sealed = max(f.sealed, 1.6)
        yield from self.wait(0.3)

    def m_lines(self, e):
        """Cuts that go through the whole world."""
        for i in range(5):
            f = random.choice(self.foes)
            self.world["floor"].append(Line(self, f.x + f.vx * 0.35, f.y + f.vy * 0.35, random.uniform(0, math.pi), 0.6, 12))
            yield from self.wait(0.17)
        yield from self.wait(0.4)

    def m_night(self, e):
        self.world["floor"].append(Night(self, e))
        yield from self.wait(0.6)

    def stop(self):
        self.fade, self.reach = 255, 0.0
        super().stop()

    def draw(self, surf, enemies):
        if self.alive and self.fade < 250:
            pic(surf, "DARKNESS", self.x, self.y, self.radius, 0, False, self.fade)
        else:
            super().draw(surf, enemies)

    def under(self, surf):
        r = int(self.radius * 1.9 + math.sin(self.age * 2.2) * 4)
        shade(surf, self.x, self.y, r, 150)
        if self.dread > 0.02:                             # how long you have been standing too close
            box = pygame.Rect(int(self.x) - AURA, int(self.y) - AURA, AURA * 2, AURA * 2)
            pygame.draw.circle(surf, (64, 56, 78), box.center, AURA, 1)
            pygame.draw.arc(surf, (232, 226, 244), box, 1.57, 1.57 + math.tau * self.dread, 4)
        if self.reach:
            pygame.draw.circle(surf, (230, 226, 240), (int(self.x), int(self.y)), int(185 * self.reach), 2)


_SHADE = {}


def shade(surf, x, y, r, a=200):
    """A soft-edged pool of black."""
    r = max(8, int(r) // 6 * 6)
    k = (r, int(a) // 12)
    s = _SHADE.get(k)
    if s is None:
        if len(_SHADE) > 160:
            _SHADE.clear()
        b = pygame.Surface((64, 64), pygame.SRCALPHA)
        for i in range(32, 0, -1):
            u = i / 32
            pygame.draw.circle(b, (4, 2, 8, int(min(1, (1 - u) * 2.4) * k[1] * 12)), (32, 32), i)
        s = _SHADE[k] = pygame.transform.smoothscale(b, (r * 2, r * 2))
    surf.blit(s, (int(x) - r, int(y) - r))


class Line:
    def __init__(self, owner, x, y, a, delay, dmg):
        self.owner, self.a, self.delay, self.dmg = owner, a, delay, dmg
        self.x, self.y = inside(x, y, 10)
        self.t, self.alive = 0.0, True

    def update(self, dt, enemies, world):
        was = self.t
        self.t += dt
        if was < self.delay <= self.t:
            SFX_SLASH.play()
            c, s = math.cos(self.a), math.sin(self.a)
            for e in enemies:
                if e.alive and not e.in_air and abs(-(e.x - self.x) * s + (e.y - self.y) * c) < e.radius + 7:
                    if self.owner.hit(e, self.dmg):
                        splat(world, e.x, e.y, 9)
        self.alive = self.t < self.delay + 0.22

    def draw(self, surf):
        c, s = math.cos(self.a) * 900, math.sin(self.a) * 900
        p, q = (self.x - c, self.y - s), (self.x + c, self.y + s)
        if self.t < self.delay:
            pygame.draw.line(surf, (236, 232, 244), p, q, 1)
        else:
            k = 1 - (self.t - self.delay) / 0.22
            pygame.draw.line(surf, (244, 240, 250), p, q, int(15 * k) + 2)
            pygame.draw.line(surf, (6, 4, 10), p, q, int(9 * k) + 1)


class Night:
    """The dark follows somebody around."""
    def __init__(self, owner, e):
        self.owner, self.e, self.x, self.y, self.t, self.tick, self.alive = owner, e, owner.x, owner.y, 0.0, 0.5, True

    def update(self, dt, enemies, world):
        self.t += dt
        self.tick -= dt
        if self.e.alive:
            a = aim(self, self.e)
            self.x += math.cos(a) * 150 * dt
            self.y += math.sin(a) * 150 * dt
        if self.tick <= 0:
            self.tick = 0.42
            for e in enemies:
                if e.alive and dist(self, e) < 78:
                    self.owner.hit(e, 4.5)
                    e.cd_slow_timer = 0.6
        self.alive = self.t < 4.0 and self.owner.alive

    def draw(self, surf):
        k = min(1.0, self.t / 0.4, (4.0 - self.t) / 0.4)
        shade(surf, self.x, self.y, 104 * k, 236)
        for i in range(3):                                # eyes in there
            a = self.t * 0.6 + i * 2.1
            x, y = self.x + math.cos(a) * 40 * k, self.y + math.sin(a) * 34 * k
            if math.sin(self.t * 3 + i * 2) > -0.4:
                pygame.draw.circle(surf, (226, 222, 232), (int(x) - 4, int(y)), 2)
                pygame.draw.circle(surf, (226, 222, 232), (int(x) + 4, int(y)), 2)


fighter("DARKNESS", [("Darkness Devil", (104, 100, 124))], DARK, Darkness, (DARK, (60, 54, 74)))
