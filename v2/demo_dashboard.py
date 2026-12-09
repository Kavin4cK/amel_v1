"""
Traffic probability dashboard for a directly overhead-mounted intersection camera.

This dashboard displays the contents of data/data.json.
It does not access the camera or save images/screenshots.

Controls:
  R       Generate a fresh synthetic demonstration sample
  Q/ESC  Quit

Run:
  /usr/bin/python3 demo_dashboard.py
"""

import json
import os
import random
from collections import deque

import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "data", "data.json")

# Direction labels are defined from the overhead camera's view:
# NORTH = traffic entering from the top edge of the image,
# SOUTH = bottom edge, EAST = right edge, WEST = left edge.
DIRECTIONS = ("NORTH", "SOUTH", "EAST", "WEST")
MOVEMENTS = ("left", "straight", "right")

BASELINE = {
    "NORTH": (30, 50, 20),
    "SOUTH": (25, 55, 20),
    "EAST":  (40, 35, 25),
    "WEST":  (20, 60, 20),
}

# ------------------------- DISPLAY -------------------------

pygame.init()
info = pygame.display.Info()
screen_w = info.current_w if info.current_w > 0 else 480
screen_h = info.current_h if info.current_h > 0 else 320
if screen_w >= 700 or screen_h >= 450:
    screen_w, screen_h = 480, 320

WIDTH, HEIGHT = screen_w, screen_h
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Overhead Traffic Analyzer")

BG = (13, 19, 29)
CARD = (27, 37, 51)
EDGE = (55, 73, 94)
WHITE = (240, 244, 249)
GREEN = (78, 220, 145)
CYAN = (83, 190, 240)
YELLOW = (255, 198, 88)
MUTED = (160, 176, 194)
TRACK = (52, 66, 83)
ORANGE = (245, 158, 80)

SCALE = min(WIDTH / 480.0, HEIGHT / 320.0)

def font(size, bold=False):
    return pygame.font.SysFont("DejaVu Sans", max(8, int(size * SCALE)), bold=bold)

title_font = font(18, True)
heading_font = font(13, True)
body_font = font(10)
tiny_font = font(8)

def text(surface, value, used_font, colour, x, y):
    surface.blit(used_font.render(str(value), True, colour), (int(x), int(y)))

# --------------------------- DATA --------------------------

history = {
    d: {m: deque(maxlen=8) for m in MOVEMENTS}
    for d in DIRECTIONS
}

def normalise(counts):
    total = sum(counts)
    if total <= 0:
        return [0.0, 0.0, 0.0]
    return [v * 100.0 / total for v in counts]

def probabilities_for(direction, data):
    counts = [int(data["traffic_counts"][direction][m]) for m in MOVEMENTS]
    return normalise(counts)

def point_average(direction, movement):
    values = history[direction][movement]
    return sum(values) / len(values) if values else 0.0

def seed_history(data):