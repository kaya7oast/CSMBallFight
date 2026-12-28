"""
HIMENO (295 HP). Her contract is with the Ghost Devil, and it always wants another piece of her.
- GHOST'S ARM: nobody can see it. It just has you by the neck.
- Passive PAYMENT: at 75 / 50 / 25% HP the Ghost takes a body part: one more arm in every attack and +10% damage.
- "TAKE ALL OF ME": when she goes down she gives the Ghost everything, and the GHOST DEVIL finishes the fight for as
  long as it lasts.
"""
from ..kit import *

PINE, PALE = (92, 146, 128), (126, 186, 204)
sprite("HIMENO", "himeno", PINE, 1.5, "Himeno")
sprite("HIMENO_FULL", "himeno_full", PINE, 1.95)
sprite("GHOST", "ghost", PALE, 1.95, "Ghost Devil")
sprite("GHOST_BIG", "ghost_big", PALE, 2.0, "Ghost Devil")
sprite("GHOST_HAND", "ghost_hand", PALE, 2.0)
PARTS = ("her eye", "her right arm", "her left leg")


def hand(surf, x, y, a, r, alpha=255):
    """One of the Ghost's arms, reaching along angle a. x, y = the palm."""
    pic(surf, "GHOST_HAND", x - math.cos(a) * r * 0.7, y - math.sin(a) * r * 0.7, r, -math.degrees(a), False, alpha)


class Swat:
    """An arm shoots in from outside the arena, through a spot."""
    def __init__(self, owner, x, y, a, delay, dmg, r=42, kb=520, stun=0.0):
        self.owner, self.tx, self.ty, self.a, self.delay, self.dmg, self.r, self.kb, self.stun = owner, x, y, a, delay, dmg, r, kb, stun
        self.t, self.alive, self.got, self.x, self.y = 0.0, True, set(), x - math.cos(a) * 620, y - math.sin(a) * 620

    def update(self, dt, enemies, world):
        was = self.t
        self.t += dt
        u = (self.t - self.delay) / 0.16
        if was < self.delay <= self.t:
            SFX_WHOOSH.play()
        if 0 <= u <= 1.3:
            k = min(1.15, u)
            self.x, self.y = self.tx - math.cos(self.a) * 420 * (1 - k), self.ty - math.sin(self.a) * 420 * (1 - k)
            for e in enemies:
                if e.alive and e not in self.got and not e.in_air and dist(self, e) < e.radius + self.r * 0.8:
                    self.got.add(e)
                    self.owner.hit(e, self.dmg, math.cos(self.a) * self.kb, math.sin(self.a) * self.kb, stun=self.stun)
        elif u > 1.3:
            self.x -= math.cos(self.a) * 1500 * dt
            self.y -= math.sin(self.a) * 1500 * dt
        self.alive = self.t < self.delay + 0.5

    def draw(self, surf):
        if self.t < self.delay:
            c, s = math.cos(self.a), math.sin(self.a)
            pygame.draw.line(surf, PALE, (self.tx - c * 46, self.ty - s * 46), (self.tx + c * 46, self.ty + s * 46), 2)
            pygame.draw.circle(surf, PALE, (int(self.tx), int(self.ty)), int(self.r * 0.9), 2)
        else:
            hand(surf, self.x, self.y, self.a, self.r * 1.5, 235)


class Hands:
    """Two pale hands crawl across the arena, find a throat, and close."""
    def __init__(self, owner, e):
        self.owner, self.e, self.t, self.alive, self.x, self.y, self.vx, self.vy = owner, e, 0.0, True, owner.x, owner.y, 0.0, 0.0
        self.trail, self.on, self.n = [], None, 0          # on = seconds since they got somebody

    def update(self, dt, enemies, world):
        self.t += dt
        e, o = self.e, self.owner
        if not o.alive or not e.alive:
            self.alive = False
            return
        if self.on is None:
            if self.t > 3.4:                              # you outran it
                self.alive = False
                return
            a = aim(self, e)
            sp = 235 + 60 * self.t
            self.x += (math.cos(a) * sp - math.sin(a) * 60 * math.sin(self.t * 9)) * dt
            self.y += (math.sin(a) * sp + math.cos(a) * 60 * math.sin(self.t * 9)) * dt
            if not self.trail or dist(self, Spot(*self.trail[-1][:2])) > 24:
                self.trail.append((self.x, self.y, a, self.t))
            for f in enemies:
                if f.alive and not f.in_air and dist(self, f) < f.radius + 16:
                    self.e, self.on = f, 0.0
                    if not o.hit(f, 6, stun=1.05):
                        self.alive = False
                    return
            return
        self.on += dt
        self.x, self.y = e.x, e.y
        if e.stun_timer > 0 and not e.in_air:
            e.x += math.sin(self.t * 40) * 60 * dt
            e.y -= 62 * dt
            e.clamp_to_walls()
        if self.on > 0.25 * (self.n + 1) and self.n < 3:
            self.n += 1
            o.hit(e, 4)
        if self.on > 0.95:
            a = math.atan2(e.y - AR.centery, e.x - AR.centerx) + random.uniform(-0.5, 0.5)
            o.hit(e, 9, math.cos(a) * 1250, math.sin(a) * 1250)
            self.alive = False

    def draw(self, surf):
        for x, y, a, t in self.trail[-9:]:                # hand over hand
            if self.on is None:
                k = max(0, 1 - (self.t - t) / 0.9)
                s = 1 if int(t * 10) % 2 else -1
                hand(surf, x - math.sin(a) * 13 * s, y + math.cos(a) * 13 * s, a, 25, 130 * k)
        if self.on is None:
            a = aim(self, self.e)
            for s in (-1, 1):
                r = 6 * math.sin(self.t * 13 + s)
                hand(surf, self.x - math.sin(a) * 14 * s + math.cos(a) * r, self.y + math.cos(a) * 14 * s + math.sin(a) * r, a, 32, 235)
        else:
            for a in (0.35, math.pi - 0.35):
                hand(surf, self.x - math.cos(a) * 6, self.y + 2, a, 36, 240)


class Spot:
    def __init__(self, x, y):
        self.x, self.y = x, y


class Smoke:
    """What she breathes out. It drifts after you, and you do not want to stand in it."""
    def __init__(self, owner, x, y, a, r=62):
        self.owner, self.x, self.y, self.r, self.t, self.tick, self.alive = owner, x, y, r, 0.0, 0.35, True
        self.vx, self.vy, self.rot = math.cos(a) * 150, math.sin(a) * 150, random.randrange(4) * 90
        self.life = 2.7

    def update(self, dt, enemies, world):
        self.t += dt
        self.tick -= dt
        k = math.exp(-0.75 * dt)
        self.vx, self.vy = self.vx * k, self.vy * k
        self.x, self.y = inside(self.x + self.vx * dt, self.y + self.vy * dt, 10)
        if self.tick <= 0:
            self.tick = 0.5
            for e in enemies:
                if e.alive and not e.in_air and dist(self, e) < self.r + e.radius * 0.6 and self.owner.hit(e, 5, daze=1.4):
                    say(world, e.x, e.y - 48, "*cough*", (214, 214, 204), 15, 0.7)
        self.alive = self.t < self.life

    def draw(self, surf):
        c = Clip("smoke", self.x, self.y, self.r * 3.1, self.rot)
        u = self.t / self.life
        img = c.frame(min(17, int(5 + u * 12)) if u > 0.12 else int(u / 0.12 * 5))
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


class BlownKiss(Shot):
    def draw(self, surf):
        s = 34 + 5 * math.sin(self.t * 12)
        for k in range(1, 4):
            prop(surf, "kiss", self.x - self.vx * 0.055 * k, self.y - self.vy * 0.055 * k + math.sin(self.t * 9 - k) * 4, s * (1 - k * 0.2), 0, False, 150 - k * 38)
        prop(surf, "kiss", self.x, self.y + math.sin(self.t * 9) * 4, s, 0)


class Himeno(Kit):
    MOVES = {"HIMENO": ["choke", "swat", "smoke", "cut", "kiss", "choke"], "GHOST": ["swat", "barrage", "crush", "choke"]}

    def __init__(self, x, y):
        super().__init__("HIMENO", x, y, 295, PINE, 24, 222.0, 2.25)
        self.paid, self.sword, self.gone = 0, False, False

    def passive(self, dt):
        if self.type == "HIMENO" and self.paid < 3 and self.hp < self.max_hp * (0.75 - 0.25 * self.paid):
            say(self.world, self.x, self.y - 56, f"the Ghost took {PARTS[self.paid]}", (170, 214, 224), 15, 1.4)
            self.paid += 1
            self.dmg_mult += 0.1
            splat(self.world, self.x, self.y, 10)
        if self.type == "GHOST":
            self.hp = max(0.0, self.hp - 9 * dt)              # it only stays until the payment runs out

    def dying(self):
        if self.gone:
            return False
        self.gone = True
        self.stop()
        self.hp = self.max_hp * 0.42
        self.become("GHOST", PALE, 135.0, 1.45, 32)
        self.world["effects"].append(Shock(self.x, self.y, 170, PALE, 0.5))
        from ..juice import BigText
        self.world["effects_top"].append(BigText("TAKE ALL OF ME", (170, 220, 232), None, 48, 1.4, "the Ghost Devil"))
        return True

    def apply_knockback(self, vx, vy, *a, **k):
        q = 0.4 if self.type == "GHOST" else 1.0
        super().apply_knockback(vx * q, vy * q, *a, **k)

    def m_choke(self, e):
        """You can't see them, but you can hear them on the floor."""
        self.say("Ghost.", (180, 220, 230), 20)
        yield from self.wait(0.2)
        self.world["hazards"].append(Hands(self, self.near()))
        yield from self.wait(0.35)

    def m_swat(self, e):
        for i in range(3 + self.paid):
            f = random.choice(self.foes)
            self.world["hazards"].append(Swat(self, *inside(f.x + f.vx * 0.42, f.y + f.vy * 0.42), random.uniform(0, math.tau), 0.42, 9))
            yield from self.wait(0.16, True)
        yield from self.wait(0.4, True)

    def m_smoke(self, e):
        self.say(random.choice(("smoke break.", "easy revenge!", "die later than me, okay?")), (226, 226, 214), 17)
        t = 0.0
        while t < 0.75:                                  # breathes in...
            t += self.dt
            self.grow = 1 + 0.16 * t / 0.75
            self.heal(33 * self.dt, False)
            yield
        say(self.world, self.x, self.y - 46, "+25", HP_GREEN, 24, 1.0)
        a = aim(self, self.near())
        for i in range(3):                               # ...and out, right in your face
            self.grow = 1.16 - 0.05 * i
            self.world["hazards"].append(Smoke(self, self.x + math.cos(a) * 34, self.y + math.sin(a) * 34, a + (i - 1) * 0.42, 54 + 8 * (i == 1)))
            yield from self.wait(0.14)
        yield from self.wait(0.2, True)

    def m_cut(self, e):
        self.sword = True
        yield from self.windup(0.22, e)
        SFX_SLASH.play()
        for _ in range(2):
            e = self.near()
            yield from self.dash(aim(self, e), 840, 0.26, 9, 180, home=4, e=e, reach=22)
            cut(self.world, self.x, self.y, self.angle, 140)

    def m_kiss(self, e):
        self.say("mwah~", (255, 180, 194), 20)
        yield from self.wait(0.25)
        def got(f):
            say(self.world, f.x, f.y - 52, "it tastes like puke!!" if f.type in ("DENJI", "CSM") else "...!?", (255, 200, 210), 18, 1.2)
        a = aim(self, self.near())
        k = BlownKiss(self, self.x + math.cos(a) * 20, self.y + math.sin(a) * 20, a, 370, 10, r=17, home=1.9, life=3.2, done=lambda f: (f.apply_daze(3.0), got(f)))
        self.world["projectiles"].append(k)
        yield from self.wait(0.3, True)

    # ---- the Ghost itself
    def m_barrage(self, e):
        for i in range(5):
            f = random.choice(self.foes)
            a = aim(self, f)
            self.world["hazards"].append(Swat(self, *inside(f.x + f.vx * 0.2, f.y + f.vy * 0.2), a + random.uniform(-0.7, 0.7), 0.36, 11, 42, 200))
            yield from self.wait(0.2)

    def m_crush(self, e):
        for f in self.foes[:2]:
            for k in range(4):
                self.world["hazards"].append(Swat(self, *inside(f.x + f.vx * 0.3, f.y + f.vy * 0.3), k * math.pi / 2 + 0.78, 0.6, 7, 40, 0, 0.4))
        yield from self.wait(0.9)

    def stop(self):
        self.sword = False
        super().stop()

    def over(self, surf):
        if self.sword:
            prop(surf, "katana", self.x + math.cos(self.angle) * 40, self.y + math.sin(self.angle) * 40, 80, self.angle)


fighter("HIMENO", [("Himeno", PINE)], PINE, Himeno, (PINE, PALE))
