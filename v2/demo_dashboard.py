"""
Independent synthetic traffic-probability dashboard.
No camera access and no screenshot/image capture.
Press R to generate a new synthetic dataset; ESC or Q to quit.
Run with: /usr/bin/python3 demo_dashboard.py
"""
import os
import json
import random
import pygame

pygame.init()

WIDTH, HEIGHT = 800, 480
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Traffic Pattern Analyzer - Simulation")

title_font = pygame.font.SysFont("DejaVu Sans", 23, bold=True)
heading_font = pygame.font.SysFont("DejaVu Sans", 17, bold=True)
body_font = pygame.font.SysFont("DejaVu Sans", 14)
small_font = pygame.font.SysFont("DejaVu Sans", 12)

BG = (18, 24, 35)
CARD = (32, 42, 56)
WHITE = (245, 245, 245)
GREEN = (65, 210, 130)
YELLOW = (255, 195, 70)
BLUE = (75, 160, 240)
MUTED = (175, 185, 198)

traffic = {
    "NORTH": {"left": 30, "straight": 50, "right": 20},
    "SOUTH": {"left": 25, "straight": 55, "right": 20},
    "EAST":  {"left": 40, "straight": 35, "right": 25},
    "WEST":  {"left": 20, "straight": 60, "right": 20},
}
DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "simulated_data.json")

def save_data():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(traffic, f, indent=2)

def probabilities(data):
    total = sum(data.values())
    if total == 0:
        return {k: 0.0 for k in data}
    return {k: v * 100.0 / total for k, v in data.items()}

def draw_card(name, data, x, y):
    pygame.draw.rect(screen, CARD, (x, y, 375, 160), border_radius=10)
    pygame.draw.rect(screen, BLUE, (x, y, 375, 4))
    screen.blit(heading_font.render(f"{name} APPROACH", True, YELLOW), (x+14, y+10))
    total = sum(data.values())
    screen.blit(body_font.render(f"Synthetic vehicles observed: {total}", True, WHITE), (x+14, y+35))

    probs = probabilities(data)
    for i, movement in enumerate(("left", "straight", "right")):
        yy = y + 65 + i * 27
        screen.blit(small_font.render(movement.upper(), True, MUTED), (x+15, yy))
        screen.blit(small_font.render(f"{data[movement]} vehicles", True, WHITE), (x+135, yy))
        screen.blit(small_font.render(f"{probs[movement]:.1f}%", True, GREEN), (x+285, yy))
        # Small proportional bar
        pygame.draw.rect(screen, (65, 75, 90), (x+15, yy+16, 340, 4), border_radius=2)
        pygame.draw.rect(screen, GREEN, (x+15, yy+16, int(340*probs[movement]/100), 4), border_radius=2)

def draw():
    screen.fill(BG)
    screen.blit(title_font.render("TRAFFIC MOVEMENT ANALYZER", True, WHITE), (18, 12))
    screen.blit(small_font.render("SIMULATION MODE — SYNTHETIC DATA, NOT CAMERA OBSERVATIONS", True, YELLOW), (20, 43))
    draw_card("NORTH", traffic["NORTH"], 15, 72)
    draw_card("SOUTH", traffic["SOUTH"], 410, 72)
    draw_card("EAST", traffic["EAST"], 15, 248)
    draw_card("WEST", traffic["WEST"], 410, 248)
    total = sum(sum(d.values()) for d in traffic.values())
    screen.blit(heading_font.render(f"TOTAL SYNTHETIC VEHICLES: {total}", True, GREEN), (20, 435))
    screen.blit(small_font.render("R: regenerate sample counts     Q / ESC: quit", True, MUTED), (450, 440))
    pygame.display.flip()

def regenerate():
    for direction in traffic:
        # Counts vary, but percentages are always calculated from the counts.
        traffic[direction] = {
            "left": random.randint(10, 70),
            "straight": random.randint(10, 90),
            "right": random.randint(10, 70),
        }
    save_data()

save_data()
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
                regenerate()
    draw()
    clock.tick(10)

pygame.quit()
