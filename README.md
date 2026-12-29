# Chainsaw Man Ball Fight

Run: `python main.py` (needs `pip install pygame-ce` or `pygame`).

Pick a mode (1v1, 2v2, FFA, RAID, CUP), tap a slot, tap a fighter, FIGHT.
In a match: tap **VS** (or `F`) for speed, `SPACE` rematch, `M` menu, `N` mute, `ESC` back / quit.
The **gear** has settings (stage, random events, sounds...), win stats and the Character Journal. Saved in `save.json`.

## Where things live (`ballfight/`)
- `fighters/` - one file per fighter. HP, speed and attack speed are in `super().__init__(KEY, x, y, HP, colour, size, speed, seconds between attacks)`
- `kit.py` - the toolbox they use: `dash`, `shoot`, `mark`, `summon`, `leap`, `blast`, `become` (change form)...
- `super_moves.py` - the SUPERs | `combos.py` - 2v2 team combos
- `pages.py` - settings, stats, journal (the move texts are in `MOVES`)
- `stages.py`, `events.py` - stages with hazards, random events (off by default)
- `assets/` - pictures, `assets/props/` - weapons, `assets/stages/`, `audio/`
- `sounds/` - voice clips (names are in `sounds/VOICE_CLIPS.txt`). `old/` - leftovers, safe to delete

## Adding a fighter
1. Put the cut-out pictures in `assets/`.
2. Make `fighters/name.py`: `sprite("KEY", "picture", colour, size)`, a `Kit` class with `MOVES` and `m_...` methods, and `fighter(...)` at the bottom.
3. Import it in `fighters/__init__.py`, give it a super in `super_moves.py` and texts in `pages.py`.

The weapons in `assets/props` are renders made for this game: swap any of them for your own cut-out with the same file name (pointing right).
Hit sparks: Sinestesia "Hit Animation 2" (CC0). Backgrounds in `assets/stages` are made from the panels and screenshots you sent.

## Phone version
`.github/workflows/web.yml` builds a browser version on every push to `main` and puts it on GitHub Pages. It only runs while the repo is public.
One-time setup: repo **Settings > Pages > Source: GitHub Actions**. Then open `https://<username>.github.io/<repo>/` on your phone.

A fan project for fun. Chainsaw Man belongs to Tatsuki Fujimoto / Shueisha / MAPPA; the bridge artwork is by NUll.

Snowball scene panels coloured by @FlamGraphicsART.
