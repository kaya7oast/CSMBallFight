"""
THE FALLING DEVIL (435 HP). A chef. Slow, polite, and "down" is wherever she says it is.
- Passive TRAUMA: the lower your HP, the harder you fall (up to +60% damage).
- Passive SPARE ME A HEAD?: the first time she drops to half, she loses her head, looks for another one and heals.
"""
from ..kit import *

CHEF = (214, 206, 196)
sprite("FALLING", "falling", CHEF, 1.65, "Falling Devil")
sprite("FALLING_FULL", "falling_full", CHEF, 1.95)
sprite("FALLING_HEAD", "falling_head", CHEF, 1.4)
DIRS = ((0, -1), (-1, 0), (1, 0), (0, 1))


class Falling(Kit):
    MOVES = {"FALLING": ["flip", "cutlery", "arms", "serve", "door", "flip"]}

    def __init__(self, x, y):
        super().__init__("FALLING", x, y, 435, CHEF, 29, 125.0, 1.785)
        self.lost, self.swing, self.dmg_mult = False, 0.0, 1.21

    def hit(self, e, dmg, *a, **k):
        return super().hit(e, dmg * (1 + 0.6 * (1 - e.hp / e.max_hp)), *a, **k)

    def apply_knockback(self, vx, vy, *a, **k):
        super().apply_knockback(vx * 0.5, vy * 0.5, *a, **k)

    def choose(self):
        if not self.lost and self.hp < self.max_hp * 0.5:
            self.lost = True
            return "head"
        return super().choose()

    def m_head(self, e):
        self.say("Won't someone spare me a head?", (240, 232, 220), 15)
        splat(self.world, self.x, self.y - 40, 18)
        self.dmg_taken_mult = 0.45
        for _ in range(4):
            yield from self.wait(0.4)
            self.heal(14)
        self.dmg_taken_mult = 1.0

    def m_flip(self, e):
        """Pick a new down. Everybody else finds out."""
        dx, dy = random.choice(DIRS)
        self.say({(0, -1): "up.", (-1, 0): "left.", (1, 0): "right.", (0, 1): "down."}[(dx, dy)], (240, 232, 220), 20)
        yield from self.wait(0.4)
        SFX_WHOOSH.play()
        for f in list(self.foes):
            self.world["hazards"].append(Fall(self, f, dx, dy, 15))
        yield from self.wait(0.6)
        if self.foes and random.random() < 0.5:
            for f in list(self.foes):
                self.world["hazards"].append(Fall(self, f, -dx, -dy, 9))
            yield from self.wait(0.5)

    def m_cutlery(self, e):
        for i in range(5):
            f = random.choice(self.foes)
            self.mark(f.x + f.vx * 0.45 + random.uniform(-54, 54), f.y + f.vy * 0.45 + random.uniform(-54, 54), 42, 0.7, 13, pic=random.choice(("knife", "fork", "cleaver")), size=92, col=(226, 214, 200), kb=90, hold=0.3, flat=True)
            yield from self.wait(0.2, True)

    def m_arms(self, e):
        for i in range(3):
            e = self.near()
            self.angle, self.swing = aim(self, e), 1.0
            self.step(self.angle, 900)
            t = 0.0
            while t < 0.24:
                t += self.dt
                self.swing = t / 0.24
                self.step(self.angle, 300)
                yield
            for f in self.foes:
                d = (aim(self, f) - self.angle + math.pi) % math.tau - math.pi
                if dist(self, f) < 112 + f.radius and abs(d) < 0.95:
                    self.hit(f, 11, math.cos(self.angle) * (420 if i == 2 else 70), math.sin(self.angle) * (420 if i == 2 else 70))
                    cut(self.world, f.x, f.y, random.uniform(0, 3), 110)
        self.swing = 0.0

    def m_serve(self, e):
        self.say("Your appetiser.", (240, 232, 220), 16)
        yield from self.wait(0.35)
        f = self.near()
        self.shoot(aim(self, f), 430, 20, pic="cloche", size=70, r=24, burst=72, kb=700, home=1.6, life=2.0)
        yield from self.wait(0.3)

    def m_door(self, e):
        """Opens a door in the floor. Hell is down there, and it pulls."""
        x, y = inside(e.x + e.vx * 0.3, e.y + e.vy * 0.3, 60)
        self.world["floor"].append(Hole(self, x, y))
        yield from self.wait(0.6)

    def stop(self):
        self.swing, self.dmg_taken_mult = 0.0, 1.0
        super().stop()

    def over(self, surf):
        if self.swing:
            for k in range(3):
                a = self.angle - 1.0 + 2.0 * self.swing + k * 0.24
                prop(surf, "cleaver" if k == 1 else "knife", self.x + math.cos(a) * 82, self.y + math.sin(a) * 82, 70, a)


class Hole:
    def __init__(self, owner, x, y):
        self.owner, self.x, self.y, self.t, self.tick, self.alive = owner, x, y, 0.0, 0.5, True

    def update(self, dt, enemies, world):
        self.t += dt
        self.tick -= dt
        for e in enemies:
            d = dist(self, e)
            if e.alive and not e.in_air and not e.grabbed_by and 6 < d < 190:
                e.x += (self.x - e.x) / d * 175 * dt
                e.y += (self.y - e.y) / d * 175 * dt
                e.clamp_to_walls()
            if self.tick <= 0 and d < 62 and e.alive:
                self.owner.hit(e, 5)
        if self.tick <= 0:
            self.tick = 0.42
        self.alive = self.t < 2.6 and self.owner.alive

    def draw(self, surf):
        k = min(1.0, self.t / 0.3, (2.6 - self.t) / 0.3)
        r = int(62 * max(0, k))
        if r > 4:
            c = (int(self.x), int(self.y))
            pygame.draw.circle(surf, (90, 60, 44), c, r + 7)
            pygame.draw.circle(surf, (18, 10, 12), c, r)
            for i in range(3):
                q = (self.t * 0.9 + i / 3) % 1
                pygame.draw.circle(surf, (120, 40, 40), c, max(2, int(r * (1 - q))), 2)
            for i in range(5):
                a = self.t * 1.4 + i * math.tau / 5
                prop(surf, "door", self.x + math.cos(a) * r * 1.15, self.y + math.sin(a) * r * 1.15, 34, a)


fighter("FALLING", [("Falling Devil", (150, 104, 92))], CHEF, Falling, (CHEF, (190, 60, 60)))
