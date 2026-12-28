"""
AKI (280 HP). Contracts, and every contract takes some of his life span (max HP).
- KON: the Fox Devil bites a marked spot. - NAIL: three stabs on somebody and the Curse Devil comes to collect.
- Passive FUTURE SIGHT: every few seconds he sees a hit coming and simply isn't there.
- GUN FIEND: once, when he should have died. No more contracts, no more thinking. In his head it is a snowball fight.
"""
from ..kit import *

NAVY, GUNC = (92, 110, 176), (120, 74, 66)
sprite("AKI", "aki", NAVY, 1.55, "Aki")
sprite("AKI_FULL", "aki_full", NAVY, 1.95)
sprite("GUNFIEND", "gunfiend", GUNC, 1.5, "Gun Fiend")
sprite("GUNFIEND_FULL", "gunfiend_full", GUNC, 1.9)
sprite("FOX", "fox", (240, 150, 90), 1.5, "Fox Devil")
sprite("CURSE", "curse", (110, 90, 150), 1.5, "Curse Devil")


def fox_bite(owner, x, y, dmg, delay=0.7, r=84):
    """The fox's head comes in from the side and shuts on the spot."""
    x, y = inside(x, y, 40)
    side = -1 if x < AR.centerx else 1

    def script(c):
        c.flip = side < 0
        sx = x + side * 330
        t = 0.0
        while t < delay:
            t += c.dt
            u = max(0.0, (t - delay * 0.55) / (delay * 0.45))
            c.x, c.y, c.alpha = sx + (x + side * 26 - sx) * u * u, y, 255 if u > 0 else 0
            yield
        boom(c.world, x, y, r + 20, DUST, 11)
        splat(c.world, x, y, 16)
        area(owner, c.live, c.world, x, y, r, dmg, 300, stun=0.45)
        yield from c.wait(0.22)
        t = 0.0
        while t < 0.2:
            t += c.dt
            c.x += side * 900 * c.dt
            c.alpha = 255 * (1 - t / 0.2)
            yield

    c = Cameo(owner, "FOX", x + side * 330, y, script, r=78)
    c.over = lambda s: pygame.draw.circle(s, (255, 120, 80), (int(x), int(y)), r, 3) if c.t < delay else None
    return c


def curse_grab(owner, e, dmg):
    def script(c):
        t = 0.0
        say(owner.world, e.x, e.y - 96, "CURSE DEVIL", (206, 180, 255), 22, 1.3)
        while t < 0.85:
            t += c.dt
            c.x, c.y, c.alpha = e.x, e.y - 40 - 90 * max(0, 1 - t / 0.6), 235 * min(1, t / 0.6)
            yield
        if e.alive:
            owner.hit(e, dmg, stun=0.6)
            boom(c.world, e.x, e.y, 90, (120, 90, 170), 12)
            for k in range(3):
                cut(c.world, e.x, e.y, k * 1.05, 150, (190, 150, 240))
        t = 0.0
        while t < 0.4:
            t += c.dt
            c.alpha = 235 * (1 - t / 0.4)
            yield
    return Cameo(owner, "CURSE", e.x, e.y, script, r=58)


class Aki(Kit):
    MOVES = {"AKI": ["cut", "kon", "nail", "nail", "flurry"], "GUNFIEND": ["burst", "cannon", "snowball", "headshot"]}

    def __init__(self, x, y):
        super().__init__("AKI", x, y, 280, NAVY, 24, 220.0, 2.0)
        self.nails, self.eye, self.went, self.sword, self.line = {}, 3.0, False, None, 0.0

    def contract(self, n):
        self.max_hp = max(90.0, self.max_hp - n)
        self.hp = min(self.hp, self.max_hp)
        say(self.world, self.x, self.y + 50, f"-{n} life span", (180, 160, 220), 14, 1.0)

    def passive(self, dt):
        self.eye -= dt

    def receive_damage(self, amount, attacker, world):
        if self.type == "AKI" and self.eye <= 0 and amount >= 6 and "update" not in self.__dict__ and self.stun_timer <= 0 and attacker is not None:
            self.eye = 5.0
            say(world, self.x, self.y - 50, "I saw that.", (170, 220, 255), 16, 0.9)
            self.world = world
            self.ghost.append((self.x, self.y, self.type, 0.22))
            a = random.uniform(0, math.tau)
            self.x, self.y = inside(self.x + math.cos(a) * 70, self.y + math.sin(a) * 70, self.radius)
            return False
        return super().receive_damage(amount, attacker, world)

    def dying(self):
        if self.went:
            return False
        self.went = True
        self.stop()
        self.max_hp = max(self.max_hp, 200.0)
        self.hp = self.max_hp * 0.42
        self.become("GUNFIEND", GUNC, 170.0, 1.35, 28)
        boom(self.world, self.x, self.y, 170, (255, 120, 80), 15)
        from ..juice import BigText
        self.world["effects_top"].append(BigText("GUN FIEND", (255, 120, 90), None, 54, 1.3, "Aki isn't there anymore"))
        return True

    def m_cut(self, e):
        self.sword = 2.4
        yield from self.windup(0.28, e)
        SFX_SLASH.play()
        yield from self.dash(aim(self, e), 880, 0.32, 15, 260, home=3, e=e, reach=22)
        cut(self.world, self.x, self.y, self.angle, 170)

    def m_flurry(self, e):
        for i in range(3):
            self.sword = 1.4 if i % 2 else -1.4
            yield from self.dash(aim(self, e), 420, 0.15, 8, 40, home=6, e=e, reach=30)
            cut(self.world, e.x, e.y, self.angle + (0.8 if i % 2 else -0.8), 120)
            SFX_SLASH.play()
            yield from self.wait(0.13)

    def m_kon(self, e):
        self.say("KON.", (255, 190, 120), 26)
        self.contract(6)
        self.world["hazards"].append(fox_bite(self, e.x + e.vx * 0.4, e.y + e.vy * 0.4, 25))
        yield from self.wait(0.6)

    def m_nail(self, e):
        self.sword = 9.0                      # 9 = hold the nail instead
        yield from self.windup(0.2, e)
        yield from self.dash(aim(self, e), 820, 0.36, 8, 60, home=6, e=e, reach=14, stop=True)
        for f in self.struck[:1]:
            n = self.nails[f] = self.nails.get(f, 0) + 1
            say(self.world, f.x, f.y - 54, ("one...", "two...", "THREE.")[n - 1], (200, 170, 250), 18 + n * 3, 1.0)
            if n >= 3:
                self.nails[f] = 0
                self.contract(14)
                self.world["hazards"].append(curse_grab(self, f, 42))

    # ---- Gun Fiend
    def m_burst(self, e):
        for _ in range(5):
            e = self.near()
            self.angle = aim(self, e)
            self.shoot(self.angle + random.uniform(-0.07, 0.07), 900, 9, pic="bullet", size=26, r=8)
            SFX_GUN.play()
            yield from self.wait(0.15)

    def m_cannon(self, e):
        """Lines up a shot through the whole arena."""
        self.line, a = 0.001, aim(self, e)
        t = 0.0
        while t < 0.6:
            t += self.dt
            d = (aim(self, e) - a + math.pi) % math.tau - math.pi
            a += max(-1.5 * self.dt, min(1.5 * self.dt, d))
            self.angle, self.line = a, t / 0.6
            yield
        self.line = 2.0
        boom(self.world, self.x + math.cos(a) * 40, self.y + math.sin(a) * 40, 70, shake=13)
        for f in self.foes:
            dx, dy = f.x - self.x, f.y - self.y
            if dx * math.cos(a) + dy * math.sin(a) > 0 and abs(-dx * math.sin(a) + dy * math.cos(a)) < 26 + f.radius:
                self.hit(f, 24, math.cos(a) * 900, math.sin(a) * 900)
        yield from self.wait(0.16)

    def m_snowball(self, e):
        self.say("snowball fight!", (220, 240, 255), 18)
        for _ in range(5):
            f = random.choice(self.foes)
            self.shoot(aim(self, f) + random.uniform(-0.2, 0.2), 430, 9, pic="snowball", size=30, r=13, burst=50, kb=200, life=1.5)
            yield from self.wait(0.13, True)

    def m_headshot(self, e):
        yield from self.windup(0.15, e)
        yield from self.dash(aim(self, e), 700, 0.45, 4, 0, home=6, e=e, stun=0.4, stop=True)
        for f in self.struck[:1]:
            yield from self.wait(0.12)
            SFX_GUN.play()
            self.blast(f.x, f.y, 46, 19, 800)

    def stop(self):
        self.sword, self.line = None, 0.0
        super().stop()

    def under(self, surf):
        if self.line:
            a, c = self.angle, (int(self.x), int(self.y))
            far = (int(self.x + math.cos(a) * 900), int(self.y + math.sin(a) * 900))
            if self.line >= 2:
                beam(surf, *c, *far, 92)
            else:
                pygame.draw.line(surf, (255, 90, 80), c, far, max(1, int(8 * (1 - self.line)) + 1))

    def over(self, surf):
        if self.sword is not None:
            nail = self.sword == 9.0
            a = self.angle + (0 if nail else self.sword * 0.35)
            prop(surf, "nail" if nail else "katana", self.x + math.cos(a) * 44, self.y + math.sin(a) * 44, 62 if nail else 92, a)
        if self.type == "AKI" and self.eye <= 0:            # the Future Devil is watching
            pygame.draw.circle(surf, (170, 220, 255), (int(self.x), int(self.y)), self.radius + 16, 1)


fighter("AKI", [("Aki", NAVY)], NAVY, Aki, (NAVY, (170, 190, 240)))
