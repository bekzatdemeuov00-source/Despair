import pygame
import math
import array
import os
import sys

def _get_base_dir():
    """Get the base directory — works both from source and PyInstaller bundle."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _make_music_fallback():
    """Generates procedural music without numpy using sin waves."""
    rate = 44100
    dur = 4  # seconds loop
    n = rate * dur
    buf = array.array('h')
    for i in range(n):
        t = i / rate
        v = (math.sin(2*math.pi*55*t)*0.4 +
             math.sin(2*math.pi*82.5*t)*0.25 +
             math.sin(2*math.pi*110*t)*0.15 +
             math.sin(2*math.pi*27.5*t)*0.2)
        buf.append(int(v * 6000))
    return pygame.mixer.Sound(buffer=buf)

def _make_music_numpy():
    """Generates procedural music efficiently using numpy."""
    import numpy as np
    rate = 44100
    dur = 4
    t = np.linspace(0, dur, rate*dur, False)
    wave = (np.sin(2*np.pi*55*t)*0.4 +
            np.sin(2*np.pi*82.5*t)*0.25 +
            np.sin(2*np.pi*110*t)*0.15 +
            np.sin(2*np.pi*27.5*t)*0.2)
    samples = (wave * 6000).astype(np.int16)
    return pygame.sndarray.make_sound(samples)

def init_sound():
    """Initializes pygame mixer and starts playing background music."""
    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    except Exception as e:
        print(f"Warning: Could not initialize mixer: {e}")
        return

    base_dir = _get_base_dir()
    
    # Try multiple paths for the music file
    music_paths = [
        os.path.join(base_dir, "c26baac1db252bd.mp3"),
        r"C:\Users\Jack\OneDrive\Документы\vscode\despair 1\c26baac1db252bd.mp3",
        "c26baac1db252bd.mp3",
    ]
    
    for music_path in music_paths:
        if os.path.exists(music_path):
            try:
                pygame.mixer.music.load(music_path)
                pygame.mixer.music.set_volume(0.25)
                pygame.mixer.music.play(loops=-1)
                print(f"[SOUND] Playing background music: {music_path}")
                return
            except Exception as e:
                print(f"[SOUND] Failed to load {music_path}: {e}")
                continue
    
    print("[SOUND] Music file not found at any path, trying fallback...")
    for p in music_paths:
        print(f"  Checked: {p} -> exists={os.path.exists(p)}")

    # Fallback to procedural synthesizer drone
    bg_music = None
    try:
        bg_music = _make_music_numpy()
    except Exception:
        try:
            bg_music = _make_music_fallback()
        except Exception as e:
            print(f"Warning: Could not generate procedural music: {e}")

    if bg_music:
        bg_music.set_volume(0.15)  # Quieter fallback
        bg_music.play(loops=-1)
