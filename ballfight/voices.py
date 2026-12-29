"""
Character voice clips (sounds/ folder, .ogg or .wav).

speak("POWER", "super") plays power_super.ogg if it exists; missing clips are silently skipped, so
anything can call it freely. The full list of names is in sounds/VOICE_CLIPS.txt. Each speaker (the part before the first "_") has a short cooldown
so the same character doesn't talk over themselves. Turn everything off with VOICES_ON in config.
"""
import os
import random

import pygame

from .config import VOICES_ON, VOICE_VOLUME
from .audio import SETTINGS
from .store import SET

SOUND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sounds")
_SOUNDS = {}
_last_spoke = {}


def init_voices():
    if not VOICES_ON or not pygame.mixer.get_init() or not os.path.isdir(SOUND_DIR):
        return
    try:
        pygame.mixer.set_num_channels(24)
    except Exception:
        pass
    for fname in os.listdir(SOUND_DIR):
        stem, ext = os.path.splitext(fname)
        if ext.lower() not in (".ogg", ".wav", ".mp3"):
            continue
        try:
            snd = pygame.mixer.Sound(os.path.join(SOUND_DIR, fname))
            snd.set_volume(VOICE_VOLUME)
            _SOUNDS[stem.strip().lower().replace(" ", "_").replace("-", "_")] = snd
        except Exception as e:
            print(f"[Voice Warning] {fname}: {e}")
    print(f"[Voices] loaded {len(_SOUNDS)} clips")


def has_voice(name):
    return name in _SOUNDS


def play_voice(*names, cooldown=0.8, maxtime=0):
    """Play one of the given clips at random (only ones that exist). Speaker cooldown in seconds."""
    if SETTINGS["mute"] or not SET["voices"]:
        return False
    have = [n for n in names if n in _SOUNDS]
    if not have:
        return False
    name = random.choice(have)
    speaker = name.split("_")[0]
    now = pygame.time.get_ticks() / 1000.0
    if now - _last_spoke.get(speaker, -99) < cooldown:
        return False
    _last_spoke[speaker] = now
    _SOUNDS[name].play(maxtime=maxtime)
    return True


def speak(key, what, cooldown=0.0):
    """speak("DENJI", "super") plays denji_super, denji_super2, denji_super3... whichever exist (see sounds/VOICE_CLIPS.txt)."""
    if not _SOUNDS or not key:
        return False
    n = f"{key}_{what}".lower()
    return play_voice(n, *(f"{n}{i}" for i in range(1, 10)), cooldown=cooldown)
