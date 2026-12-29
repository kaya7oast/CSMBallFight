"""SETTINGS, STATS and the CHARACTER JOURNAL: everything that does not need to sit on the main menu."""
import pygame

from . import registry, store
from .audio import duck_music
from .combos import partners
from .config import WIDTH, WHITE, DEKATSUYO_GOLD
from .drawing import draw_outlined_text
from .fonts import get_font, fit_font
from .stages import DEFAULT, STAGES
from .store import SET
from .supers import SUPERS

INK = (36, 28, 32)
GREY = (198, 190, 186)

MOVES = {
    "DENJI": [("Pull the cord", "needs 60 blood. becomes CHAINSAW MAN until it runs dry"),
              ("Saws", "rush, windmill, dive. he heals 22% of the damage"),
              ("Chain swing", "hooks a wall and swings through everybody"),
              ("Chain reel", "drags you in and saws you up"),
              ("Black form", "comes back once as the real one: erases summons, HP burns away")],
    "POWER": [("Blood weapons", "big slow hammer, spears, scythe, spikes. each costs HP"),
              ("Drink", "bites, and the blood streams back to her: +24 HP"),
              ("Boast", "shouting makes her stronger. +9% damage each time"),
              ("Meowy", "jumps on your face every 3.6s: 4 scratches, dazed, slower bars"),
              ("Blood Fiend", "below 35% HP, once: heals, faster, free weapons")],
    "AKI": [("KON", "the Fox Devil bites the marked spot. costs max HP"),
            ("Nail", "three stabs on you and the Curse Devil comes"),
            ("Katana", "a long cut or a quick flurry"),
            ("Future sight", "dodges one hit every 5s"),
            ("Gun Fiend", "comes back once: bursts, arm cannon, snowballs")],
    "MAKIMA": [("Bang", "points a finger. goes through everyone"),
               ("Crush", "folds her hands and squeezes you from afar"),
               ("Fetch!", "throws a bone. you chase it into a wall and stay down"),
               ("Control", "Angel, Reze, Quanxi, Aki, Power or Denji on a leash"),
               ("Citizens", "10 people take most of a hit for her"),
               ("Birthday", "only for Power. behind the door")],
    "YORU": [("Weapons", "spine sword, grenades, spined rifle, giant sword"),
             ("Tank", "rolls in, fires three shells, rolls over you"),
             ("Arms race", "grabs a projectile: next weapon +50%"),
             ("America", "once, at 1 HP: 5 hits kill a citizen instead, +3% damage each"),
             ("Bucky", "wants to be friends. the guilt slows you down"),
             ("Asa", "best sword of all. trips onto you every 4.5s by herself"),
             ("Aquarium talk", "25 damage and a daze, while she keeps attacking")],
    "REZE": [("Human", "tosses bombs, leaves mines, one bad kiss"),
             ("The pin", "pulls it early on and becomes BOMB"),
             ("Blast dash", "explodes behind herself to go faster"),
             ("Head throw", "bowls her head at you. the body keeps fighting"),
             ("Crackers", "a string of pops that follows you"),
             ("Martyr", "at 0 HP: untouchable, then 40% of the arena blows up")],
    "QUANXI": [("Still cut", "walks through you. a second later you're cut"),
               ("Arrows", "a homing volley or a rain of them"),
               ("Blades", "blinks around you, or four swords in a circle"),
               ("Girlfriends", "Pingtsi: +20% damage taken. Long: fire. Tsugihagi: fists"),
               ("Untouchable", "10% of hits just miss")],
    "FALLING": [("Gravity", "picks a new down. you fall into that wall"),
                ("Cutlery", "knives, forks and cleavers from above"),
                ("Many arms", "three heavy chops up close"),
                ("Cellar door", "a hole into hell that pulls you in"),
                ("Trauma", "the lower your HP, the harder she hits"),
                ("Spare a head?", "loses hers at half HP and heals 56")],
    "HIMENO": [("Ghost's hands", "crawl over to you, choke you, throw you. outrun them"),
               ("Swat", "ghost arms shoot in from outside"),
               ("Payment", "at 75/50/25% HP: +1 arm, +10% damage"),
               ("Smoke break", "+25 HP, then a cloud that dazes and hurts"),
               ("Blown kiss", "10 damage and a long daze"),
               ("Take all of me", "down? the Ghost Devil fights on. it possesses, haunts, grabs")],
    "DARKNESS": [("Arms", "yours come off. you deal 35% less for 4s"),
                 ("Step", "gone, then behind you, three times"),
                 ("Croak", "stunned, bars frozen"),
                 ("Cuts", "lines through the whole arena"),
                 ("Too close", "stay in its ring 2.5s and your arms come off"),
                 ("Super", "blind for 10s, and it hunts you in the dark"),
                 ("Primal fear", "bars fill 40% slower near it. can't be pushed")],
    "SANTA": [("Dolls", "up to 4 follow her. they grab you, or break for her"),
              ("Touch", "stunned 1.8s, and you get counted as a doll"),
              ("Contracts", "Curse nail (3 = Curse Devil), Hell's doors"),
              ("Doll form", "below 60% HP: arms, heads, hugs"),
              ("Darkness flesh", "below 30%: heals whenever nobody hits her"),
              ("Weakness", "HALLOWEEN! does 40% more to that form")],
}


def _wrap(text, font, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.size(t)[0] > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


_INFO = {}


def fighter_info(key):
    """HP text + attack speed, read from the real fighter so the journal can never go out of date."""
    if key not in _INFO:
        from .teams import build_team
        t = build_team(key, "LEFT")
        hp = [int(round(f.max_hp)) for f in t.fighters if f.hud]
        txt = f"{hp[0]} each" if len(hp) > 1 and len(set(hp)) == 1 else " + ".join(map(str, hp))
        cd = getattr(t, "cd_max", None) or getattr(getattr(t, "boss", None), "cd_max", None) or next((f.cd_max for f in t.fighters if hasattr(f, "cd_max")), None)
        _INFO[key] = (txt, f"every {cd:.1f}s" if cd else "-")
    return _INFO[key]


class Pages:
    """Drawn instead of the main menu while menu.page is not MAIN. Uses the menu's button helpers."""

    def __init__(self, menu):
        self.menu = menu
        self.mode = None          # stats tab: None = all modes together
        self.key = None           # journal: fighter being read
        self.sure = 0.0           # reset asks twice

    # ---------------------------------------------------------------- input
    def act(self, a):
        m = self.menu
        if a[0] == "PAGE":
            m.page = a[1]
        elif a[0] == "STAGE":
            opts = list(STAGES) + ["RANDOM"]
            cur = SET["stage"] if SET["stage"] in opts else DEFAULT
            SET["stage"] = opts[(opts.index(cur) + 1) % len(opts)]
            store.save()
        elif a[0] == "TOGGLE":
            SET[a[1]] = not SET[a[1]]
            store.save()
            if a[1] == "music":
                duck_music(False)
        elif a[0] == "TAB":
            self.mode = a[1]
        elif a[0] == "RESET":
            if self.sure > 0:
                store.reset_stats()
                self.sure = 0.0
            else:
                self.sure = 3.0
        elif a[0] == "READ":
            self.key, m.page = a[1], "ENTRY"
        elif a[0] == "TURN":
            keys = registry.roster_keys()
            self.key = keys[(keys.index(self.key) + a[1]) % len(keys)]

    def back(self):
        self.menu.page = {"SETTINGS": "MAIN", "STATS": "SETTINGS", "JOURNAL": "SETTINGS", "ENTRY": "JOURNAL"}[self.menu.page]

    # ---------------------------------------------------------------- drawing
    def draw(self, surf, dt):
        self.sure = max(0.0, self.sure - dt)
        page = self.menu.page
        title = {"SETTINGS": "SETTINGS", "STATS": "WIN STATS", "JOURNAL": "CHARACTER JOURNAL", "ENTRY": "CHARACTER JOURNAL"}[page]
        draw_outlined_text(surf, fit_font(title, 370, 32, 18), title, (246, 104, 62), INK, (WIDTH // 2 + 20, 42), 3)
        self.menu._button(surf, pygame.Rect(16, 20, 84, 44), "BACK", (240, 110, 76), ("BACK",))
        getattr(self, "_" + page.lower())(surf)

    def _panel(self, surf, r, edge=(214, 200, 190)):
        pygame.draw.rect(surf, (52, 40, 42), r.move(0, 4), border_radius=18)
        pygame.draw.rect(surf, (255, 255, 255), r, border_radius=18)
        pygame.draw.rect(surf, edge, r, 3, border_radius=18)

    def _settings(self, surf):
        b = self.menu._button
        b(surf, pygame.Rect(24, 88, 238, 92), "JOURNAL", (190, 176, 170), ("PAGE", "JOURNAL"), "moves, supers, best partners")
        b(surf, pygame.Rect(278, 88, 238, 92), "WIN STATS", (120, 160, 210), ("PAGE", "STATS"), "who is on top?")
        stage = SET["stage"] if SET["stage"] in STAGES or SET["stage"] == "RANDOM" else DEFAULT
        note = "a new one each match" if stage == "RANDOM" else STAGES[stage]["note"]
        rows = [("STAGE", "Stage", note, None),
                ("events", "Random events", "surprises in the middle of a match", SET["events"]),
                ("music", "Music", "the background songs", SET["music"]),
                ("sfx", "Sound effects", "chainsaws, guns, hits", SET["sfx"]),
                ("voices", "Voices", "your clips from the sounds folder (see VOICE_CLIPS.txt)", SET["voices"]),
                ("shake", "Screen shake", "the camera kicks on big hits", SET["shake"]),
                ("numbers", "Damage numbers", "and other pop-up words", SET["numbers"]),
                ("moves", "Move names", "a small tag shows what everybody is using", SET["moves"]),
                ("scenes", "Finishing scenes", "when somebody loses like they did in the story", SET["scenes"]),
                ("calm", "Calm effects", "smaller sparks, no confetti bits on hits", SET["calm"])]
        for i, (k, name, sub, on) in enumerate(rows):
            r = pygame.Rect(24, 192 + i * 75, WIDTH - 48, 68)
            self._panel(surf, r)
            t = get_font(22).render(name, True, INK)
            surf.blit(t, (r.x + 20, r.y + 7))
            t = fit_font(sub, 280, 14, 10, bold=False).render(sub, True, (122, 106, 102))
            surf.blit(t, (r.x + 20, r.y + 38))
            if on is None:
                q = pygame.Rect(r.right - 152, r.y + 11, 134, 46)
                pygame.draw.rect(surf, (150, 205, 150), q, border_radius=24)
                pygame.draw.rect(surf, INK, q, 3, border_radius=24)
                draw_outlined_text(surf, fit_font(stage.title(), 118, 18, 9), stage.title(), WHITE, INK, q.center, 2)
                self.menu.hits.append((r, ("STAGE",)))
            else:
                q = pygame.Rect(r.right - 104, r.y + 13, 84, 42)
                pygame.draw.rect(surf, (250, 190, 90) if on else GREY, q, border_radius=21)
                pygame.draw.rect(surf, INK, q, 3, border_radius=21)
                kx = q.right - 21 if on else q.x + 21
                pygame.draw.circle(surf, WHITE, (kx, q.centery), 16)
                pygame.draw.circle(surf, INK, (kx, q.centery), 16, 3)
                t = get_font(13).render("ON" if on else "OFF", True, INK)
                surf.blit(t, t.get_rect(center=(q.x + 26 if on else q.right - 28, q.centery)))
                self.menu.hits.append((r, ("TOGGLE", k)))

    def _stats(self, surf):
        for i, (m, lab) in enumerate(((None, "ALL"), ("1v1", "1v1"), ("2v2", "2v2"), ("FFA", "FFA"))):
            on = self.mode == m
            self.menu._button(surf, pygame.Rect(20 + i * 127, 84, 119, 42), lab, (250, 186, 64) if on else (206, 198, 192), ("TAB", m), selected=on)
        box = pygame.Rect(20, 144, WIDTH - 40, 712)
        self._panel(surf, box)
        rows = [(k, *store.tally(k, self.mode)) for k in registry.roster_keys()]
        rows.sort(key=lambda r: (-(r[2] / r[1]) if r[1] else 1, -r[1]))
        f = get_font(12)
        for lab, x in (("FIGHTER", 72), ("WIN RATE", 246), ("WINS / FIGHTS", 400)):
            surf.blit(f.render(lab, True, (146, 126, 120)), (box.x + x - 20, box.y + 12))
        rh = min(78.0, 668 / len(rows))
        for i, (k, n, w) in enumerate(rows):
            y = box.y + 34 + i * rh
            cy = int(y + rh / 2)
            info = registry.ROSTER[k]
            if i % 2 == 0:
                pygame.draw.rect(surf, (247, 240, 232), (box.x + 8, int(y), box.width - 16, int(rh)), border_radius=10)
            self.menu._portraits(surf, k, box.x + 32, cy, 18, 48)
            t = fit_font(info["name"], 156, 16, 8).render(info["name"], True, INK)
            surf.blit(t, t.get_rect(midleft=(box.x + 58, cy)))
            bar = pygame.Rect(box.x + 226, cy - 9, 110, 18)
            pygame.draw.rect(surf, (224, 214, 206), bar, border_radius=9)
            if n:
                p = w / n
                if p > 0.02:
                    pygame.draw.rect(surf, info["bar_colors"][0], (bar.x, bar.y, max(18, int(bar.width * p)), bar.height), border_radius=9)
                t = get_font(16).render(f"{p * 100:.0f}%", True, INK)
                surf.blit(t, t.get_rect(midleft=(bar.right + 8, cy)))
            txt = f"{w} / {n}" if n else "-"
            t = get_font(15).render(txt, True, (110, 92, 90))
            surf.blit(t, t.get_rect(center=(box.right - 64, cy)))
        self.menu._button(surf, pygame.Rect(WIDTH // 2 - 130, 876, 260, 48), "SURE? TAP AGAIN" if self.sure > 0 else "RESET STATS",
                          (240, 120, 120) if self.sure > 0 else GREY, ("RESET",))

    def _journal(self, surf):
        draw_outlined_text(surf, get_font(15), "tap a fighter to read about them", WHITE, INK, (WIDTH // 2, 92), 2)
        keys = registry.roster_keys()
        cw, ch = 162, min(230, 740 // ((len(keys) + 2) // 3) - 12)
        for n, k in enumerate(keys):
            r, c = divmod(n, 3)
            box = pygame.Rect(17 + c * (cw + 10), 116 + r * (ch + 12), cw, ch)
            self._panel(surf, box, registry.ROSTER[k]["bar_colors"][0])
            self.menu._portraits(surf, k, box.centerx, box.y + (ch - 40) // 2 + 6, min(52, (ch - 56) // 3), cw)
            name = registry.ROSTER[k]["name"]
            t = fit_font(name, cw - 14, 17, 9).render(name, True, INK)
            surf.blit(t, t.get_rect(center=(box.centerx, box.bottom - 24)))
            self.menu.hits.append((box, ("READ", k)))

    def _entry(self, surf):
        k = self.key
        info = registry.ROSTER[k]
        col = info["bar_colors"][0]
        soft = tuple(int(v + (255 - v) * 0.72) for v in col[:3])
        # who
        top = pygame.Rect(20, 84, WIDTH - 40, 176)
        self._panel(surf, top, col)
        pygame.draw.rect(surf, soft, (top.x + 8, top.y + 8, 176, top.height - 16), border_radius=14)
        self.menu._portraits(surf, k, top.x + 96, top.centery, 58, 176)
        name = info["name"]
        t = fit_font(name, 276, 28, 13).render(name, True, INK)
        surf.blit(t, (top.x + 202, top.y + 16))
        hp, cd = fighter_info(k)
        n, w = store.tally(k)
        for i, (lab, val) in enumerate((("HP", hp), ("ATTACKS", cd), ("RECORD", f"{w} wins in {n}  ({100 * w / n:.0f}%)" if n else "no fights yet"))):
            y = top.y + 62 + i * 34
            t = get_font(12).render(lab, True, (146, 126, 120))
            surf.blit(t, (top.x + 202, y + 4))
            surf.blit(fit_font(val, 196, 18, 10).render(val, True, INK), (top.x + 274, y))
        # moves
        moves = MOVES.get(k, [])
        partner = partners(k)
        gap = 52 if len(partner) < 3 else 38
        ph = 40 + gap * len(partner)
        box = pygame.Rect(20, 276, WIDTH - 40, 340)
        self._panel(surf, box)
        rh = min(76, (box.height - 20) // max(1, len(moves)))
        for i, (nm, ds) in enumerate(moves):
            y = box.y + 12 + i * rh
            if i:
                pygame.draw.line(surf, (232, 220, 210), (box.x + 18, y - 1), (box.right - 18, y - 1), 2)
            t = fit_font(nm, 160, 18, 11).render(nm, True, tuple(int(v * 0.62) for v in col[:3]))
            surf.blit(t, t.get_rect(midleft=(box.x + 20, y + rh // 2)))
            f = get_font(16, bold=False)
            ls = _wrap(ds, f, 288)
            for j, ln in enumerate(ls):
                t = f.render(ln, True, INK)
                surf.blit(t, t.get_rect(midleft=(box.x + 192, y + rh // 2 + int((j - (len(ls) - 1) / 2) * 21))))
        # super
        sp = pygame.Rect(20, 632, WIDTH - 40, 88)
        self._panel(surf, sp, DEKATSUYO_GOLD)
        cls = SUPERS[k]
        surf.blit(get_font(13).render("SUPER", True, (226, 140, 40)), (sp.x + 20, sp.y + 12))
        surf.blit(fit_font(cls.title, 456, 23, 12).render(cls.title, True, INK), (sp.x + 20, sp.y + 28))
        t = fit_font(cls.tag, 456, 14, 9, bold=False).render(cls.tag, True, (122, 106, 102))
        surf.blit(t, (sp.x + 20, sp.y + 60))
        # partners
        pp = pygame.Rect(20, 736, WIDTH - 40, ph)
        self._panel(surf, pp, (120, 160, 210))
        surf.blit(get_font(13).render("2v2 TIP: TEAM COMBO WITH...", True, (90, 130, 200)), (pp.x + 20, pp.y + 11))
        for i, (other, c) in enumerate(partner):
            y = pp.y + 4 + gap + i * gap
            self.menu._portraits(surf, other, pp.x + 50, y, 20 if gap > 40 else 14, 72)
            nm = registry.ROSTER[other]["name"]
            surf.blit(fit_font(nm, 380, 18, 11).render(nm, True, INK), (pp.x + 92, y - 20))
            surf.blit(fit_font(c.title, 380, 15, 10).render(c.title, True, (226, 140, 40)), (pp.x + 92, y + 2))
        self.menu._button(surf, pygame.Rect(20, 894, 150, 46), "PREV", (190, 176, 170), ("TURN", -1))
        self.menu._button(surf, pygame.Rect(WIDTH - 170, 894, 150, 46), "NEXT", (190, 176, 170), ("TURN", 1))
