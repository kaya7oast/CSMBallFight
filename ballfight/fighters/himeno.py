"""
HIMENO (305 HP). Her contract is with the Ghost Devil, and it always wants another piece of her.
- GHOST'S ARM: nobody can see it. It just has you by the neck.
- Passive PAYMENT: at 75 / 50 / 25% HP the Ghost takes a body part: one more arm in every attack and +10% damage.
- The GHOST: climbs inside you, goes straight through you, reaches up through the floor, brings one big hand down.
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


class Grave:
    """A patch of floor with arms in it. Whoever steps there is held by the ankles."""
    def __init__(self, owner, x, y):
        self.owner, self.x, self.y, self.t, self.alive, self.got, self.k = owner, x, y, 0.0, True, None, random.uniform(0, 6)

    def update(self, dt, enemies, world):
        self.t += dt
        if self.got is None and 0.6 < self.t < 3.6:
            for e in enemies:
                if e.alive and not e.in_air and dist(self, e) < 24 + e.radius * 0.7:
                    self.got = e
                    self.owner.hit(e, 10, stun=0.55)
                    say(world, e.x, e.y - 50, "grabbed", PALE, 15, 0.6)
                    self.t = max(self.t, 3.1)
                    break
        self.alive = self.t < 3.9 and self.owner.alive

    def draw(self, surf):
        k = min(1.0, max(0.0, (self.t - 0.45) / 0.2), max(0.0, (3.9 - self.t) / 0.25))
        q = min(1.0, self.t / 0.3, max(0.0, (3.9 - self.t) / 0.25))
        pygame.draw.ellipse(surf, (12, 18, 24), (self.x - 32 * q, self.y - 14 * q, 64 * q, 30 * q))
        pygame.draw.ellipse(surf, PALE, (self.x - 32 * q, self.y - 14 * q, 64 * q, 30 * q), 2)
        if k > 0:
            for i in (-1, 0, 1):
                a = -math.pi / 2 + i * 0.42 + 0.16 * math.sin(self.t * 7 + i * 2 + self.k)
                hand(surf, self.x + i * 14 + math.cos(a) * 30 * k, self.y + math.sin(a) * 34 * k, a, 8 + 16 * k, 235)


class Palm:
    """One enormous hand comes down on somebody."""
    AIM, FALL = 0.62, 0.95

    def __init__(self, owner, e):
        self.owner, self.e, self.x, self.y, self.t, self.alive, self.hit = owner, e, e.x, e.y, 0.0, True, False

    def update(self, dt, enemies, world):
        self.t += dt
        if self.t < self.AIM and self.e.alive:
            k = min(1, 9 * dt)
            self.x, self.y = self.x + (self.e.x - self.x) * k, self.y + (self.e.y - self.y) * k
        if self.t >= self.FALL and not self.hit:
            self.hit = True
            boom(world, self.x, self.y, 150, PALE, 16)
            for e in enemies:
                if e.alive and not e.in_air and dist(self, e) < 92 + e.radius * 0.5:
                    self.owner.hit(e, 22, stun=0.7)
        self.alive = self.t < self.FALL + 0.5 and self.owner.alive

    def draw(self, surf):
        u = min(1.0, self.t / self.FALL)
        r = int(30 + 66 * u)
        pygame.draw.circle(surf, PALE, (int(self.x), int(self.y)), 96, 2)
        q = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(q, (8, 14, 20, int(170 * u)), (r, r), r)
        surf.blit(q, (int(self.x) - r, int(self.y) - r))
        d = max(0.0, self.FALL - self.t) / 0.16
        if d < 1 or self.hit:
            hand(surf, self.x, self.y - 18 - 620 * (0 if self.hit else d), math.pi / 2, 118, 245 * min(1, (self.FALL + 0.5 - self.t) / 0.25))


class Himeno(Kit):
    MOVES = {"HIMENO": ["choke", "swat", "smoke", "cut", "kiss", "choke"], "GHOST": ["puppet", "through", "graves", "palm", "barrage"]}

    def __init__(self, x, y):
        super().__init__("HIMENO", x, y, 305, PINE, 24, 222.0, 2.25)
        self.paid, self.sword, self.gone = 0, False, False
        self.fade, self.ride, self.lane, self.rush = 255, None, None, None

    def passive(self, dt):
        if self.type == "HIMENO" and self.paid < 3 and self.hp < self.max_hp * (0.75 - 0.25 * self.paid):
            say(self.world, self.x, self.y - 56, f"the Ghost took {PARTS[self.paid]}", (170, 214, 224), 15, 1.4)
            self.paid += 1
            self.dmg_mult += 0.1
            splat(self.world, self.x, self.y, 10)
        if self.type == "GHOST":
            self.hp = max(0.0, self.hp - 7.5 * dt)              # it only stays until the payment runs out

    def dying(self):
        if self.gone:
            return False
        self.gone = True
        self.stop()
        self.hp = self.max_hp * 0.48
        self.become("GHOST", PALE, 150.0, 0.95, 32)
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
    def vanish(self, t, a=0):
        """Fade to alpha a over t seconds."""
        a0, u = self.fade, 0.0
        while u < 1:
            u = min(1.0, u + self.dt / t)
            self.fade = a0 + (a - a0) * u
            yield

    def m_puppet(self, e):
        """It climbs inside you, and then you are the one doing it."""
        yield from self.vanish(0.3, 60)
        t = 0.0
        while t < 1.2 and e.alive and dist(self, e) > 26:
            t += self.dt
            self.step(aim(self, e), 520)
            yield
        if not e.alive or dist(self, e) > 60 or e.in_air:
            yield from self.vanish(0.2, 255)
            return
        self.ride = e
        SFX_CHARGE.play()
        say(self.world, e.x, e.y - 56, "it's inside me", PALE, 18, 1.0)
        yield from self.wait(0.3)
        for i in range(3):
            if not e.alive:
                break
            d = [(AR.right - e.x, 1, 0), (e.x - AR.left, -1, 0), (AR.bottom - e.y, 0, 1), (e.y - AR.top, 0, -1)]
            _, dx, dy = max(d)                            # the wall that is furthest away
            f = Fall(self, e, dx, dy, 12)
            f.v = 620.0
            self.world["hazards"].append(f)
            t = 0.0
            while t < 0.5 and e.alive:
                t += self.dt
                self.x, self.y = e.x, e.y
                yield
        self.ride = None
        self.x, self.y = inside(e.x + 60, e.y - 60, self.radius)
        yield from self.vanish(0.2, 255)

    def m_through(self, e):
        """Walls, floors and people are all the same to it."""
        for i in range(3):
            e = self.near()
            a = random.choice((0, math.pi / 2, math.pi, -math.pi / 2, 0.8, -0.8, 2.3, -2.3))
            tx, ty = inside(e.x + e.vx * 0.25, e.y + e.vy * 0.25)
            self.lane = [tx, ty, a, 0.0]
            yield from self.vanish(0.16, 0)
            t = 0.0
            while t < 0.36:
                t += self.dt
                self.lane[3] = t / 0.36
                yield
            SFX_WHOOSH.play()
            got, d = set(), -430.0
            while d < 430:
                d += 2100 * self.dt
                self.rush = (tx + math.cos(a) * d, ty + math.sin(a) * d)
                for f in self.foes:
                    if f not in got and math.hypot(f.x - self.rush[0], f.y - self.rush[1]) < 58 + f.radius:
                        got.add(f)
                        if self.hit(f, 13, math.cos(a) * 160, math.sin(a) * 160, daze=1.0):
                            f.cd_slow_timer = max(f.cd_slow_timer, 1.0)
                yield
            self.rush = self.lane = None
            self.x, self.y = inside(tx + math.cos(a) * 170, ty + math.sin(a) * 170, self.radius)
        yield from self.vanish(0.16, 255)

    def m_graves(self, e):
        """Arms come up through the floor. Watch your step."""
        SFX_CHARGE.play()
        for i in range(11):
            f = random.choice(self.foes)
            x, y = (f.x + f.vx * 0.5, f.y + f.vy * 0.5) if i % 4 == 0 else (random.uniform(AR.left + 40, AR.right - 40), random.uniform(AR.top + 50, AR.bottom - 40))
            self.world["floor"].append(Grave(self, *inside(x, y, 34)))
            yield from self.wait(0.07)
        yield from self.wait(0.3)

    def m_palm(self, e):
        """One hand. A big one."""
        p = Palm(self, e)
        self.world["hazards"].append(p)
        while p.alive:
            yield

    def m_barrage(self, e):
        for i in range(5):
            f = random.choice(self.foes)
            a = aim(self, f)
            self.world["hazards"].append(Swat(self, *inside(f.x + f.vx * 0.2, f.y + f.vy * 0.2), a + random.uniform(-0.7, 0.7), 0.36, 11, 42, 200))
            yield from self.wait(0.2)

    def stop(self):
        self.sword, self.fade, self.ride, self.lane, self.rush = False, 255, None, None, None
        super().stop()

    def draw(self, surf, enemies):
        if self.alive and self.fade < 250:
            self.under(surf)
            if self.fade > 8 and not self.ride:
                pic(surf, self.type, self.x, self.y, self.radius * 1.1, 0, False, self.fade)
            self.over(surf)
        else:
            super().draw(surf, enemies)

    def under(self, surf):
        if self.lane:
            x, y, a, k = self.lane
            c, q = math.cos(a), math.sin(a)
            for o in (-58, 58):                           # the lane it is about to come down
                pygame.draw.line(surf, PALE, (x - q * o - c * 420, y + c * o - q * 420), (x - q * o - c * (420 - 840 * k), y + c * o - q * (420 - 840 * k)), 3)

    def over(self, surf):
        if self.sword:
            prop(surf, "katana", self.x + math.cos(self.angle) * 40, self.y + math.sin(self.angle) * 40, 80, self.angle)
        if self.rush:
            x, y = self.rush
            a = self.lane[2] if self.lane else 0
            for k in range(3, 0, -1):
                pic(surf, "GHOST_BIG", x - math.cos(a) * 46 * k, y - math.sin(a) * 46 * k, 62, 0, math.cos(a) < 0, 120 - 30 * k)
            pic(surf, "GHOST_BIG", x, y, 66, 0, math.cos(a) < 0, 240)
        if self.ride:                                     # its face over yours, its hands on your strings
            e = self.ride
            pic(surf, "GHOST", e.x, e.y - 34, 40, 6 * math.sin(self.age * 9), False, 150)
            for a in (0.5, math.pi - 0.5, 1.1, math.pi - 1.1):
                hand(surf, e.x - math.cos(a) * 12, e.y - 4, a, 26, 220)


fighter("HIMENO", [("Himeno", PINE)], PINE, Himeno, (PINE, PALE))
