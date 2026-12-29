"""
YORU, the War Devil (250 HP), and ASA, whose body it is.
- Passive TWO OF THEM: they swap every few attacks. Asa is clumsy, but the things she cares about make much
  better weapons, so her uniform sword is the hardest single cut in the kit.
- Passive ARMS RACE: a projectile that gets close can be grabbed and turned into her next weapon (+50%).
- LAST STAND: once, at 1 HP, America pays. 5 hits cost a citizen each instead, and every one makes her weapons 3%
  stronger.
- BUCKY: nobody feels good about it.
"""
from ..kit import *

WAR, ASAC = (226, 120, 60), (90, 130, 190)
sprite("YORU", "yoru", WAR, 1.5, "Yoru")
sprite("ASA", "asa", ASAC, 1.5, "Asa")
sprite("ASA_FULL", "asa_full", ASAC, 1.95)
sprite("YORU_SWORD", "yoru_sword", WAR, 2.0)
sprite("YORU_BANG", "yoru_bang", WAR, 1.7)
sprite("YORU_MOTHER", "yoru_mother", WAR, 1.8)
sprite("BUCKY", "bucky", (250, 224, 150), 1.4, "Bucky")
sprite("GUN", "gun", (180, 60, 60), 1.8, "Gun Devil")
sprite("LIBERTY", "liberty", (120, 170, 160), 1.8)
sprite("BANGDEVIL", "bangdevil", (200, 190, 180), 1.8)


def tank_run(owner, dmg_shell=12, dmg_run=16, shells=3):
    """A tank rolls in from the side, fires, and keeps rolling."""
    def script(c):
        e = c.near()
        d = 1 if e.x > AR.centerx - 1 and random.random() < 0.5 else random.choice((-1, 1))
        c.x, c.y = (AR.left - 90 if d > 0 else AR.right + 90), max(AR.top + 60, min(AR.bottom - 60, e.y))
        stop, got = (AR.left + 70 if d > 0 else AR.right - 70), set()
        while abs(c.x - stop) > 5:
            c.go(stop, c.y, 460)
            yield
        for _ in range(shells):
            e = c.near()
            yield from c.wait(0.24)
            c.kick = 1.0
            c.world["projectiles"].append(Shot(owner, c.x + d * 70, c.y - 24, math.atan2(e.y - c.y + 24, e.x - c.x - d * 70), 780, dmg_shell, "shell", 44, 13, burst=60, kb=420))
            boom(c.world, c.x + d * 76, c.y - 24, 40, shake=6)
        while AR.left - 110 < c.x < AR.right + 110:
            c.x += d * 520 * c.dt
            for f in c.live:
                if f not in got and abs(f.x - c.x) < 62 + f.radius * 0.6 and abs(f.y - c.y) < 40 + f.radius * 0.6 and not f.in_air:
                    got.add(f)
                    owner.hit(f, dmg_run, d * 1000, random.uniform(-250, 250))
            yield
    c = Cameo(owner, "YORU", -200, -200, script)
    c.draw = lambda s: _tank(s, c)
    return c


def _tank(surf, c):
    if not hasattr(c, "side"):
        if c.x < -150:
            return
        c.side = c.x > AR.centerx                    # came from the right: face left
    if c.side not in _TANK:
        img = pygame.image.load(os.path.join(ASSET_DIR, "props", "tank.png")).convert_alpha()
        img = pygame.transform.smoothscale(img, (164, int(164 * img.get_height() / img.get_width())))
        _TANK[c.side] = pygame.transform.flip(img, True, False) if c.side else img
    img = _TANK[c.side]
    surf.blit(img, img.get_rect(center=(int(c.x), int(c.y - 8 + math.sin(c.t * 40) * 1.2))))


_TANK = {}


FACTS = ("starfish aren't actually fish, you know", "they're related to sea urchins", "some kinds have over twenty arms", "if they lose an arm it just grows back",
         "they push their stomach OUT to eat", "they don't have a brain. or blood", "they walk on hundreds of tiny tube feet", "penguins propose with pebbles, by the way",
         "an octopus has three hearts", "sea cucumbers breathe through their butt")
BORED = ("uh huh...", "...", "is she still going?", "zzz", "can we see the penguins")


class StarFlash:
    """A see-through starfish, for the visual learners."""
    def __init__(self, n):
        self.n, self.life = n, 1.0
        self.x, self.y = random.uniform(AR.left + 120, AR.right - 120), random.uniform(AR.top + 130, AR.bottom - 130)
        self.a, self.w = random.uniform(0, 6.2), random.uniform(-0.5, 0.5)

    def update(self, dt):
        self.life -= dt / 1.15

    def draw(self, surf):
        u = 1 - self.life
        al = 150 * min(1, u / 0.15) * min(1, self.life / 0.5)
        prop(surf, f"star{self.n}", self.x, self.y, 250 + 50 * u, self.a + self.w * u, False, al)


def bubble(surf, x, y, text):
    from ..fonts import get_font
    f = get_font(15)
    words, lines, cur = text.split(), [], ""
    for w in words:
        if f.size(cur + " " + w)[0] > 150 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    w, h = max(f.size(q)[0] for q in lines) + 26, len(lines) * 18 + 18
    r = pygame.Rect(0, 0, w, h)
    r.midbottom = (int(x), int(y) - 14)
    r.clamp_ip(AR.inflate(-10, -10))
    for g, col in ((3, INK), (0, WHITE)):
        pygame.draw.polygon(surf, col, [(x - 9 - g, r.bottom - 6), (x + 9 + g, r.bottom - 6), (x, r.bottom + 13 + g)])
        pygame.draw.ellipse(surf, col, r.inflate(14 + g * 2, 8 + g * 2))
    for i, q in enumerate(lines):
        t = f.render(q, True, INK)
        surf.blit(t, t.get_rect(center=(r.centerx, r.y + 18 + i * 18)))


class Yoru(Kit):
    MOVES = {"YORU": ["spine", "grenade", "tank", "rifle", "bucky", "spear"], "ASA": ["uniform", "aquarium", "bucky", "throw"]}

    def __init__(self, x, y):
        super().__init__("YORU", x, y, 250, WAR, 24, 225.0, 1.6)
        self.turn, self.stock, self.weapon, self.grab, self.dmg_mult = 3, 0, None, 0.0, 1.1
        self.talk = None
        self.facts, self.tick, self.trip, self.fall = [], 0.0, 3.0, 0.0      # rambling left to do; next stumble; mid-stumble
        self.lives, self.spent, self.safe = 0, False, 0.0        # the American contract

    @property
    def hp_label(self):
        return f"{self.lives} LIVES LEFT" if self.lives else None

    def dying(self):
        if self.spent:
            return False
        self.spent, self.lives, self.safe = True, 5, 0.8
        self.stop()
        self.hp = 1.0
        if self.type == "ASA":
            self.become("YORU", WAR, 225.0, 1.6)
            self.dmg_mult = 1.1
        self.facts, self.talk, self.fall = [], None, 0.0
        self.turn = 99                                            # Asa doesn't get to see this
        self.world["effects"].append(Shock(self.x, self.y, 170, WAR, 0.5))
        from ..juice import BigText
        self.world["effects_top"].append(BigText("GOD BLESS AMERICA", (255, 150, 90), None, 44, 1.4, "five of them will do"))
        return True

    def receive_damage(self, amount, attacker, world):
        """On her last HP, a hit costs somebody else's life. And War makes weapons out of the dead."""
        if self.spent and self.alive and not self.in_air and self.armor > 0 and (self.safe > 0 or self.lives):
            if self.safe <= 0:
                self.lives -= 1
                self.safe = 0.15                                  # one flurry can't eat all five
                self.dmg_mult += 0.03
                self.hit_flash = 0.14
                splat(world, self.x, self.y, 12)
                SFX_HEAVY.play()
                say(world, self.x, self.y - 54, "a citizen died. +3% damage" if self.lives else "nobody left.", (255, 206, 170), 15, 0.9)
            return False
        return super().receive_damage(amount, attacker, world)

    def passive(self, dt):
        self.grab -= dt
        self.safe -= dt
        if self.type == "ASA":
            self.ramble(dt)
            self.stumble(dt)
        if self.grab <= 0 and self.type == "YORU":
            for p in self.world["projectiles"]:
                o = getattr(p, "owner", None)
                if p.alive and o is not None and getattr(o, "side_key", self.side_key) != self.side_key and dist(self, p) < self.radius + 40:
                    p.alive, self.grab, self.stock = False, 2.2, 1
                    self.say("mine now.", (255, 190, 120), 16)
                    SFX_CHARGE.play()
                    break

    def choose(self):
        self.turn -= 1
        if self.turn < 0 and not self.facts:                      # she finishes her sentence first
            if self.type == "YORU":
                self.become("ASA", ASAC, 220.0, 1.6)
                self.trip = 2.0
                self.dmg_mult, self.turn = 1.2, 2
            else:
                self.become("YORU", WAR, 225.0, 1.75)
                self.dmg_mult, self.turn = 1.1, 4
            self.world["effects"].append(Shock(self.x, self.y, 70, self.color, 0.35))
        m = super().choose()
        return super().choose() if m == "aquarium" and self.facts else m

    def ramble(self, dt):
        """Goes on in the background: she keeps walking and attacking while she talks."""
        if not self.facts or not self.foes:
            return
        self.tick -= dt
        if self.tick > 0:
            return
        self.tick = 0.8
        fact, star = self.facts.pop()
        if fact is None:
            self.talk = None
            return
        self.talk = fact
        self.world["effects"].append(StarFlash(star))
        e = self.near()
        e.apply_daze(1.6)
        Kit.hit(self, e, 5 / self.dmg_mult)
        if len(self.facts) % 2:
            say(self.world, e.x, e.y - 48, random.choice(BORED), (206, 214, 226), 15, 0.9)

    def stumble(self, dt):
        """Every 4.5s, over nothing at all, onto whoever is closest."""
        if self.fall > 0:
            self.fall -= dt
            e = self.near() if self.foes else None
            if e is not None and dist(self, e) > self.radius + e.radius - 4:
                a = aim(self, e)
                self.x += math.cos(a) * 470 * dt
                self.y += math.sin(a) * 470 * dt
                self.clamp_to_walls()
            if self.fall <= 0:
                self.slip = 0.5
                self.world["shake"] = max(self.world["shake"], 7)
                self.world["effects"].append(Shock(self.x, self.y, 84, ASAC, 0.35))
                splat(self.world, self.x, self.y, 6, (220, 214, 206), 160)
                area(self, self.foes, self.world, self.x, self.y, 74, 12, 420, daze=1.6)
            return
        self.trip -= dt
        if self.trip <= 0 and self.g is None and self.foes:       # never in the middle of a swing
            self.trip, self.fall = 4.5, 0.34
            self.say("ah--!", (200, 214, 240), 20)

    def power(self):
        """A grabbed projectile goes into this weapon."""
        k, self.stock = (1.5 if self.stock else 1.0), 0
        return k

    # ---- Yoru
    def m_spine(self, e):
        k = self.power()
        got = set()
        for i in range(3):
            self.angle = aim(self, e)
            s, t = (1 if i % 2 else -1), 0.0
            while t < 0.2:
                t += self.dt
                self.weapon = ["spine_sword", 124, s * (1.5 - 3.0 * t / 0.2)]
                self.step(self.angle, 330)
                a = self.angle + self.weapon[2]
                for f in self.foes:
                    d = (aim(self, f) - a + math.pi) % math.tau - math.pi
                    if (i, f) not in got and dist(self, f) < 128 + f.radius and abs(d) < 0.6:
                        got.add((i, f))
                        self.hit(f, (7 + i * 2) * k, math.cos(self.angle) * (90 + 260 * (i == 2)), math.sin(self.angle) * (90 + 260 * (i == 2)))
                        SFX_SLASH.play()
                yield
            yield from self.wait(0.06)

    def m_grenade(self, e):
        k = self.power()
        yield from self.wait(0.25)
        for i in range(2):
            f = random.choice(self.foes)
            self.shoot(aim(self, f), 470, 14 * k, pic="grenade", size=36, r=12, burst=74, kb=620, life=1.2, spin=9)
            yield from self.wait(0.28, True)

    def m_tank(self, e):
        self.say("TANK.", (255, 200, 140), 24)
        self.world["hazards"].append(tank_run(self, 12 * self.power()))
        yield from self.wait(0.5)

    def m_rifle(self, e):
        k = self.power()
        self.weapon = ["rifle", 1, 0]
        yield from self.wait(0.3)
        for _ in range(6):
            e = self.near()
            self.angle = aim(self, e)
            self.shoot(self.angle + random.uniform(-0.12, 0.12), 860, 7.5 * k, pic="bullet", size=26, r=9)
            SFX_GUN.play()
            self.step(self.angle + math.pi, 60)
            yield from self.wait(0.14)

    def m_spear(self, e):
        """Everything in reach becomes one enormous sword."""
        k = self.power()
        self.face("YORU_SWORD", 1.2)
        x, y = self.x, self.y
        yield from self.leap(e.x + e.vx * 0.4, e.y + e.vy * 0.4, 0.7, 210)
        self.blast(self.x, self.y, 98, 23 * k, 820, stun=0.35)
        yield from self.wait(0.25)

    def m_bucky(self, e):
        """He just wants to say hi."""
        def script(c):
            c.x, c.y = inside(self.x + 40, self.y, 20)
            say(c.world, c.x, c.y - 40, "Bucky!", (255, 236, 170), 16)
            t = 0.0
            while t < 2.6:
                t += c.dt
                f = c.near()
                c.go(f.x, f.y, 215)
                c.rot = math.sin(t * 13) * 13
                if dist(c, f) < f.radius + 20 and not f.in_air:
                    say(c.world, c.x, c.y - 50, "BUCKY...!", (255, 120, 120), 24, 1.3)
                    splat(c.world, c.x, c.y, 14, (250, 240, 220))
                    self.hit(f, 7, daze=2.6)
                    say(c.world, f.x, f.y - 76, "monster.", (210, 200, 220), 15, 1.2)
                    f.hexed = 2.6                     # the guilt
                    return
                yield
        self.summon("BUCKY", self.x, self.y, script, r=22)
        yield from self.wait(0.3)

    # ---- Asa
    def m_uniform(self, e):
        k = self.power()
        self.weapon = ["uniform_sword", 128, 0]
        yield from self.windup(0.6, e)
        yield from self.dash(aim(self, e), 840, 0.4, 31 * k, 520, home=4.5, e=e, reach=30)
        cut(self.world, self.x, self.y, self.angle, 220, (170, 200, 255))

    def m_aquarium(self, e):
        """Nobody asked. (The talking itself is in ramble.)"""
        if not self.facts:
            self.facts = [(None, 0)] + list(zip(random.sample(FACTS, 5), random.sample(range(1, 11), 5)))
            self.tick = 0.0
        yield from self.wait(0.2, True)

    def m_throw(self, e):
        for i in range(3):
            self.shoot(aim(self, e) + random.uniform(-0.2, 0.2), 620, 11, home=1.2, pic=("knife", "fork", "door")[i], size=(46, 46, 60)[i], r=13, spin=8, kb=140)
            yield from self.wait(0.16, True)

    def stop(self):
        self.weapon = None
        super().stop()

    def over(self, surf):
        for i in range(self.lives):                       # what is left of the contract
            a = -math.pi / 2 + (i - (self.lives - 1) / 2) * 0.33
            prop(surf, "bullet", self.x + math.cos(a) * 47, self.y + math.sin(a) * 47, 22, -math.pi / 2)
        if self.talk and self.type == "ASA":
            bubble(surf, self.x, self.y - self.radius * 1.4, self.talk)
        if self.weapon:
            n, size, off = self.weapon
            if n == "rifle":
                img = _rifle(self.angle)
                surf.blit(img, img.get_rect(center=(int(self.x + math.cos(self.angle) * 46), int(self.y + math.sin(self.angle) * 46))))
            else:
                a = self.angle + off
                prop(surf, n, self.x + math.cos(a) * size * 0.56, self.y + math.sin(a) * size * 0.56, size, a)
        if self.stock:
            pygame.draw.circle(surf, (255, 190, 110), (int(self.x), int(self.y)), self.radius + 14, 2)


_GUNS = {}


def _rifle(a):
    """The spined rifle (its picture points left)."""
    d = int(math.degrees(a)) // 6 * 6 % 360
    if d not in _GUNS:
        img = pygame.image.load(os.path.join(ASSET_DIR, "spinegun.png")).convert_alpha()
        img = pygame.transform.smoothscale(img, (132, int(132 * img.get_height() / img.get_width())))
        img = pygame.transform.flip(img, True, 90 < d < 270)
        _GUNS[d] = pygame.transform.rotate(img, -d)
    return _GUNS[d]


fighter("YORU", [("Yoru", WAR), (" & Asa", ASAC)], WAR, Yoru, (WAR, ASAC))
