import os

import pygame

# ==========================================
# WINDOW & ARENA CONFIGURATION
# ==========================================
WIDTH, HEIGHT = 540, 960            # 9:16, fits phones nicely
ARENA_W, ARENA_H = 500, 676
ARENA_SIZE = ARENA_W                # (kept for older code that assumed a square arena)
ARENA_RECT = pygame.Rect((WIDTH - ARENA_W) // 2, 202, ARENA_W, ARENA_H)
FPS = 60

# Everyone's health is multiplied by this (1.0 = the numbers written in fighters/*.py)
HP_MULT = 1.3

# Draw the coloured ball behind characters that have a picture?
SHOW_BALL_UNDER_PICTURES = False

# Character voice clips from the sounds/ folder
VOICES_ON = True
VOICE_VOLUME = 0.55

ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# Color Palette
BG_COLOR = (224, 236, 248)
WHITE = (255, 255, 255)
BLACK = (28, 28, 32)
DARK_SLATE = (32, 34, 38)
MEDUSA_PURPLE = (175, 95, 225)
DEKATSUYO_GOLD = (245, 200, 55)
HP_GREEN = (98, 198, 108)
HP_GREEN_SHINE = (138, 222, 146)
