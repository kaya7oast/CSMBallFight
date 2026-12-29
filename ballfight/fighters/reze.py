"""
REZE (340 HP). Sweet for about five seconds, then she pulls the pin.
Human: bombs left lying around, a kiss that hurts. BOMB: everything explodes, including the way she moves.
- Passive SPARKS: in bomb form she drops a little charge every time she bounces off a wall.
- HEAD THROW: exactly what it sounds like. - MARTYR: at 0 HP nothing can touch her any more. The fuse burns, then 40% of the arena goes up for 30 damage.
"""
from ..kit import *

VIOLET, BOMBC = (150, 120, 210), (96, 110, 150)
sprite("REZE", "reze", VIOLET, 1.5, "Reze")
sprite("REZE_FULL", "reze_full", VIOLET, 1.95)
sprite("BOMB", "bomb", BOMBC, 1.6, "Bomb Girl")
sprite("BOMB_FULL", "bomb_full", BOMBC, 1.95)
sprite("BOMB_BODY", "bomb_body", BOMBC, 1.5, "Bomb Girl")
sprite("REZE_HEAD", "reze_head", VIOLET, 1.3, "Reze's head")


FUSE, MARTYR_R = 1.7, 207                    # a circle of 207 is 40% of the arena


class Reze(Kit):
    MOVES = {"REZE": ["toss", "kiss", "mines"], "BOMB": ["blastdash", "punch", "crackers", "head", "pillar", "blastdash"]}

    def __init__(self, x, y):
        super().__init__("REZE", x, y, 340, VIOLET, 24, 235.0, 1.5)
        self.n, self.drop, self.head, self.martyr, self.dmg_mult = 0, 0.0, None, None, 1.05

    def passive(self, dt):
        self.drop -= dt
        if self.head is not None:                 # her head is still out there. The rest of her keeps working
            self.look = "BOMB_BODY"
            if not self.head.alive:
                self.head = self.look = None

    def choose(self):
        self.n += 1
        if self.type == "REZE" and (self.n > 1 or self.hp < self.max_hp * 0.7):
            return "pin"
        m = super().choose()
        return super().choose() if m == "head" and self.head is not None else m

    def bounce_walls(self):
        hit = super().bounce_walls()
        if hit and self.type == "BOMB" and self.drop <= 0 and self.world:
            self.drop = 1.3
            self.mark(self.x, self.y, 48, 0.8, 7, col=(255, 150, 70), kb=260)
        return hit

    def dying(self):
        """She isn't done. The biggest bomb she has is herself."""
        if self.martyr is not None:
            return False
        self.martyr, self.hp = 0.0, 1.0
        self.stop()
        self.state, self.vx, self.vy = "MARTYR", 0.0, 0.0
        if self.type == "REZE":
            self.become("BOMB", BOMBC, 265.0, 1.3, 26)
        self.say("let's go out with a bang.", (255, 214, 150), 20)
        SFX_WARN.play()
        return True

    @property
    def hp_label(self):
        return None if self.martyr is None else f"BOOM IN {max(0, FUSE - self.martyr):.1f}"

    def receive_damage(self, amount, attacker, world):
        return False if self.martyr is not None else super().receive_damage(amount, attacker, world)

    def apply_knockback(self, *a, **k):
        if self.martyr is None:
            super().apply_knockback(*a, **k)

    def update(self, dt, enemies, world):
        if self.martyr is None or not self.alive:
            super().update(dt, enemies, world)
            return
        self.world, self.age, self.stun_timer, self.state = world, self.age + dt, 0.0, "MARTYR"
        was = self.martyr
        self.martyr += dt
        if self.martyr < FUSE:
            self.grow = 1 + 0.35 * self.martyr / FUSE + 0.06 * math.sin(self.martyr * (14 + 22 * self.martyr))
            return
        if was < FUSE:
            self.grow = 1.0
            boom(world, self.x, self.y, 330, shake=20)
            for k in range(7):
                a = k * math.tau / 7
                boom(world, self.x + math.cos(a) * MARTYR_R * 0.62, self.y + math.sin(a) * MARTYR_R * 0.62, 105, shake=20, sound=False)
            world["cam"].hitstop(0.1)
            for e in enemies:
                if e.alive and dist(self, e) < MARTYR_R + e.radius * 0.5:
                    self.hit(e, 30 / self.dmg_mult, (e.x - self.x) * 5, (e.y - self.y) * 5)
        elif self.martyr > FUSE + 0.35:                  # only now
            self.hp = 0.0

    def m_pin(self, e):
        self.say("*click*", (255, 220, 140), 20)
        yield from self.wait(0.5)
        self.become("BOMB", BOMBC, 265.0, 1.3, 26)
        self.blast(self.x, self.y, 120, 17, 850)

    def m_toss(self, e):
        for i in range(3):
            f = random.choice(self.foes)
            self.shoot(aim(self, f) + random.uniform(-0.25, 0.25), 400, 9, pic="bomb", size=32, r=12, burst=56, kb=300, life=1.1, spin=7)
            SFX_WHOOSH.play()
            yield from self.wait(0.2, True)

    def m_kiss(self, e):
        yield from self.dash(aim(self, e), 640, 0.5, 6, 0, home=6, e=e, stun=0.8, stop=True)
        if self.struck:
            f = self.struck[0]
            self.say("wanna run away together?", (255, 190, 220), 15)
            yield from self.wait(0.45)
            self.hit(f, 12)
            splat(self.world, f.x, f.y, 9)

    def m_mines(self, e):
        for i in range(4):
            self.mark(self.x, self.y, 52, 1.1, 9, col=(255, 150, 70), kb=300)
            yield from self.wait(0.22, True)

    def m_blastdash(self, e):
        for _ in range(3):
            e = self.near()
            boom(self.world, self.x, self.y, 56, shake=4)
            area(self, self.foes, self.world, self.x, self.y, 46, 6, 200)
            yield from self.wait(0.08)
            yield from self.dash(aim(self, e) + random.uniform(-0.3, 0.3), 980, 0.24, 11, 260, e=e, home=3)

    def m_punch(self, e):
        yield from self.windup(0.3, e)
        boom(self.world, self.x, self.y, 50, shake=4)
        yield from self.dash(aim(self, e), 1000, 0.36, 6, 0, home=4, e=e, stop=True)
        if self.struck:
            f = self.struck[0]
            a = self.angle
            boom(self.world, f.x, f.y, 100, shake=12)
            self.hit(f, 17, math.cos(a) * 1200, math.sin(a) * 1200)

    def m_crackers(self, e):
        """Snaps her fingers: a string of pops that chases somebody."""
        x, y = self.x, self.y
        for i in range(6):
            e = self.near()
            a = math.atan2(e.y - y, e.x - x)
            x, y = x + math.cos(a) * 60, y + math.sin(a) * 60
            self.mark(x, y, 50, 0.36, 9.5, col=(255, 170, 80), kb=130)
            yield from self.wait(0.16, i % 2 == 0)

    def m_pillar(self, e):
        yield from self.leap(e.x + e.vx * 0.35, e.y + e.vy * 0.35, 0.6, 230)
        self.blast(self.x, self.y, 104, 19, 760, stun=0.3)
        for k in range(5):
            a = k * math.tau / 5
            self.mark(self.x + math.cos(a) * 118, self.y + math.sin(a) * 118, 40, 0.3, 6, col=(255, 170, 80), kb=160)

    def m_head(self, e):
        """Takes her head off and bowls it at somebody."""
        self.say("catch!", (255, 220, 140), 20)
        yield from self.wait(0.3)
        done = []

        def script(c):
            t, vx, vy = 0.0, math.cos(aim(self, e)) * 420, math.sin(aim(self, e)) * 420
            while t < 2.6:
                t += c.dt
                f = c.near()
                a = aim(c, f)
                vx += (math.cos(a) * 470 - vx) * min(1, 3.2 * c.dt)
                vy += (math.sin(a) * 470 - vy) * min(1, 3.2 * c.dt)
                c.x, c.y = inside(c.x + vx * c.dt, c.y + vy * c.dt, 16)
                c.rot -= vx * c.dt * 2.6
                if dist(c, f) < f.radius + 20 and not f.in_air:
                    break
                yield
            boom(c.world, c.x, c.y, 120, shake=13)
            area(self, c.live, c.world, c.x, c.y, 92, 27, 900)
            done.append(1)
        self.head = self.summon("REZE_HEAD", self.x, self.y - 30, script, r=21)
        self.cd_timer = self.cd_max * 0.45              # already busy with the next thing
        yield from self.wait(0.15, True)

    def under(self, surf):
        if self.martyr is not None and self.martyr < FUSE:
            c, u = (int(self.x), int(self.y)), self.martyr / FUSE
            pygame.draw.circle(surf, (255, 96, 64), c, MARTYR_R, 4)
            for k in range(3):                            # rings running outwards, faster and faster
                q = (self.martyr * (0.7 + 1.5 * u) + k / 3) % 1
                pygame.draw.circle(surf, (255, 176, 100), c, max(4, int(MARTYR_R * q)), 2)
            pygame.draw.circle(surf, (255, 226, 160), c, max(4, int(MARTYR_R * u)), 5)


fighter("REZE", [("Reze", VIOLET)], VIOLET, Reze, (VIOLET, (255, 160, 90)))
