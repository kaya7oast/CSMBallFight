"""
DENJI (295 HP). Three forms.
Human: brawls and lets Pochita bite. As soon as he has blood to burn he pulls the cord.
CHAINSAW MAN: heals 22% of what he deals and refills BLOOD with it. BLOOD drains all the time; at zero he is just Denji
  again until it comes back.
THE BLACK CHAINSAW MAN: once, when Denji should have died. Huge, fast, erases summons and projectiles, eats people to
  heal, and burns his own HP away the whole time.
"""
from ..kit import *

ORANGE, SAW, BLACKC = (236, 142, 52), (228, 92, 44), (150, 30, 40)
sprite("DENJI", "denji", ORANGE, 1.5, "Denji")
sprite("DENJI_FULL", "denji_full", ORANGE, 1.9)
sprite("CSM_FULL", "csm_full", SAW, 1.9)
sprite("BLACK_FULL", "black_full", BLACKC, 1.9)
sprite("CSM", "csm", SAW, 2.05, "Chainsaw Man")
sprite("BLACK_CSM", "black", BLACKC, 1.95, "Chainsaw Man")
sprite("POCHITA", "pochita", ORANGE, 1.4, "Pochita")
sprite("BEAM_RIDE", "beam_ride", (70, 130, 210), 1.7, "Beam")


class Denji(Kit):
    MOVES = {
        "DENJI": ["brawl", "pochita", "cheapshot"],
        "CSM": ["rush", "swing", "reel", "dive", "windmill"],
        "BLACK_CSM": ["rip", "howl", "devour", "rip"],
    }

    def __init__(self, x, y):
        super().__init__("DENJI", x, y, 295, ORANGE, 24, 225.0, 1.75)
        self.blood, self.went, self.hook = 55.0, False, None      # hook = where the chain is attached
        self.pet, self.nip = [x, y], 2.5

    def passive(self, dt):
        if self.type == "CSM":
            self.blood -= 6.5 * dt
            if self.blood <= 0 and self.g is None:
                self.become("DENJI", ORANGE, 225.0, 1.75, 24)
                self.say("outta blood...", (240, 150, 150), 16)
        elif self.type == "DENJI":
            self.blood = min(100.0, self.blood + 9 * dt)
        else:
            self.hp -= 7 * dt                    # he can't stay for long
            if self.hp <= 0:
                self.hp = 0.0
        if self.type != "BLACK_CSM":               # Pochita trots along and nips whoever is close
            tx, ty = self.x - 40, self.y + 26
            self.pet[0] += (tx - self.pet[0]) * min(1, 4 * dt)
            self.pet[1] += (ty - self.pet[1]) * min(1, 4 * dt)
            self.nip -= dt
            if self.nip <= 0 and self.type == "DENJI":
                for e in self.foes:
                    if math.hypot(e.x - self.pet[0], e.y - self.pet[1]) < e.radius + 34:
                        self.nip = 1.6
                        self.hit(e, 4)
                        break

    def choose(self):
        if self.type == "DENJI" and self.blood >= 60:
            return "pull"
        return super().choose()

    def landed(self, e, dmg):
        if self.type == "CSM":
            self.heal(dmg * 0.22, False)
            self.blood = min(100.0, self.blood + dmg * 0.75)
            splat(self.world, e.x, e.y, 4)

    def dying(self):
        if self.went:
            return False
        self.went = True
        self.stop()
        self.hp = self.max_hp * 0.35
        self.become("BLACK_CSM", BLACKC, 300.0, 1.15, 30)
        self.dmg_mult = 1.25
        boom(self.world, self.x, self.y, 190, (150, 20, 30), 16)
        splat(self.world, self.x, self.y, 26)
        from ..juice import BigText
        self.world["effects_top"].append(BigText("HE'S HERE", (255, 70, 70), None, 54, 1.3, "the real Chainsaw Man"))
        return True

    # ---- human
    def m_pull(self, e):
        self.say("PULL!", (255, 200, 90), 22)
        SFX_CHARGE.play()
        yield from self.wait(0.45)
        self.become("CSM", SAW, 250.0, 1.5, 26)
        self.blood = max(self.blood, 80.0)
        self.blast(self.x, self.y, 92, 12, 700)
        splat(self.world, self.x, self.y, 16)
        SFX_REV.play()

    def m_brawl(self, e):
        for i in range(3):
            yield from self.windup(0.1, e)
            yield from self.dash(aim(self, e), 620, 0.2, 6 + i * 2, 260 if i == 2 else 60, home=5, e=e, reach=14, stop=True)

    def m_pochita(self, e):
        self.say("sic 'em, Pochita!", (255, 190, 110), 15)
        x, y = self.pet
        for _ in range(3):
            e = self.near()
            while math.hypot(e.x - self.pet[0], e.y - self.pet[1]) > e.radius + 12 and e.alive:
                a = math.atan2(e.y - self.pet[1], e.x - self.pet[0])
                self.pet[0] += math.cos(a) * 620 * self.dt
                self.pet[1] += math.sin(a) * 620 * self.dt
                yield "roam"
            self.hit(e, 6)
            SFX_SLASH.play()
            a = random.uniform(0, math.tau)
            for _ in range(9):
                self.pet[0] += math.cos(a) * 420 * self.dt
                self.pet[1] += math.sin(a) * 420 * self.dt
                yield "roam"

    def m_cheapshot(self, e):
        yield from self.windup(0.25, e)
        yield from self.dash(aim(self, e), 700, 0.35, 11, 380, home=4, e=e, daze=1.2, stop=True)
        if self.struck:
            self.say("right in the nuts!", (255, 220, 120), 16)

    # ---- Chainsaw Man
    def m_rush(self, e):
        SFX_REV.play()
        yield from self.windup(0.22, e)
        for _ in range(3):
            e = self.near()
            yield from self.dash(aim(self, e), 760, 0.3, 8, 120, home=6, e=e, reach=18)

    def m_windmill(self, e):
        SFX_REV.play()
        t, tick = 1.2, 0.0
        while t > 0:
            t -= self.dt
            tick -= self.dt
            self.spin, self.spin_sink, self.spin_at = self.spin + 1300 * self.dt, 0.0, self.world["time"]
            self.step(aim(self, self.near()), 250)
            if tick <= 0:
                tick = 0.17
                for f in self.foes:
                    if dist(self, f) < self.radius + f.radius + 36:
                        self.hit(f, 4.5)
            yield

    def m_dive(self, e):
        yield from self.windup(0.15, e)
        SFX_REV.play()
        yield from self.leap(e.x + e.vx * 0.3, e.y + e.vy * 0.3, 0.55, 190)
        self.blast(self.x, self.y, 98, 20, 520, stun=0.35)

    def m_swing(self, e):
        """Shoots a chain into the wall and swings through everybody on it."""
        side = 1 if e.x > self.x else -1
        ax, ay = (AR.right if side > 0 else AR.left), max(AR.top + 60, min(AR.bottom - 60, (self.y + e.y) / 2 + random.uniform(-90, 90)))
        self.hook, u = [self.x, self.y], 0.0
        SFX_WHOOSH.play()
        while u < 1:                                   # the chain flies out
            u = min(1.0, u + self.dt / 0.18)
            self.hook = [self.x + (ax - self.x) * u, self.y + (ay - self.y) * u]
            yield
        self.hook = [ax, ay]
        SFX_REV.play()
        r, a = math.hypot(self.x - ax, self.y - ay), math.atan2(self.y - ay, self.x - ax)
        want = math.atan2(e.y - ay, e.x - ax)
        d = (want - a + math.pi) % math.tau - math.pi
        turn = 1 if d >= 0 else -1
        got, gone = set(), 0.0
        while gone < 2.3:
            w = 5.4 * self.dt
            gone += w
            a += turn * w
            r += (max(150, math.hypot(e.x - ax, e.y - ay)) - r) * min(1, 5 * self.dt)
            self.x, self.y = ax + math.cos(a) * r, ay + math.sin(a) * r
            self.trail()
            for f in self.foes:
                if f not in got and dist(self, f) < self.radius + f.radius + 20:
                    got.add(f)
                    self.hit(f, 16, math.cos(a + turn * 1.57) * 800, math.sin(a + turn * 1.57) * 800)
            if self.clamp_to_walls() and gone > 0.9:
                break
            yield
        self.hook = None
        self.vx, self.vy = math.cos(a + turn * 1.57) * self.base_speed, math.sin(a + turn * 1.57) * self.base_speed

    def m_reel(self, e):
        """Hooks somebody, drags them in and saws."""
        self.hook, u, x, y = [self.x, self.y], 0.0, self.x, self.y
        SFX_WHOOSH.play()
        while u < 1 and e.alive:
            u = min(1.0, u + self.dt / 0.24)
            self.hook = [self.x + (e.x - self.x) * u, self.y + (e.y - self.y) * u]
            yield
        if e.alive and not e.in_air:
            self.hit(e, 5, stun=0.9)
            while e.alive and dist(self, e) > self.radius + e.radius and not e.in_air and e.stun_timer > 0:
                a = aim(e, self)
                e.x += math.cos(a) * 820 * self.dt
                e.y += math.sin(a) * 820 * self.dt
                self.hook = [e.x, e.y]
                yield
            self.hook = None
            SFX_REV.play()
            for i in range(4):
                if e.alive and dist(self, e) < self.radius + e.radius + 40:
                    self.hit(e, 4.5, *(((e.x - self.x) * 14, (e.y - self.y) * 14) if i == 3 else (0, 0)))
                yield from self.wait(0.1)
        self.hook = None

    # ---- the real one
    def m_rip(self, e):
        for _ in range(3):
            e = self.near()
            a = random.uniform(0, math.tau)
            x0, y0 = self.x, self.y
            self.x, self.y = inside(e.x + math.cos(a) * 80, e.y + math.sin(a) * 80, self.radius)
            for k in range(4):
                self.ghost.append((x0 + (self.x - x0) * k / 4, y0 + (self.y - y0) * k / 4, self.type, 0.2))
            cut(self.world, e.x, e.y, a + 1.57, 190, (255, 90, 90))
            SFX_SLASH.play()
            self.hit(e, 11)
            splat(self.world, e.x, e.y, 6)
            yield from self.wait(0.2)

    def m_howl(self, e):
        self.say("VRRRRRRRRR!!", (255, 80, 80), 26)
        SFX_REV.play()
        yield from self.wait(0.35)
        w, n = self.world, 0
        for key in ("projectiles", "hazards", "floor"):       # what he eats never existed
            for o in w[key]:
                if o is not w["super"] and hasattr(o, "owner") and getattr(o.owner, "side_key", self.side_key) != self.side_key and o.alive:
                    o.alive, n = False, n + 1
                    splat(w, o.x, o.y, 5, (60, 50, 60))
        if n:
            self.say("ERASED", (255, 255, 255), 24)
        self.blast(self.x, self.y, 150, 12, 900, daze=1.5)

    def m_devour(self, e):
        yield from self.windup(0.15, e)
        yield from self.dash(aim(self, e), 900, 0.45, 20, 0, home=7, e=e, stun=0.7, stop=True)
        if self.struck:
            self.heal(16)
            self.say("CHOMP", (255, 110, 110), 24)
            splat(self.world, self.struck[0].x, self.struck[0].y, 14)

    def stop(self):
        self.hook = None
        super().stop()

    def under(self, surf):
        if self.hook:
            chain(surf, self.x, self.y, *self.hook)
        if self.type != "BLACK_CSM":
            flip = self.pet[0] < self.x - 60
            pic(surf, "POCHITA", self.pet[0], self.pet[1] - abs(math.sin(self.age * 9)) * 4, 13, 0, not flip)

    def over(self, surf):
        if self.type != "BLACK_CSM":                          # BLOOD gauge
            r = pygame.Rect(int(self.x) - 24, int(self.y + self.radius * 1.5) + 4, 48, 6)
            pygame.draw.rect(surf, INK, r.inflate(2, 2), border_radius=4)
            pygame.draw.rect(surf, BLOOD, (r.x, r.y, int(48 * max(0, self.blood) / 100), 6), border_radius=3)


fighter("DENJI", [("Denji", ORANGE)], ORANGE, Denji, (ORANGE, SAW))
