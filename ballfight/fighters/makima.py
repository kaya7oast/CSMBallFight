"""
MAKIMA (285 HP). She hardly moves. Other people do things for her, and other people get hurt instead of her.
- Passive CITIZENS: 10 people. A hit lands on one of them first, and she only feels a third of it.
- CONTROL: chains drop in somebody she owns (Angel, Reze, Quanxi, Aki, Power, Chainsaw Man) for one attack.
- BIRTHDAY: if she is fighting Power, she remembers her birthday. Once.
"""
from ..kit import *
from .aki import fox_bite

MAK = (206, 92, 84)
sprite("MAKIMA", "makima", MAK, 1.55, "Makima")
sprite("MAKIMA_FULL", "makima_full", MAK, 1.8)
sprite("MAKIMA_BANG", "makima_bang", MAK, 2.0)
sprite("MAKIMA_HANDS", "makima_hands", MAK, 1.7)
sprite("ANGEL", "angel", (240, 214, 130), 1.55, "Angel Devil")
sprite("ANGEL_FULL", "angel_full", (240, 214, 130), 1.7, "Angel Devil")
sprite("POWER_CAKE", "power_cake", (216, 62, 70), 1.6)


# ---- what each of her people does (also used by her super). Every one is a Cameo script.
def _enter(c, e, d=130):
    a = random.uniform(0, math.tau)
    c.x, c.y = inside(e.x + math.cos(a) * d, e.y + math.sin(a) * d, 30)
    t = 0.0
    while t < 0.28:
        t += c.dt
        c.alpha = 255 * min(1, t / 0.2)
        yield


def _slasher(dmg, passes, col):
    def script(c):
        yield from _enter(c, c.near())
        for _ in range(passes):
            e, got, t = c.near(), set(), 0.0
            a = aim(c, e)
            while t < 0.26:
                t += c.dt
                c.x, c.y = inside(c.x + math.cos(a) * 980 * c.dt, c.y + math.sin(a) * 980 * c.dt, 20)
                for f in c.live:
                    if f not in got and dist(c, f) < f.radius + 34:
                        got.add(f)
                        c.owner.hit(f, dmg, math.cos(a) * 140, math.sin(a) * 140)
                        cut(c.world, f.x, f.y, a, 150, col)
                        SFX_SLASH.play()
                yield
            yield from c.wait(0.08)
    return script


def do_angel(c):
    yield from _enter(c, c.near(), 150)
    for i in range(5):
        e = c.near()
        c.world["floor"].append(Mark(c.owner, e.x + e.vx * 0.35 + random.uniform(-24, 24), e.y + e.vy * 0.35 + random.uniform(-24, 24), 40, 0.5, 8, pic="angel_spear", size=100, col=(255, 220, 120), kb=120, hold=0.2))
        yield from c.wait(0.13)
    yield from c.wait(0.3)


def do_reze(c):
    e = c.near()
    yield from _enter(c, e, 150)
    t = 0.0
    while t < 0.7 and dist(c, e) > e.radius + 20:
        t += c.dt
        c.go(e.x, e.y, 760)
        yield
    boom(c.world, c.x, c.y, 112, shake=11)
    area(c.owner, c.live, c.world, c.x, c.y, 88, 21, 800)


def do_aki(c):
    e = c.near()
    yield from _enter(c, e, 140)
    say(c.world, c.x, c.y - 50, "KON.", (255, 190, 120), 22)
    c.world["hazards"].append(fox_bite(c.owner, e.x + e.vx * 0.4, e.y + e.vy * 0.4, 21))
    yield from c.wait(0.8)


def do_power(c):
    yield from _enter(c, c.near(), 150)
    for i in range(6):
        e = c.near()
        c.world["projectiles"].append(Shot(c.owner, c.x, c.y, aim(c, e) + random.uniform(-0.2, 0.2), 660, 6, "blood_spear", 72, 12, home=0.8))
        SFX_WHOOSH.play()
        yield from c.wait(0.1)


PEOPLE = {
    "ANGEL": do_angel, "BOMB": do_reze, "QUANXI": _slasher(9, 3, (255, 255, 255)), "AKI": do_aki, "POWER": do_power,
    "CSM": _slasher(10, 3, (255, 130, 80)),
}


class Fetch:
    """A bone flies past you into the furthest wall. You go after it on all fours, whether you like it or not."""
    def __init__(self, owner, e):
        self.owner, self.e, self.t, self.alive, self.v, self.bark = owner, e, 0.0, True, 120.0, 0.25
        self.x0, self.y0, self.x, self.y = owner.x, owner.y, owner.x, owner.y
        spots = [(AR.left + 16, e.y), (AR.right - 16, e.y), (e.x, AR.top + 16), (e.x, AR.bottom - 16)]
        self.bx, self.by = max(spots, key=lambda p: math.hypot(p[0] - e.x, p[1] - e.y))
        self.vx = self.vy = 0.0

    def update(self, dt, enemies, world):
        e, o = self.e, self.owner
        self.t += dt
        u = min(1.0, self.t / 0.42)
        self.x, self.y = self.x0 + (self.bx - self.x0) * u, self.y0 + (self.by - self.y0) * u - math.sin(u * math.pi) * 70
        if not o.alive or not e.alive or e.in_air or e.grabbed_by or "update" in e.__dict__ or self.t > 3.2:
            self.alive = False
            return
        e.apply_stun(0.15, world)
        e.sealed = max(e.sealed, 0.15)                    # nothing else in your head right now
        if self.t < 0.3:
            return
        self.v += 1150 * dt
        a = math.atan2(self.by - e.y, self.bx - e.x)
        e.x += math.cos(a) * self.v * dt
        e.y += math.sin(a) * self.v * dt
        self.bark -= dt
        if self.bark <= 0:
            self.bark = 0.32
            say(world, e.x, e.y - 48, random.choice(("WOOF!", "WOOF WOOF!", "ARF!")), (255, 214, 120), 20, 0.6)
            world["particles"].append(Particle(e.x, e.y + 14, (206, 196, 184), 90))
        e.clamp_to_walls()
        if math.hypot(self.bx - e.x, self.by - e.y) < e.radius + 12:
            self.alive = False
            boom(world, self.bx, self.by, 84, DUST, 10)
            if o.hit(e, 12, stun=1.2):
                e.sealed = max(e.sealed, 1.2)
                say(world, e.x, e.y - 50, "good dog.", (255, 226, 206), 18, 1.2)

    def draw(self, surf):
        prop(surf, "bone", self.x, self.y, 42, self.t * 16 if self.t < 0.42 else 0.4)


class Makima(Kit):
    MOVES = {"MAKIMA": ["bang", "crush", "chains", "control", "control", "fetch", "bang"]}

    def __init__(self, x, y):
        super().__init__("MAKIMA", x, y, 285, MAK, 24, 150.0, 1.85)
        self.people, self.party, self.leash, self.beam = 10, False, [], None

    def receive_damage(self, amount, attacker, world):
        if self.people > 0 and amount >= 4 and self.alive and not self.in_air and self.armor > 0:
            self.people -= 1
            say(world, self.x + random.uniform(-30, 30), self.y - 62, "a citizen died" if self.people else "no one left", (210, 196, 196), 13, 0.8)
            amount *= 0.33
        return super().receive_damage(amount, attacker, world)

    def choose(self):
        if not self.party and any(f.type in ("POWER", "BLOODFIEND") for f in self.foes) and self.age > 9:
            self.party = True
            return "birthday"
        return super().choose()

    def m_bang(self, e):
        self.face("MAKIMA_BANG", 1.1)
        a, t = aim(self, e), 0.0
        while t < 0.5:
            t += self.dt
            a = aim(self, e)
            self.beam = [a, t / 0.5]
            yield
        self.say("bang.", WHITE, 24)
        SFX_GUN.play()
        self.beam = [a, 2.0]
        for f in self.foes:
            dx, dy = f.x - self.x, f.y - self.y
            if dx * math.cos(a) + dy * math.sin(a) > 0 and abs(-dx * math.sin(a) + dy * math.cos(a)) < 20 + f.radius:
                self.hit(f, 21, math.cos(a) * 1250, math.sin(a) * 1250)
                splat(self.world, f.x, f.y, 14)
                boom(self.world, f.x, f.y, 60, (255, 110, 100), 8, False)
        yield from self.wait(0.12)
        self.beam = None
        yield from self.wait(0.3)

    def m_crush(self, e):
        """Hands together, and somewhere else somebody is squeezed flat."""
        self.face("MAKIMA_HANDS", 1.5)
        for f in self.foes[:3]:
            self.mark(f.x + f.vx * 0.3, f.y + f.vy * 0.3, 62, 0.9, 24, col=(200, 60, 70), kb=0, stun=0.5, done=lambda got: [splat(self.world, q.x, q.y, 18) for q in got])
        yield from self.wait(1.25)

    def m_fetch(self, e):
        """Good dogs do as they are told."""
        self.say("Fetch.", (255, 214, 190), 24)
        self.face("MAKIMA_BANG", 0.9)
        yield from self.wait(0.3)
        SFX_WHOOSH.play()
        for f in sorted(self.foes, key=lambda f: dist(self, f))[:2]:
            self.world["hazards"].append(Fetch(self, f))
        yield from self.wait(0.4)

    def m_chains(self, e):
        self.leash = [[f, 0.0] for f in random.sample(self.foes, min(3, len(self.foes)))]
        SFX_WHOOSH.play()
        while any(l[1] < 1 for l in self.leash):
            for l in self.leash:
                l[1] = min(1.0, l[1] + self.dt / 0.28)
            yield
        for f, _ in self.leash:
            self.hit(f, 8, stun=1.1)
        t = 0.0
        while t < 0.75:                                # drags them around
            t += self.dt
            for k, (f, _) in enumerate(self.leash):
                if f.alive and not f.in_air and f.stun_timer > 0:
                    a = aim(self, f) + 3.0 * self.dt
                    d = max(110, dist(self, f) - 160 * self.dt)
                    f.x, f.y = self.x + math.cos(a) * d, self.y + math.sin(a) * d
                    f.clamp_to_walls()
            yield
        for f, _ in self.leash:
            a = aim(self, f) + 1.57
            self.hit(f, 9, math.cos(a) * 950, math.sin(a) * 950)
        self.leash = []

    def m_control(self, e):
        key = random.choice([k for k in PEOPLE if k != e.type])
        self.summon(key, self.x, self.y, PEOPLE[key], r=25, tag=True)
        yield from self.wait(0.35)

    def m_birthday(self, e):
        """The door scene."""
        p = next((f for f in self.foes if f.type in ("POWER", "BLOODFIEND")), None)
        if p is None:
            return
        self.say("Happy birthday, Power.", (255, 220, 200), 17)
        self.face("MAKIMA_BANG", 2.6)
        p.apply_stun(1.8, self.world)
        t, d = 0.0, {"t": 0.0}

        def door(c):
            while d["t"] < 1.75:
                d["t"] += c.dt
                c.x, c.y, c.alpha = p.x, p.y, 255 if d["t"] > 0.5 else 0
                yield
        c = self.summon("POWER_CAKE", p.x, p.y, door, r=28)
        c.over = lambda s: prop(s, "door", c.x, c.y, 116, 0) if d["t"] < 0.5 else None
        p.hidden = True
        while t < 1.65:
            t += self.dt
            yield
        p.hidden = False
        self.say("bang.", WHITE, 26)
        SFX_GUN.play()
        self.hit(p, 46, (p.x - self.x) * 4, (p.y - self.y) * 4)
        splat(self.world, p.x, p.y, 40)
        boom(self.world, p.x, p.y, 100, BLOOD, 14)
        self.world["cam"].hitstop(0.25)

    def stop(self):
        self.leash, self.beam = [], None
        for f in self.foes:
            if f.type in ("POWER", "BLOODFIEND") and f.hidden and "update" not in f.__dict__:
                f.hidden = False
        super().stop()

    def under(self, surf):
        if self.beam:
            a, k = self.beam
            far = (self.x + math.cos(a) * 900, self.y + math.sin(a) * 900)
            if k >= 2:
                beam(surf, self.x, self.y, *far, 48)
            else:
                pygame.draw.line(surf, (220, 90, 90), (self.x, self.y), far, 1)
        for f, u in self.leash:
            chain(surf, self.x, self.y, self.x + (f.x - self.x) * u, self.y + (f.y - self.y) * u)

    def over(self, surf):
        prop(surf, "halo", self.x, self.y - self.radius * 1.75 + math.sin(self.age * 2) * 2, 44)
        for i in range(self.people):                      # the citizens she has left
            pygame.draw.circle(surf, INK, (int(self.x - 27 + i * 6), int(self.y + self.radius * 1.6) + 5), 4)
            pygame.draw.circle(surf, (236, 226, 214), (int(self.x - 27 + i * 6), int(self.y + self.radius * 1.6) + 5), 2)


fighter("MAKIMA", [("Makima", MAK)], MAK, Makima, (MAK, (255, 206, 150)))
