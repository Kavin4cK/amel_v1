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
    """Seed the rolling average from the current sample."""
    for d in DIRECTIONS:
        probs = probabilities_for(d, data)
        for m, p in zip(MOVEMENTS, probs):
            history[d][m].append(p)

def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    # Validate the required shape instead of silently showing misleading data.
    for direction in DIRECTIONS:
        if direction not in data.get("traffic_counts", {}):
            raise ValueError(f"Missing direction in data.json: {direction}")
        for movement in MOVEMENTS:
            if movement not in data["traffic_counts"][direction]:
                raise ValueError(f"Missing {direction}.{movement} in data.json")
    return data

def save_data(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    temp_file = DATA_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    os.replace(temp_file, DATA_FILE)

def generate_synthetic_sample(data):
    """Create varied integer counts around the supplied baseline percentages."""
    sample = int(data.get("sample_number", 0)) + 1
    counts_by_direction = {}

    for direction in DIRECTIONS:
        baseline = BASELINE[direction]
        total_count = random.randint(180, 520)

        # Gamma sampling varies each movement while keeping the baseline trend.
        weights = [
            random.gammavariate(max(1.2, p / 8.0), 1.0)
            for p in baseline
        ]
        weight_sum = sum(weights)
        shares = [w / weight_sum for w in weights]

        counts = [round(total_count * share) for share in shares]
        counts[-1] += total_count - sum(counts)
        counts_by_direction[direction] = dict(zip(MOVEMENTS, counts))

    data["mode"] = "synthetic_demo"
    data["sample_number"] = sample
    data["camera_mount"] = "direct_overhead"
    data["direction_reference"] = {
        "NORTH": "top edge of camera image",
        "SOUTH": "bottom edge of camera image",
        "EAST": "right edge of camera image",
        "WEST": "left edge of camera image"
    }
    data["traffic_counts"] = counts_by_direction
    data["probabilities_percent"] = {
        d: {
            m: round(p, 2)
            for m, p in zip(MOVEMENTS, normalise(
                [counts_by_direction[d][m] for m in MOVEMENTS]
            ))
        }
        for d in DIRECTIONS
    }
    save_data(data)

    for d in DIRECTIONS:
        for m, p in data["probabilities_percent"][d].items():
            history[d][m].append(p)

    return data

# --------------------------- DRAW --------------------------

def draw_card(direction, x, y, w, h, data):
    pygame.draw.rect(screen, CARD, (x, y, w, h), border_radius=7)
    pygame.draw.rect(screen, EDGE, (x, y, w, h), 1, border_radius=7)

    pad = max(5, int(8 * SCALE))
    text(screen, direction, heading_font, YELLOW, x + pad, y + 4)

    counts = data["traffic_counts"][direction]
    total = sum(int(counts[m]) for m in MOVEMENTS)
    text(screen, f"N={total}", tiny_font, MUTED, x + w - 47, y + 7)

    probs = probabilities_for(direction, data)
    row_top = y + 23
    row_gap = max(17, int((h - 27) / 3))
    label_x = x + pad
    bar_x = x + pad + max(35, int(w * 0.23))
    bar_w = max(22, w - (bar_x - x) - pad - 51)

    for i, movement in enumerate(MOVEMENTS):
        yy = row_top + i * row_gap
        p = probs[i]
        avg = point_average(direction, movement)

        text(screen, movement[0].upper(), tiny_font, WHITE, label_x, yy)
        pygame.draw.rect(screen, TRACK, (bar_x, yy + 2, bar_w, 6), border_radius=3)
        fill_w = max(1, int(bar_w * p / 100.0))
        pygame.draw.rect(screen, GREEN, (bar_x, yy + 2, fill_w, 6), border_radius=3)
        text(screen, f"{p:4.1f}", tiny_font, GREEN, bar_x + bar_w + 4, yy - 1)

        if h >= 100:
            text(screen, f"PA {avg:4.1f}%", tiny_font, CYAN, bar_x, yy + 9)

def draw(data):
    screen.fill(BG)
    margin = max(5, int(8 * SCALE))
    header_h = max(30, int(38 * SCALE))
    footer_h = max(17, int(22 * SCALE))
    gap = max(4, int(6 * SCALE))

    text(screen, "TRAFFIC PROBABILITY", title_font, WHITE, margin, 3)
    mode = "OVERHEAD CAMERA  |  SYNTHETIC DEMO" if data.get("mode") == "synthetic_demo" else "OVERHEAD CAMERA  |  LIVE DATA"
    text(screen, mode, tiny_font, ORANGE, margin, header_h - 8)

    content_y = header_h + 1
    content_h = HEIGHT - content_y - footer_h - margin
    card_w = (WIDTH - 2 * margin - gap) // 2
    card_h = (content_h - gap) // 2

    positions = (
        ("NORTH", margin, content_y),
        ("SOUTH", margin + card_w + gap, content_y),
        ("EAST", margin, content_y + card_h + gap),
        ("WEST", margin + card_w + gap, content_y + card_h + gap),
    )
    for direction, x, y in positions:
        draw_card(direction, x, y, card_w, card_h, data)

    vehicle_total = sum(
        sum(int(data["traffic_counts"][d][m]) for m in MOVEMENTS)
        for d in DIRECTIONS
    )
    sample = data.get("sample_number", 0)
    text(screen, f"TOTAL {vehicle_total}  |  SAMPLE {sample}",
         tiny_font, GREEN, margin, HEIGHT - footer_h + 2)
    text(screen, "R: NEW SAMPLE  Q: QUIT", tiny_font, MUTED,
         max(margin, WIDTH - int(139 * SCALE)), HEIGHT - footer_h + 2)

    pygame.display.flip()

# ---------------------------- MAIN -------------------------

def main():
    try:
        data = load_data()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Could not load {DATA_FILE}: {exc}")
        print("Create or restore data/data.json before starting the dashboard.")
        pygame.quit()
        return

    seed_history(data)
    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_r:
                    data = generate_synthetic_sample(data)

        draw(data)
        clock.tick(8)

    pygame.quit()

if __name__ == "__main__":
    main()
