"""
POWER (320 HP). Everything she makes is made of blood, so it costs her HP. She drinks it back.
- Passive MEOWY: every 3.6s her cat jumps on somebody's face and hangs on: 4 scratches, dazed, bars a bit slower. Purrs
  Power better (2.5 HP/s) below 60% HP.
- Passive LIAR: her HP bar claims whatever she likes.
- BLOOD FIEND: once, below 35% HP. Heals, hits harder and stops paying for her weapons.
"""
from ..kit import *

RED, FIEND = (216, 62, 70), (150, 24, 44)
sprite("POWER", "power", RED, 1.6, "Power")
sprite("POWER_FULL", "power_full", RED, 1.95)
sprite("BLOODFIEND", "bloodfiend", FIEND, 2.05, "Blood Fiend")
sprite("MEOWY", "meowy", (244, 226, 206), 1.35, "Meowy")
sprite("MEOWY_GLARE", "meowy_glare", (244, 226, 206), 1.35, "Meowy")
BRAGS = ("BOW BEFORE POWER!", "I AM THE GREATEST!", "WORM!", "I INVENTED WINNING!", "THE NOBEL PRIZE IS MINE!")
LIES = ("9999 / 10", "TOTALLY FINE", "UNDEFEATED", "INFINITE", "NOT EVEN HURT")


class Power(Kit):
    QUICK = {"hammer": 0.1, "scythe": 0.15, "trap": 0.15, "boast": 0.05}
    MOVES = {"POWER": ["hammer", "spears", "scythe", "drink", "boast", "trap"], "BLOODFIEND": ["claws", "lash", "hammer", "spears", "trap"]}

    def __init__(self, x, y):
        super().__init__("POWER", x, y, 320, RED, 24, 230.0, 1.8)
        self.fiend, self.cat, self.paw, self.mood = False, [x, y], 5.0, "MEOWY"
        self.cling = None                                  # [who Meowy is hanging on to, seconds left, scratches left]
        self.weapon, self.arc, self.sip, self.aura, self.lie, self.lie_t = None, [], None, 0.0, LIES[1], 0.0

    @property
    def hp_label(self):
        return self.lie

    def pay(self, n):
        if self.type == "POWER":
            self.hp = max(1.0, self.hp - n)
            splat(self.world, self.x, self.y, 5)

    def passive(self, dt):
        self.lie_t -= dt
        if self.lie_t <= 0:
            self.lie, self.lie_t = random.choice(LIES), 3.0
        if not self.fiend and self.hp < self.max_hp * 0.35 and self.g is None:
            self.fiend = True
            self.become("BLOODFIEND", FIEND, 285.0, 1.6, 26)
            self.dmg_mult = 1.25
            self.hp = min(self.max_hp, self.hp + 65)
            boom(self.world, self.x, self.y, 150, BLOOD, 12)
            splat(self.world, self.x, self.y, 22)
            self.say("BLOOD FIEND", (255, 90, 100), 24)
        self.paw -= dt
        c = self.cat
        if self.cling:                                         # on your face, claws out
            e = self.cling[0]
            self.cling[1] -= dt
            c[0], c[1] = e.x + math.sin(self.age * 31) * 3, e.y - e.radius * 0.75
            self.mood = "MEOWY_GLARE"
            e.cd_slow_timer = max(e.cd_slow_timer, 0.2)                        # hard to do anything with a cat there
            if self.cling[1] < 0.36 * self.cling[2] and self.cling[2] > 0:
                self.cling[2] -= 1
                Kit.hit(self, e, 2.5)
                cut(self.world, e.x, e.y - 6, 0.7 + self.cling[2], 46)
                SFX_SLASH.play()
            if self.cling[1] <= 0 or not e.alive or e.in_air:
                self.cling, self.paw = None, 3.6
        elif self.paw < 0.55 and self.foes:                       # crouch, then pounce
            e = min(self.foes, key=lambda e: math.hypot(e.x - c[0], e.y - c[1]))
            self.mood = "MEOWY_GLARE"
            if self.paw < 0.3:
                a = math.atan2(e.y - c[1], e.x - c[0])
                c[0] += math.cos(a) * 760 * dt
                c[1] += math.sin(a) * 760 * dt
                if math.hypot(e.x - c[0], e.y - c[1]) < e.radius + 14:
                    self.cling = [e, 1.45, 4]
                    e.apply_daze(1.45)
                    self.say_at(c, "MROOOW!", (255, 230, 190))
            if self.paw < -1.2:
                self.paw = 3.0
        else:
            self.mood = "MEOWY"
            tx, ty = self.x + 42, self.y + 24
            c[0] += (tx - c[0]) * min(1, 3.5 * dt)
            c[1] += (ty - c[1]) * min(1, 3.5 * dt)
            if self.hp < self.max_hp * 0.6 and math.hypot(c[0] - tx, c[1] - ty) < 30:
                self.heal(2.5 * dt, False)                       # purrs

    def say_at(self, p, text, col):
        say(self.world, p[0], p[1] - 26, text, col, 15, 0.8)

    def m_hammer(self, e):
        """Slow, enormous, over the head."""
        self.pay(6)
        self.weapon = ["blood_hammer", 150, -1.6]
        t = 0.0
        while t < 0.7:                                   # up it goes
            t += self.dt
            self.angle = aim(self, e)
            u = min(1, t / 0.5)
            side = 1 if math.cos(self.angle) >= 0 else -1
            self.weapon[2] = -side * (0.4 + 1.9 * u) + 0.05 * math.sin(t * 50) * u
            self.step(self.angle, 90)
            yield
        a0, t = self.weapon[2], 0.0
        SFX_WHOOSH.play()
        while t < 0.13:
            t += self.dt
            self.weapon[2] = a0 * (1 - min(1, t / 0.13))
            self.step(self.angle, 420)
            yield
        x, y = self.x + math.cos(self.angle) * 104, self.y + math.sin(self.angle) * 104
        self.blast(x, y, 98, 27, 820, stun=0.4)
        splat(self.world, x, y, 22)
        self.world["shake"] = max(self.world["shake"], 13)
        yield from self.wait(0.35)

    def m_spears(self, e):
        self.pay(5)
        a = aim(self, e)
        yield from self.wait(0.25)
        for i in (0, -1, 1):
            self.shoot(a + i * 0.24, 640, 12, pic="blood_spear", size=104, r=12, kb=120, home=0.5)
            SFX_WHOOSH.play()
            yield from self.wait(0.13)

    def m_scythe(self, e):
        """Two big slow circles with a red trail."""
        self.pay(5)
        self.weapon = ["blood_scythe", 150, 0.0]
        got, turn = {}, 0.0
        while turn < 12.6:
            turn += 8.6 * self.dt
            self.weapon[2] = turn
            self.arc = [q for q in self.arc if turn - q < 1.9] + [turn]
            self.step(aim(self, self.near()), 165)
            for f in self.foes:
                if dist(self, f) < 128 + f.radius and self.age - got.get(f, -9) > 0.75:
                    got[f] = self.age
                    self.hit(f, 13, (f.x - self.x) * 4, (f.y - self.y) * 4)
                    splat(self.world, f.x, f.y, 9)
                    SFX_SLASH.play()
            yield

    def m_drink(self, e):
        yield from self.windup(0.2, e)
        yield from self.dash(aim(self, e), 720, 0.46, 9, 0, home=6, e=e, stun=1.0, stop=True)
        if self.struck:
            f, t = self.struck[0], 0.0
            splat(self.world, f.x, f.y, 14)
            self.say("GIVE ME YOUR BLOOD!", (255, 150, 150), 18)
            while t < 0.95 and f.alive:                 # and you can see it going across
                t += self.dt
                self.sip = (f, t)
                self.heal(25 * self.dt, False)
                self.grow = 1 + 0.12 * math.sin(t * 22)
                if dist(self, f) < 150:                  # backs off while it pours into her
                    self.step(aim(f, self), 190)
                yield
            say(self.world, self.x, self.y - 44, "+24", HP_GREEN, 24, 1.0)

    def m_boast(self, e):
        """Does nothing for a moment except shout. It works on her."""
        self.say(random.choice(BRAGS), (255, 210, 90), 26)
        self.dmg_taken_mult = 0.5
        self.face("POWER_FULL", 1.3)
        t = 0.0
        while t < 1.05:
            t += self.dt
            self.aura, self.grow = min(1.0, t / 0.25), 1 + 0.55 * min(1.0, t / 0.2)
            yield
        self.dmg_taken_mult, self.aura = 1.0, 0.0
        self.dmg_mult = min(1.7, self.dmg_mult + 0.09)
        self.heal(6, False)
        self.look = None
        say(self.world, self.x, self.y - 50, "POWER UP! +9%", (255, 226, 120), 22, 1.2)

    def m_trap(self, e):
        """Puddles first. Then what's in them."""
        self.pay(5)
        for i in range(3):
            f = random.choice(self.foes)
            self.world["floor"].append(Spikes(self, f.x + f.vx * 0.5 + random.uniform(-20, 20), f.y + f.vy * 0.5 + random.uniform(-20, 20), 13))
            yield from self.wait(0.24, True)

    def m_claws(self, e):
        for i in range(3):
            e = self.near()
            yield from self.wait(0.09)
            yield from self.dash(aim(self, e), 900, 0.27, 10, 90, home=7, e=e, reach=14)
            cut(self.world, self.x, self.y, random.uniform(0, 3), 130, (255, 90, 110))

    def m_lash(self, e):
        yield from self.wait(0.25)
        for f in list(self.foes):
            if dist(self, f) < 210:
                cut(self.world, (self.x + f.x) / 2, (self.y + f.y) / 2, aim(self, f), dist(self, f) + 40, BLOOD)
                if self.hit(f, 17, (self.x - f.x) * 5, (self.y - f.y) * 5):
                    self.heal(9)
        SFX_SLASH.play()

    def stop(self):
        self.weapon, self.dmg_taken_mult, self.arc, self.sip, self.aura = None, 1.0, [], None, 0.0
        super().stop()

    def under(self, surf):
        c = self.cat
        if self.aura:
            for k in range(3):
                r = self.radius * (1.5 + 0.5 * k + 0.25 * math.sin(self.age * 14 + k)) * self.aura
                pygame.draw.circle(surf, ((255, 214, 100), (240, 110, 70), (206, 40, 50))[k], (int(self.x), int(self.y)), int(r), 4)
        if len(self.arc) > 2:                              # where the scythe has been
            pts = [(self.angle + q, 0.4 + 0.6 * i / len(self.arc)) for i, q in enumerate(self.arc)]
            out = [(self.x + math.cos(a) * 132, self.y + math.sin(a) * 132) for a, _ in pts]
            inn = [(self.x + math.cos(a) * (132 - 62 * w), self.y + math.sin(a) * (132 - 62 * w)) for a, w in pts]
            layer = pygame.Surface((280, 280), pygame.SRCALPHA)
            pygame.draw.polygon(layer, (190, 20, 34, 130), [(x - self.x + 140, y - self.y + 140) for x, y in out + inn[::-1]])
            surf.blit(layer, (int(self.x) - 140, int(self.y) - 140))
        if not self.cling:
            pic(surf, self.mood, c[0], c[1] - abs(math.sin(self.age * 5)) * 3, 18)

    def over(self, surf):
        if self.cling:
            pic(surf, self.mood, self.cat[0], self.cat[1], 20, math.sin(self.age * 24) * 14)
        if self.sip and self.sip[0].alive:                 # a stream of blood, from them to her
            f, t = self.sip
            pts = []
            for i in range(15):
                u = i / 14
                w = math.sin(u * math.pi)
                pts.append((f.x + (self.x - f.x) * u + math.sin(u * 9 + t * 20) * 5 * w, f.y + (self.y - f.y) * u - 46 * w + math.cos(u * 7 + t * 17) * 4 * w))
            for i in range(14):
                th = 5 + int(3 * math.sin(i * 1.3 - t * 30) + 3)
                pygame.draw.line(surf, (70, 4, 12), pts[i], pts[i + 1], th + 3)
            for i in range(14):
                th = 5 + int(3 * math.sin(i * 1.3 - t * 30) + 3)
                pygame.draw.line(surf, BLOOD, pts[i], pts[i + 1], th)
        if self.weapon:
            n, size, off = self.weapon
            a = self.angle + off
            prop(surf, n, self.x + math.cos(a) * size * 0.55, self.y + math.sin(a) * size * 0.55, size, a)


class Spikes:
    """A puddle of her blood, and then spears come up out of it."""
    def __init__(self, owner, x, y, dmg):
        self.owner, self.dmg, self.t, self.alive = owner, dmg, 0.0, True
        self.x, self.y = inside(x, y, 34)
        self.delay = 0.75

    def update(self, dt, enemies, world):
        was = self.t
        self.t += dt
        if was < self.delay <= self.t:
            SFX_SLASH.play()
            world["shake"] = max(world["shake"], 6)
            splat(world, self.x, self.y, 12)
            area(self.owner, [e for e in enemies if e.alive], world, self.x, self.y, 52, self.dmg, 200, stun=0.25)
        self.alive = self.t < self.delay + 0.6

    def draw(self, surf):
        u = min(1.0, self.t / 0.45)
        out = max(0.0, (self.t - self.delay) / 0.6)
        prop(surf, "blood_pool", self.x, self.y + 14, 116 * u, 0, False, 255 * (1 - out * 0.6))
        if self.t < self.delay:
            return
        up = min(1.0, (self.t - self.delay) / 0.07) * (1 - max(0, out - 0.6) / 0.4)
        clip = surf.get_clip()
        surf.set_clip(clip.clip(pygame.Rect(int(self.x) - 90, int(self.y) - 170, 180, 184)))
        for dx, k, a in ((-30, 0.8, -0.24), (28, 0.86, 0.22), (0, 1.08, 0.0)):
            ln = 108 * k
            prop(surf, "blood_spear", self.x + dx + math.sin(a) * ln * 0.4, self.y + 16 + ln * 0.5 - ln * 0.95 * up, ln, -math.pi / 2 + a)
        surf.set_clip(clip)


fighter("POWER", [("Power", RED)], RED, Power, (RED, (250, 180, 90)))
