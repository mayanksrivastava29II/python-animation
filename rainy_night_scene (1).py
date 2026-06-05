"""
╔══════════════════════════════════════════════════════════════════╗
║          RAINY NIGHT — A WALK TOGETHER  (Enhanced v2)            ║
║          Pure Python • pygame • ~1100 lines                      ║
╠══════════════════════════════════════════════════════════════════╣
║  FEATURES:                                                        ║
║  • Multi-layer parallax background (far/mid/near buildings)       ║
║  • Volumetric atmospheric fog / mist                              ║
║  • Full moon with realistic atmospheric scattering halo           ║
║  • 300+ rain drops at 3 depth layers (parallax rain)              ║
║  • Physically-based rain splash particles + crown splashes        ║
║  • Puddles with animated ripple rings + mirror reflections        ║
║  • Street lamp with volumetric light cone + wet ground bloom      ║
║  • Second distant lamp post for depth                             ║
║  • Animated storm clouds with electric lightning                  ║
║  • 250 individually twinkling stars (hidden behind clouds)        ║
║  • Detailed boy: suit jacket, tie, watch, leather shoes,          ║
║    raised umbrella arm, arm around girl's shoulder                ║
║  • Detailed girl: flowy dress, cardigan, heels, earrings,         ║
║    lipstick, blush, wavy hair, flower clip, handbag              ║
║  • Umbrella: 8-panel with ribs, drips, curved ivory handle        ║
║  • Both characters have: eyes/iris/pupil/specular, brows,         ║
║    nose, mouth, ears, neck, distinct skin tones                   ║
║  • Walk cycle: leg swing, arm swing, body bob, skirt sway         ║
║  • Breath-mist puff from mouths on cold night                     ║
║  • Wet footstep ripples left on ground                            ║
║  • Trees silhouettes swaying in wind                              ║
║  • Foreground wet pavement with specular reflection strip         ║
║  • Ambient particle dust / mist drifting                          ║
║  • Thunder flash that whites-out the sky briefly                  ║
║  • Romantic particle hearts drifting up (subtle)                  ║
╚══════════════════════════════════════════════════════════════════╝

Requirements:  pip install pygame
Run:           python rainy_night_scene.py
Exit:          ESC or close window
"""

import pygame
import math
import random
import sys

# ─────────────────────────────────────────────────────────────────────────────
#  INIT
# ─────────────────────────────────────────────────────────────────────────────
pygame.init()
W, H = 1200, 700
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Rainy Night — A Walk Together  ♥")
clock  = pygame.time.Clock()
FPS    = 60

# ─────────────────────────────────────────────────────────────────────────────
#  UTILITY
# ─────────────────────────────────────────────────────────────────────────────
def lerp(a, b, t):
    return a + (b - a) * t

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def _clamp_colour(colour):
    return tuple(max(0, min(255, int(c))) for c in colour)


def draw_circle_alpha(surf, colour, pos, radius):
    if radius < 1:
        return
    r = int(radius)
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, _clamp_colour(colour), (r, r), r)
    surf.blit(s, (int(pos[0]) - r, int(pos[1]) - r))

def draw_ellipse_alpha(surf, colour, rect):
    w, h = int(rect[2]), int(rect[3])
    if w < 1 or h < 1:
        return
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, _clamp_colour(colour), (0, 0, w, h))
    surf.blit(s, (int(rect[0]), int(rect[1])))

def draw_polygon_alpha(surf, colour, points):
    if len(points) < 3:
        return
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, y0 = min(xs), min(ys)
    w = max(xs) - x0 + 1
    h = max(ys) - y0 + 1
    if w < 1 or h < 1:
        return
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    shifted = [(p[0] - x0, p[1] - y0) for p in points]
    pygame.draw.polygon(s, _clamp_colour(colour), shifted)
    surf.blit(s, (x0, y0))

# ─────────────────────────────────────────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
GROUND_Y   = int(H * 0.74)
HORIZON_Y  = int(H * 0.52)

# Colour palette
C_SKY_TOP    = (3,   5,  18)
C_SKY_MID    = (8,  14,  38)
C_SKY_BOT    = (16, 24,  52)
C_HORIZON    = (22, 32,  62)
C_BLDG_FAR   = (10, 14,  28)
C_BLDG_MID   = (14, 20,  38)
C_BLDG_NEAR  = (18, 26,  46)
C_GROUND     = (12, 16,  28)
C_PAVEMENT   = (18, 24,  40)
C_ROAD_LINE  = (28, 36,  56)
C_PUDDLE     = (20, 28,  52)
C_GRASS      = (12, 38,  18)
C_GRASS2     = (20, 55,  25)
C_RAIN       = (130,160, 210)
C_SPLASH     = ( 90,130, 190)
C_LAMP_POST  = ( 50, 52,  58)
C_LAMP_WARM  = (255,220, 120)
C_MOON       = (252,246, 210)
C_CLOUD      = ( 28, 35,  60)
C_MIST       = ( 40, 55,  90)
C_FOG        = ( 22, 32,  58)
WHITE        = (255,255, 255)
BLACK        = (  0,  0,   0)

# ─────────────────────────────────────────────────────────────────────────────
#  PRE-BAKED BACKGROUND (buildings + sky gradient)
# ─────────────────────────────────────────────────────────────────────────────
bg_surf = pygame.Surface((W, H))

def bake_background():
    # Sky gradient
    for row in range(H):
        frac = row / H
        if frac < 0.4:
            f2 = frac / 0.4
            r = int(lerp(C_SKY_TOP[0], C_SKY_MID[0], f2))
            g = int(lerp(C_SKY_TOP[1], C_SKY_MID[1], f2))
            b = int(lerp(C_SKY_TOP[2], C_SKY_MID[2], f2))
        else:
            f2 = (frac - 0.4) / 0.6
            r = int(lerp(C_SKY_MID[0], C_SKY_BOT[0], f2))
            g = int(lerp(C_SKY_MID[1], C_SKY_BOT[1], f2))
            b = int(lerp(C_SKY_MID[2], C_SKY_BOT[2], f2))
        pygame.draw.line(bg_surf, (r, g, b), (0, row), (W, row))

    # ── Far buildings (tiny skyscrapers) ──
    rng = random.Random(42)
    x = 0
    while x < W:
        bw = rng.randint(18, 50)
        bh = rng.randint(40, 140)
        by = HORIZON_Y - bh
        pygame.draw.rect(bg_surf, C_BLDG_FAR, (x, by, bw - 1, bh + 20))
        # Tiny lit windows
        for wy in range(by + 5, HORIZON_Y - 5, 9):
            for wx in range(x + 3, x + bw - 3, 7):
                if rng.random() < 0.3:
                    wcol = (rng.randint(180,255), rng.randint(160,220), rng.randint(80,160))
                    pygame.draw.rect(bg_surf, wcol, (wx, wy, 3, 4))
        x += bw + rng.randint(2, 12)

    # ── Mid buildings (larger) ──
    rng2 = random.Random(77)
    x = 0
    while x < W:
        bw  = rng2.randint(40, 100)
        bh  = rng2.randint(60, 180)
        by  = HORIZON_Y - bh + 10
        # Body
        pygame.draw.rect(bg_surf, C_BLDG_MID, (x, by, bw - 2, bh + 30))
        # Windows grid
        for wy in range(by + 8, HORIZON_Y, 14):
            for wx in range(x + 5, x + bw - 5, 10):
                if rng2.random() < 0.25:
                    wcol = (rng2.randint(160,240), rng2.randint(140,200), rng2.randint(60,140))
                    pygame.draw.rect(bg_surf, wcol, (wx, wy, 5, 6))
                elif rng2.random() < 0.05:
                    pygame.draw.rect(bg_surf, (200, 220, 255), (wx, wy, 5, 6))  # blue/cool window
        x += bw + rng2.randint(5, 30)

    # ── Near buildings (silhouette, bottom strip) ──
    rng3 = random.Random(99)
    x = 0
    while x < W:
        bw = rng3.randint(60, 160)
        bh = rng3.randint(30, 100)
        by = HORIZON_Y - bh + 20
        pygame.draw.rect(bg_surf, C_BLDG_NEAR, (x, by, bw - 1, bh + 60))
        x += bw + rng3.randint(0, 20)

    # ── Ground base ──
    pygame.draw.rect(bg_surf, C_GROUND, (0, GROUND_Y - 2, W, H - GROUND_Y + 2))

bake_background()

# ─────────────────────────────────────────────────────────────────────────────
#  STARS
# ─────────────────────────────────────────────────────────────────────────────
class Star:
    def __init__(self):
        self.x     = random.uniform(0, W)
        self.y     = random.uniform(0, HORIZON_Y - 20)
        self.r     = random.uniform(0.4, 2.2)
        self.phase = random.uniform(0, math.tau)
        self.speed = random.uniform(1.0, 3.5)
        self.base  = random.randint(100, 255)
        self.hue   = random.choice([(255,255,220),(220,230,255),(255,240,200),(200,220,255)])

    def draw(self, surf, t):
        a = int(self.base * (0.45 + 0.55 * math.sin(self.phase + t * self.speed)))
        a = max(0, min(255, a))
        draw_circle_alpha(surf, (*self.hue, a), (self.x, self.y), self.r)
        if self.r > 1.4:  # cross sparkle for bright stars
            alpha2 = a // 3
            for dx, dy in [(0, -4), (0, 4), (-4, 0), (4, 0)]:
                draw_circle_alpha(surf, (*self.hue, alpha2),
                                  (self.x + dx, self.y + dy), 0.6)

stars = [Star() for _ in range(250)]

# ─────────────────────────────────────────────────────────────────────────────
#  MOON
# ─────────────────────────────────────────────────────────────────────────────
class Moon:
    def __init__(self):
        self.x  = W - 200
        self.y  = 300.0
        self.ty = 95.0
        self.R  = 58

    def update(self, dt):
        self.y += (self.ty - self.y) * 0.0006 * dt

    def draw(self, surf):
        cx, cy = int(self.x), int(self.y)
        R = self.R
        # Atmospheric halo — many concentric circles fading out
        for extra, alpha in [(120,6),(100,9),(80,14),(62,20),(46,30),(32,42),(18,60)]:
            col = (200, 190, 130, alpha)
            draw_circle_alpha(surf, col, (cx, cy), R + extra)
        # Soft edge glow
        draw_circle_alpha(surf, (240, 230, 180, 80), (cx, cy), R + 8)
        # Moon disc
        draw_circle_alpha(surf, C_MOON + (255,), (cx, cy), R)
        # Limb darkening (edge slightly darker)
        draw_circle_alpha(surf, (180, 170, 130, 40), (cx, cy), R)
        draw_circle_alpha(surf, (255, 250, 220, 200), (cx, cy), R - 6)
        # Craters (varied sizes)
        for (ox, oy, cr, ca) in [
            (-20,-12, 9, 28), ( 14,  6, 6, 22), ( -4, 20, 5, 20),
            ( 22,-20, 7, 25), (  8,-28, 4, 18), (-30,  8, 5, 16),
            (  0, -5, 3, 12), ( 28, 14, 4, 18)]:
            draw_circle_alpha(surf, (210, 200, 160, ca), (cx+ox, cy+oy), cr)
            # Crater highlight
            draw_circle_alpha(surf, (240, 235, 200, ca//2), (cx+ox-1, cy+oy-1), cr-1)

moon = Moon()

# ─────────────────────────────────────────────────────────────────────────────
#  STORM CLOUDS
# ─────────────────────────────────────────────────────────────────────────────
class StormCloud:
    def __init__(self, x=None):
        self.x     = x if x is not None else random.randint(-300, W + 300)
        self.y     = random.randint(30, 200)
        self.speed = random.uniform(0.08, 0.22)
        self.scale = random.uniform(1.0, 2.2)
        self.alpha = random.randint(160, 240)
        # Each puff: (local_x, local_y, radius)
        self.puffs = [
            (  0,   0, 55), ( 60, -20, 50), (120,  -5, 52),
            (-50,  12, 42), (170, -10, 45), ( 80, -40, 38),
            ( 40,  18, 35), (140,  15, 38), (-20, -15, 38),
        ]
        self.dark_alpha = random.randint(80, 140)

    def update(self, dt):
        self.x += self.speed * dt
        if self.x > W + 400:
            self.x     = -400
            self.y     = random.randint(30, 200)
            self.scale = random.uniform(1.0, 2.2)

    def draw(self, surf):
        # Bottom (dark rain belly)
        for px, py, pr in self.puffs:
            sx = int(self.x + px * self.scale)
            sy = int(self.y + py * self.scale + pr * self.scale * 0.3)
            sr = int(pr * self.scale * 0.7)
            draw_circle_alpha(surf, (15, 18, 38, self.dark_alpha), (sx, sy), sr)
        # Main puffs
        for px, py, pr in self.puffs:
            sx = int(self.x + px * self.scale)
            sy = int(self.y + py * self.scale)
            sr = int(pr * self.scale)
            c  = (C_CLOUD[0] + random.randint(-4,4),
                  C_CLOUD[1] + random.randint(-4,4),
                  C_CLOUD[2] + random.randint(-4,4))
            draw_circle_alpha(surf, (*c, self.alpha), (sx, sy), sr)
        # Highlight top edge
        for px, py, pr in self.puffs[:4]:
            sx = int(self.x + px * self.scale)
            sy = int(self.y + py * self.scale - 6)
            draw_circle_alpha(surf, (55, 62, 95, 60), (sx, sy), int(pr * self.scale * 0.6))

clouds = [StormCloud(random.randint(0, W)) for _ in range(9)]

# Lightning
lightning_flash = 0.0
lightning_timer = random.uniform(8, 20)

# ─────────────────────────────────────────────────────────────────────────────
#  PARALLAX RAIN  (3 layers: far/mid/near)
# ─────────────────────────────────────────────────────────────────────────────
class RainLayer:
    """One depth layer of rain."""
    def __init__(self, count, speed_range, length_range, alpha_range,
                 wind, thickness, depth_factor):
        self.drops        = []
        self.depth_factor = depth_factor  # for parallax
        self.surf         = pygame.Surface((W, H), pygame.SRCALPHA)
        for _ in range(count):
            self.drops.append(self._new_drop(init=True))
        self.speed_lo, self.speed_hi     = speed_range
        self.len_lo,   self.len_hi       = length_range
        self.alpha_lo, self.alpha_hi     = alpha_range
        self.wind      = wind
        self.thickness = thickness

    def _new_drop(self, init=False):
        return {
            'x': random.uniform(-80, W + 40),
            'y': random.uniform(0, H) if init else 0.0,
            'speed': random.uniform(7, 18),
            'length': random.randint(8, 28),
            'alpha': random.randint(80, 200),
            'ao': random.uniform(-2, 2),
        }

    def update(self, dt, wind_extra=0):
        for d in self.drops:
            d['x'] -= (self.wind + wind_extra) * self.depth_factor * dt
            d['y'] += d['speed'] * self.depth_factor * dt
            if d['y'] > H + 30 or d['x'] < -100:
                d.update(self._new_drop())

    def draw(self, screen):
        self.surf.fill((0, 0, 0, 0))
        for d in self.drops:
            ang = math.radians(78 + d['ao'])
            ex  = int(d['x'] + math.cos(ang) * d['length'])
            ey  = int(d['y'] + math.sin(ang) * d['length'])
            pygame.draw.line(self.surf,
                             (C_RAIN[0], C_RAIN[1], C_RAIN[2], d['alpha']),
                             (int(d['x']), int(d['y'])), (ex, ey), self.thickness)
        screen.blit(self.surf, (0, 0))

rain_far  = RainLayer(80,  (7,12),  (8,15),  (60,120),  1.8, 1, 0.5)
rain_mid  = RainLayer(140, (10,16), (12,22), (90,170),  2.2, 1, 1.0)
rain_near = RainLayer(80,  (14,20), (18,30), (130,220), 2.8, 2, 1.6)

# ─────────────────────────────────────────────────────────────────────────────
#  SPLASH SYSTEM
# ─────────────────────────────────────────────────────────────────────────────
class Splash:
    def __init__(self, x, y, size=1.0):
        self.alive      = True
        self.particles  = []
        n = random.randint(4, 9)
        for _ in range(n):
            a = random.uniform(math.pi + 0.3, math.tau - 0.3)
            v = random.uniform(0.8, 3.5) * size
            life = random.uniform(0.25, 0.65)
            self.particles.append({
                'x': float(x), 'y': float(y),
                'vx': math.cos(a)*v, 'vy': math.sin(a)*v,
                'life': life, 'maxlife': life,
                'r': random.uniform(1.0, 2.5) * size,
            })
        # Crown ring
        self.ring_r    = 1.0
        self.ring_maxr = random.uniform(8, 18) * size
        self.ring_life = 0.45
        self.ring_age  = 0.0
        self.cx, self.cy = float(x), float(y)

    def update(self, dt):
        any_alive = False
        for p in self.particles:
            p['x']  += p['vx'] * dt * 30
            p['y']  += p['vy'] * dt * 30
            p['vy'] += 6.0 * dt * 30 / 60
            p['life'] -= dt
            if p['life'] > 0:
                any_alive = True
        self.ring_age += dt
        if self.ring_age < self.ring_life:
            any_alive = True
        self.ring_r = self.ring_maxr * (self.ring_age / self.ring_life)
        self.alive = any_alive

    def draw(self, surf):
        # Ring
        if self.ring_age < self.ring_life:
            ratio = 1.0 - self.ring_age / self.ring_life
            a = int(160 * ratio)
            rr = int(self.ring_r)
            if rr > 0:
                draw_ellipse_alpha(surf, (C_SPLASH[0], C_SPLASH[1], C_SPLASH[2], a),
                                   (self.cx - rr, self.cy - rr * 0.35,
                                    rr * 2, rr * 0.7))
        # Particles
        for p in self.particles:
            if p['life'] <= 0:
                continue
            ratio = p['life'] / p['maxlife']
            a = int(180 * ratio)
            draw_circle_alpha(surf, (C_SPLASH[0], C_SPLASH[1], C_SPLASH[2], a),
                              (p['x'], p['y']), max(0.5, p['r'] * ratio))

splashes      = []
splash_timer  = 0.0

# Footstep ripples
footstep_ripples = []  # [cx, cy, r, maxr, age, maxage]

# ─────────────────────────────────────────────────────────────────────────────
#  PUDDLES
# ─────────────────────────────────────────────────────────────────────────────
PUDDLES = [
    (170, GROUND_Y + 10, 90, 16),
    (380, GROUND_Y + 7,  65, 11),
    (590, GROUND_Y + 9, 110, 18),
    (820, GROUND_Y + 8,  80, 13),
    (980, GROUND_Y + 7,  55, 10),
]
puddle_ripples   = []   # [cx,cy,r,maxr,alpha]
puddle_rip_timer = 0.0

def draw_puddles(surf, t):
    for (px, py, pw, ph) in PUDDLES:
        # Base puddle
        draw_ellipse_alpha(surf, (*C_PUDDLE, 210),
                           (px - pw//2, py - ph//2, pw, ph))
        # Mirror reflection of lamp (distorted)
        if abs(px - 220) < 300:
            ry = py - ph // 2
            pygame.draw.line(surf, (255, 220, 100, 60),
                             (px - 4, ry + 2), (px + 4, ry + 2), 2)
        # Wet sheen
        draw_ellipse_alpha(surf, (80, 110, 180, 30),
                           (px - pw//2 + 5, py - ph//2 + 1, pw - 10, ph//2))
    # Ripple rings
    for rip in puddle_ripples:
        rr = int(rip[2])
        if rr > 0:
            draw_ellipse_alpha(surf, (C_SPLASH[0], C_SPLASH[1], C_SPLASH[2], rip[4]),
                               (int(rip[0]) - rr, int(rip[1]) - int(rr * 0.35),
                                rr * 2, int(rr * 0.7)))

# ─────────────────────────────────────────────────────────────────────────────
#  STREET LAMPS
# ─────────────────────────────────────────────────────────────────────────────
LAMP1_X = 220
LAMP2_X = 720   # second lamp for depth
LAMP_TOP_Y = 120

def draw_lamp(surf, lx, t, scale=1.0):
    top_y = int(LAMP_TOP_Y * scale + LAMP_TOP_Y * (1 - scale))
    # Shadow on ground
    draw_ellipse_alpha(surf, (0, 0, 0, 50),
                       (lx - 20, GROUND_Y - 2, 40, 8))
    # Pole
    pole_w = max(1, int(8 * scale))
    pygame.draw.rect(surf, C_LAMP_POST,
                     (lx - pole_w//2, top_y + 45, pole_w, GROUND_Y - top_y - 45))
    # Pole base
    pygame.draw.rect(surf, (40, 42, 48),
                     (lx - int(10*scale), GROUND_Y - 4, int(20*scale), 8))
    # Arm curve
    pygame.draw.line(surf, C_LAMP_POST,
                     (lx, top_y + 45), (lx + int(14*scale), top_y + 22), max(1,int(5*scale)))
    pygame.draw.line(surf, C_LAMP_POST,
                     (lx + int(14*scale), top_y + 22),
                     (lx + int(14*scale), top_y - 2), max(1,int(5*scale)))
    head_cx = lx + int(14 * scale)
    # Lamp housing
    pygame.draw.rect(surf, (42, 44, 50),
                     (head_cx - int(14*scale), top_y - int(14*scale),
                      int(28*scale), int(14*scale)), border_radius=3)

    # Volumetric light cone (multiple alpha passes)
    flicker = 1.0 + 0.04 * math.sin(t * 9.1) + 0.02 * math.sin(t * 17.3)
    for alpha, spread, vert in [
        (8,  260, GROUND_Y),
        (12, 210, GROUND_Y),
        (20, 160, GROUND_Y),
        (30, 110, GROUND_Y),
        (18,  70, GROUND_Y - 30),
    ]:
        pts = [
            (head_cx, top_y),
            (head_cx - spread//2, vert),
            (head_cx + spread//2, vert),
        ]
        s2 = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(s2, (255, 220, 110, int(alpha * flicker)), pts)
        surf.blit(s2, (0, 0))

    # Ground bloom under lamp
    draw_ellipse_alpha(surf, (255, 200, 80, int(30 * flicker)),
                       (head_cx - 60, GROUND_Y - 5, 120, 18))

    # Bulb glow
    draw_circle_alpha(surf, (255, 245, 170, int(255 * flicker)), (head_cx, top_y - 1), int(9*scale))
    draw_circle_alpha(surf, (255, 230, 140, int(160 * flicker)), (head_cx, top_y - 1), int(16*scale))
    draw_circle_alpha(surf, (255, 215, 100, int(80  * flicker)), (head_cx, top_y - 1), int(26*scale))

# ─────────────────────────────────────────────────────────────────────────────
#  TREES (silhouette, swaying)
# ─────────────────────────────────────────────────────────────────────────────
TREE_POSITIONS = [50, 340, 610, 880, 1100]

def draw_tree(surf, tx, t, scale=1.0):
    sway = 5 * scale * math.sin(t * 0.9 + tx * 0.01)
    trunk_h = int(80 * scale)
    trunk_w = int(10 * scale)
    base_y  = GROUND_Y
    top_y   = base_y - trunk_h
    # Trunk
    pygame.draw.polygon(surf, (20, 18, 14), [
        (tx - trunk_w//2,           base_y),
        (tx + trunk_w//2,           base_y),
        (tx + trunk_w//2 + int(sway*0.3), top_y),
        (tx - trunk_w//2 + int(sway*0.3), top_y),
    ])
    # Canopy layers
    for layer, (lh, lw) in enumerate([(70, 55), (55, 45), (40, 35)]):
        lh2 = int(lh * scale)
        lw2 = int(lw * scale)
        ly  = top_y - layer * int(30 * scale) + int(sway * (layer + 1) * 0.5)
        lx  = tx    + int(sway * (layer + 1) * 0.8)
        draw_circle_alpha(surf, (14, 32, 16, 220), (lx, ly), lw2)
        draw_circle_alpha(surf, (18, 40, 20, 180), (lx - int(lw2*0.3), ly - int(lh2*0.1)), int(lw2*0.8))

# ─────────────────────────────────────────────────────────────────────────────
#  GRASS
# ─────────────────────────────────────────────────────────────────────────────
class GrassBlade:
    __slots__ = ['x','base_y','h','phase','amp','spd','c1','c2','lean']
    def __init__(self, x):
        self.x      = x
        self.base_y = GROUND_Y + random.randint(-2, 4)
        self.h      = random.randint(10, 32)
        self.phase  = random.uniform(0, math.tau)
        self.amp    = random.uniform(2.5, 7)
        self.spd    = random.uniform(1.2, 2.8)
        self.c1     = (random.randint(8, 20), random.randint(35, 60), random.randint(10, 25))
        self.c2     = (random.randint(20, 40), random.randint(60, 95), random.randint(20, 45))
        self.lean   = random.uniform(-2, 2)

    def draw(self, surf, t):
        sway  = self.amp * math.sin(self.phase + t * self.spd) + self.lean
        mid_x = self.x + sway * 0.4
        mid_y = self.base_y - self.h * 0.5
        tip_x = self.x + sway
        tip_y = self.base_y - self.h
        pygame.draw.line(surf, self.c1, (self.x, self.base_y), (int(mid_x), int(mid_y)), 2)
        pygame.draw.line(surf, self.c2, (int(mid_x), int(mid_y)), (int(tip_x), int(tip_y)), 1)

grass = [GrassBlade(x) for x in range(-10, W + 10, 3) if random.random() < 0.65]

# ─────────────────────────────────────────────────────────────────────────────
#  MIST / FOG PARTICLES
# ─────────────────────────────────────────────────────────────────────────────
class MistParticle:
    def __init__(self):
        self.reset()
    def reset(self):
        self.x    = random.uniform(-100, W + 100)
        self.y    = random.uniform(HORIZON_Y - 20, GROUND_Y + 20)
        self.vx   = random.uniform(0.2, 0.8)
        self.r    = random.uniform(20, 80)
        self.a    = random.uniform(5, 20)
        self.life = random.uniform(4, 12)
        self.age  = random.uniform(0, self.life)
    def update(self, dt):
        self.x   += self.vx * dt
        self.age += dt
        if self.age > self.life or self.x > W + 120:
            self.reset()
    def draw(self, surf):
        ratio = 1 - abs(self.age / self.life - 0.5) * 2
        a = int(self.a * ratio)
        draw_circle_alpha(surf, (*C_FOG, a), (int(self.x), int(self.y)), int(self.r))

mist_particles = [MistParticle() for _ in range(30)]

# ─────────────────────────────────────────────────────────────────────────────
#  GROUND DRAWING
# ─────────────────────────────────────────────────────────────────────────────
def draw_ground(surf, t):
    # Pavement
    pygame.draw.rect(surf, C_PAVEMENT, (0, GROUND_Y, W, H - GROUND_Y))

    # Pavement tiles
    tile_w = 80
    for tx in range(0, W + tile_w, tile_w):
        pygame.draw.line(surf, C_ROAD_LINE, (tx, GROUND_Y + 1), (tx, H), 1)
    for ty in range(GROUND_Y + 20, H, 30):
        pygame.draw.line(surf, C_ROAD_LINE, (0, ty), (W, ty), 1)

    # Wet specular reflection strip (long highlight along ground level)
    ref_surf = pygame.Surface((W, 28), pygame.SRCALPHA)
    for i in range(28):
        a = int(35 * (1 - i / 28))
        pygame.draw.line(ref_surf, (130, 160, 220, a), (0, i), (W, i))
    surf.blit(ref_surf, (0, GROUND_Y))

    # Lamp light pool reflection on wet ground
    for lx in [LAMP1_X + 14, LAMP2_X + 14]:
        draw_ellipse_alpha(surf, (255, 200, 80, 22),
                           (lx - 80, GROUND_Y - 1, 160, 22))

    # Puddles
    draw_puddles(surf, t)

    # Footstep ripples
    for rip in footstep_ripples:
        rr = int(rip[2])
        if rr > 0 and rip[4] > 0:
            draw_ellipse_alpha(surf, (C_PUDDLE[0], C_PUDDLE[1], C_PUDDLE[2]+20, rip[4]),
                               (int(rip[0]) - rr, int(rip[1]) - int(rr*0.38),
                                rr*2, int(rr*0.76)))

# ─────────────────────────────────────────────────────────────────────────────
#  UMBRELLA
# ─────────────────────────────────────────────────────────────────────────────
def draw_umbrella(surf, cx, cy, t, bob):
    cy = int(cy + bob)
    cx = int(cx)

    # Shadow underneath on characters
    draw_ellipse_alpha(surf, (0, 0, 0, 50), (cx - 70, cy + 20, 140, 18))

    # Drip drops falling from rim
    for i in range(10):
        ang   = math.radians(i * 36 - 90)
        rim_x = cx + int(math.cos(ang) * 80)
        rim_y = cy + int(math.sin(ang) * 32) + 12
        # Each drip cycles independently
        phase = (t * 2.2 + i * 0.628) % 1.0
        drip_len = int(phase * 22)
        drip_a   = int(180 * (1 - phase))
        if drip_len > 2:
            pygame.draw.line(surf, (80, 120, 185, drip_a),
                             (rim_x, rim_y), (rim_x - 1, rim_y + drip_len), 2)
            draw_circle_alpha(surf, (80, 120, 185, drip_a),
                              (rim_x - 1, rim_y + drip_len), 2)

    # Canopy — 8 alternating colour panels
    panel_cols = [
        (190, 30, 30), (215, 55, 55),   # red panels
        (180, 25, 25), (210, 50, 50),
        (190, 30, 30), (215, 55, 55),
        (180, 25, 25), (210, 50, 50),
    ]
    for i in range(8):
        a1 = math.radians(i * 45 - 90 - 22.5)
        a2 = math.radians(i * 45 - 90 + 22.5)
        pts = [(cx, cy)]
        steps = 16
        for s in range(steps + 1):
            frac = s / steps
            angle = a1 + (a2 - a1) * frac
            r  = 80
            ry = 0.40
            pts.append((cx + int(math.cos(angle) * r),
                        cy + int(math.sin(angle) * ry * r) + 8))
        pygame.draw.polygon(surf, panel_cols[i], pts)
        # Panel shading (darker near edges)
        shade_pts = [(cx, cy),
                     (cx + int(math.cos(a1) * 80), cy + int(math.sin(a1)*32)+8),
                     (cx + int(math.cos(a1)*40),   cy + int(math.sin(a1)*16)+4)]
        pygame.draw.polygon(surf, (0, 0, 0, 40) if False else
                            (max(0,panel_cols[i][0]-40),
                             max(0,panel_cols[i][1]-20),
                             max(0,panel_cols[i][2]-20)), shade_pts)

    # Rain sheen on top surface
    draw_ellipse_alpha(surf, (180, 200, 240, 25),
                       (cx - 50, cy - 10, 100, 22))

    # Rim
    rim_pts = [(cx + int(math.cos(math.radians(a)) * 80),
                cy + int(math.sin(math.radians(a)) * 32) + 8)
               for a in range(361)]
    pygame.draw.lines(surf, (100, 8, 8), False, rim_pts, 2)

    # Ribs
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        ex  = cx + int(math.cos(ang) * 80)
        ey  = cy + int(math.sin(ang) * 32) + 8
        pygame.draw.line(surf, (70, 50, 50), (cx, cy), (ex, ey), 1)
        # Rib tip bead
        draw_circle_alpha(surf, (90, 60, 60, 200), (ex, ey), 2)

    # Centre button / finial
    draw_circle_alpha(surf, (55, 50, 50, 255), (cx, cy - 3), 6)
    draw_circle_alpha(surf, (200, 195, 195, 255), (cx, cy - 3), 3)
    pygame.draw.line(surf, (55, 50, 50), (cx, cy - 3), (cx, cy - 18), 2)

    # Shaft going down to hand
    shaft_top  = (cx + 8, cy + 6)
    shaft_ctrl = (cx + 22, cy + 60)
    shaft_ctrl2= (cx + 26, cy + 100)
    shaft_tip  = (cx + 20, cy + 128)
    pts_s = []
    for s in range(21):
        tt  = s / 20
        tt2 = 1 - tt
        # Cubic bezier: P0*(1-t)^3 + 3*P1*(1-t)^2*t + 3*P2*(1-t)*t^2 + P3*t^3
        bx = (tt2**3 * shaft_top[0]   + 3*tt2**2*tt*shaft_ctrl[0]
              + 3*tt2*tt**2*shaft_ctrl2[0] + tt**3*shaft_tip[0])
        by = (tt2**3 * shaft_top[1]   + 3*tt2**2*tt*shaft_ctrl[1]
              + 3*tt2*tt**2*shaft_ctrl2[1] + tt**3*shaft_tip[1])
        pts_s.append((int(bx), int(by)))
    if len(pts_s) > 1:
        pygame.draw.lines(surf, (45, 32, 22), False, pts_s, 4)
        pygame.draw.lines(surf, (70, 52, 38), False, pts_s, 2)
    # Ivory handle tip
    draw_circle_alpha(surf, (220, 210, 185, 255), shaft_tip, 5)
    draw_circle_alpha(surf, (240, 230, 210, 180), shaft_tip, 3)

    return shaft_tip  # grip point

# ─────────────────────────────────────────────────────────────────────────────
#  CHARACTERS — shared helper
# ─────────────────────────────────────────────────────────────────────────────
def _face(surf, cx, cy, skin, eye_col, hair_col, gender='m',
          brow_col=(60,38,22), lip_col=(180,80,70)):
    """Draw a detailed face centred at (cx,cy). gender='m' or 'f'."""
    R = 19 if gender == 'm' else 17

    # Skull shape (slightly elongated)
    draw_ellipse_alpha(surf, (*skin, 255), (cx - R, cy - R, R*2, int(R*2.1)))

    # Jaw / chin
    draw_ellipse_alpha(surf, (*skin, 255), (cx - int(R*0.7), cy + int(R*0.4),
                                            int(R*1.4), int(R*0.8)))

    # Ears
    ear_y = cy + 2
    for ex_sign in [-1, 1]:
        ex = cx + ex_sign * (R + 2)
        draw_circle_alpha(surf, (*skin, 255), (ex, ear_y), 5)
        draw_circle_alpha(surf, (max(0,skin[0]-20), max(0,skin[1]-20),
                                  max(0,skin[2]-20), 120), (ex, ear_y + 1), 3)

    # Forehead highlight
    draw_ellipse_alpha(surf, (min(255,skin[0]+25), min(255,skin[1]+20),
                               min(255,skin[2]+15), 60),
                       (cx - int(R*0.5), cy - int(R*0.8), R, int(R*0.6)))

    # Cheekbone shadows
    for sx in [-1, 1]:
        draw_ellipse_alpha(surf, (max(0,skin[0]-15), max(0,skin[1]-15),
                                   max(0,skin[2]-12), 40),
                           (cx + sx*(R-6), cy + 4, 10, 8))

    # Eyes
    for ex_off in [-7, 7]:
        ex = cx + ex_off
        ey = cy - 3
        # White
        draw_ellipse_alpha(surf, (245, 245, 240, 255), (ex-5, ey-3, 10, 7))
        # Iris
        draw_circle_alpha(surf, (*eye_col, 255), (ex, ey), 3)
        # Pupil
        draw_circle_alpha(surf, (12, 8, 5, 255), (ex, ey), 2)
        # Specular
        draw_circle_alpha(surf, (255, 255, 255, 200), (ex+1, ey-1), 1)
        # Lower lid
        pygame.draw.arc(surf, (max(0,skin[0]-10), max(0,skin[1]-10), max(0,skin[2]-10)),
                        pygame.Rect(ex-5, ey, 10, 5), math.pi, math.tau, 1)
        if gender == 'f':
            # Upper lash line
            pygame.draw.line(surf, (15, 8, 5), (ex-5, ey-3), (ex+5, ey-3), 2)
            # Lashes
            for lx2, ly2, la in [(-5,-4,-2),(-3,-4,-1),(3,-4,1),(5,-4,2),(7,-3,3)]:
                pygame.draw.line(surf, (10,5,2),
                                 (ex+lx2, ey+ly2), (ex+lx2+la, ey+ly2-3), 1)

    # Eyebrows
    for bx_off in [-7, 7]:
        bx = cx + bx_off
        if gender == 'm':
            pygame.draw.line(surf, brow_col, (bx-5, cy-10), (bx+5, cy-9), 2)
        else:
            pygame.draw.arc(surf, brow_col,
                            pygame.Rect(bx-5, cy-13, 10, 6), 0, math.pi, 2)

    # Nose
    nose_x = cx + 2
    nose_y = cy + 4
    pygame.draw.line(surf, (max(0,skin[0]-18), max(0,skin[1]-18), max(0,skin[2]-15)),
                     (cx, cy - 2), (nose_x, nose_y), 2)
    draw_ellipse_alpha(surf, (max(0,skin[0]-12), max(0,skin[1]-12),
                               max(0,skin[2]-10), 180),
                       (nose_x - 4, nose_y - 1, 8, 5))

    # Mouth
    my = cy + 8
    if gender == 'm':
        pygame.draw.arc(surf, lip_col, pygame.Rect(cx-5, my, 12, 5),
                        math.pi, math.tau, 2)
        pygame.draw.line(surf, (max(0,lip_col[0]-30), max(0,lip_col[1]-30),
                                 max(0,lip_col[2]-30)),
                         (cx-5, my+2), (cx+7, my+2), 1)
    else:
        # Upper lip
        draw_ellipse_alpha(surf, (*lip_col, 240), (cx-6, my, 12, 4))
        # Lower lip
        draw_ellipse_alpha(surf, (min(255,lip_col[0]+20), lip_col[1], lip_col[2], 220),
                           (cx-5, my+3, 10, 4))
        # Lip sheen
        draw_ellipse_alpha(surf, (255, 220, 220, 80), (cx-3, my, 6, 2))
        # Blush
        for sx in [-1, 1]:
            draw_circle_alpha(surf, (240, 160, 155, 55), (cx + sx*11, cy+4), 7)

    # Hair
    if gender == 'm':
        # Short dark hair
        pygame.draw.ellipse(surf, hair_col, (cx - R, cy - R - 2, R*2, R + 4))
        pygame.draw.rect(surf, hair_col, (cx - R, cy - R + 4, R*2, 8))
        # Side part
        pygame.draw.line(surf, (max(0,hair_col[0]+12), max(0,hair_col[1]+8),
                                 max(0,hair_col[2]+6)),
                         (cx - 4, cy - R), (cx + 6, cy - R + 6), 2)
    else:
        # Long wavy hair
        pygame.draw.ellipse(surf, hair_col, (cx - R - 2, cy - R - 2, (R+2)*2, R + 6))
        # Side strands
        for side, sx_sign in [(-1, -1), (1, 1)]:
            for strand in range(3):
                sx_start = cx + sx_sign * (R - 2 + strand * 3)
                sy_start = cy - 2
                sx_end   = cx + sx_sign * (R + 4 + strand * 2)
                sy_end   = cy + 30 + strand * 8
                pygame.draw.line(surf, hair_col,
                                 (sx_start, sy_start), (sx_end, sy_end), 3)
        # Hair highlight
        pygame.draw.arc(surf, (min(255,hair_col[0]+20), min(255,hair_col[1]+12),
                                min(255,hair_col[2]+8)),
                        pygame.Rect(cx-10, cy-R, 20, 12), 0, math.pi, 2)
        # Flower clip
        fc = (cx + R - 2, cy - R + 4)
        for fa in range(5):
            fa_ang = math.radians(fa * 72)
            fpx = fc[0] + int(math.cos(fa_ang) * 4)
            fpy = fc[1] + int(math.sin(fa_ang) * 4)
            draw_circle_alpha(surf, (235, 185, 210, 230), (fpx, fpy), 3)
        draw_circle_alpha(surf, (255, 230, 100, 255), fc, 2)

def _limb(surf, col, p1, p2, thickness, highlight=True):
    """Draw a shaded limb segment."""
    pygame.draw.line(surf, col, (int(p1[0]),int(p1[1])), (int(p2[0]),int(p2[1])), thickness)
    if highlight and thickness > 5:
        hcol = (min(255,col[0]+25), min(255,col[1]+20), min(255,col[2]+15))
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = max(0.01, math.hypot(dx, dy))
        px = -dy / length * 1.5
        py =  dx / length * 1.5
        pygame.draw.line(surf, hcol,
                         (int(p1[0]+px), int(p1[1]+py)),
                         (int(p2[0]+px), int(p2[1]+py)), max(1, thickness-4))

# ─────────────────────────────────────────────────────────────────────────────
#  BOY
# ─────────────────────────────────────────────────────────────────────────────
def draw_boy(surf, x, y, t, phase):
    """Returns (umbrella_grip_point, shoulder_left_point)."""
    x, y = int(x), int(y)

    # -- Skeleton positions --
    foot_y   = y
    ankle_y  = y - 12
    knee_y   = y - 58
    hip_y    = y - 100
    waist_y  = y - 112
    belly_y  = y - 122
    chest_y  = y - 145
    neck_y   = y - 162
    head_cy  = y - 183

    ls = 18 * math.sin(phase)           # left leg swing
    rs = 18 * math.sin(phase + math.pi) # right leg swing
    body_bob = int(3 * abs(math.sin(phase)))

    # Adjust for bob
    for ref in ['foot_y','ankle_y','knee_y','hip_y','waist_y','belly_y',
                'chest_y','neck_y','head_cy']:
        locals()[ref]  # just referencing
    bob = body_bob  # apply to upper body
    chest_y  -= bob
    neck_y   -= bob
    head_cy  -= bob

    # ── Shoes (leather oxford) ──
    for side, swing in [(-13, ls), (13, rs)]:
        fx  = x + side + int(swing * 0.45)
        fy  = foot_y
        # Sole (thick rubber)
        pygame.draw.ellipse(surf, (18, 12, 8),  (fx-13, fy-9, 28, 11))
        # Upper leather
        pygame.draw.ellipse(surf, (28, 20, 14), (fx-12, fy-17, 26, 12))
        # Toe cap
        pygame.draw.ellipse(surf, (22, 15, 10), (fx-2,  fy-17, 14, 10))
        # Lace row
        for li in range(3):
            pygame.draw.line(surf, (200, 190, 180),
                             (fx - 5 + li*2, fy-14), (fx - 5 + li*2, fy-11), 1)
        # Heel
        pygame.draw.rect(surf, (15, 10, 6), (fx+10, fy-9, 5, 9))

    # ── Trousers (charcoal wool) ──
    for side, swing, opp in [(-13, ls, rs), (13, rs, ls)]:
        lx_hi  = x + side
        lx_lo  = x + side + int(swing * 0.4)
        # Upper leg
        col_t = (38, 40, 52)
        pygame.draw.polygon(surf, col_t, [
            (lx_hi - 9, hip_y), (lx_hi + 9, hip_y),
            (lx_lo + 8, knee_y), (lx_lo - 8, knee_y)
        ])
        # Highlight stripe
        pygame.draw.line(surf, (50, 52, 66),
                         (lx_hi + 1, hip_y), (lx_lo + 1, knee_y), 2)
        # Lower leg
        col_t2 = (44, 46, 60)
        pygame.draw.polygon(surf, col_t2, [
            (lx_lo - 7, knee_y), (lx_lo + 7, knee_y),
            (lx_lo + 6, ankle_y), (lx_lo - 6, ankle_y)
        ])
        # Crease at knee
        pygame.draw.line(surf, (28, 30, 42), (lx_lo-8, knee_y+2), (lx_lo+8, knee_y+2), 1)

    # Belt + buckle
    pygame.draw.rect(surf, (40, 28, 18), (x-18, waist_y-4, 36, 8), border_radius=2)
    pygame.draw.rect(surf, (160, 145, 70), (x-6, waist_y-4, 12, 8))  # buckle
    pygame.draw.rect(surf, (120, 108, 50), (x-3, waist_y-3, 6, 6))
    pygame.draw.rect(surf, (80, 72, 30),   (x-1, waist_y-1, 2, 3))

    # ── Jacket body (dark charcoal) ──
    jcol  = (42, 44, 54)
    jcol2 = (36, 38, 46)
    pygame.draw.polygon(surf, jcol, [
        (x-20, waist_y), (x+20, waist_y),
        (x+18, chest_y), (x-18, chest_y)
    ])
    # Jacket lapels
    pygame.draw.polygon(surf, jcol2, [
        (x,    chest_y+8), (x-18, chest_y),
        (x-12, waist_y)
    ])
    pygame.draw.polygon(surf, jcol2, [
        (x,    chest_y+8), (x+18, chest_y),
        (x+12, waist_y)
    ])
    # Pocket square (white)
    pygame.draw.polygon(surf, (230,230,235), [
        (x+10, chest_y+6), (x+16, chest_y+4),
        (x+17, chest_y+10), (x+11, chest_y+12)
    ])
    # Shirt collar (white)
    pygame.draw.polygon(surf, (235,235,240), [
        (x-5, neck_y+4), (x, neck_y-2), (x+5, neck_y+4)
    ])
    # Tie (burgundy, textured)
    pygame.draw.polygon(surf, (145, 20, 35), [
        (x-3, neck_y+2), (x+3, neck_y+2),
        (x+6, chest_y+18), (x, chest_y+26), (x-6, chest_y+18)
    ])
    # Tie knot
    pygame.draw.polygon(surf, (120, 15, 28), [
        (x-3, neck_y+2), (x+3, neck_y+2), (x, neck_y+8)
    ])
    # Tie clip (silver)
    pygame.draw.rect(surf, (180, 185, 195),
                     (x-4, chest_y+6, 8, 3), border_radius=1)

    # ── RIGHT ARM — raised, holding umbrella ──
    shr  = (x+18, chest_y+6)
    elbr = (x+32, chest_y-22)
    wrtr = (x+38, neck_y - 38)
    _limb(surf, jcol,          shr, elbr, 11)
    _limb(surf, jcol,          elbr, wrtr, 10)
    # Shirt cuff
    pygame.draw.line(surf, (220, 220, 225), (wrtr[0]-6, wrtr[1]+4), (wrtr[0]+6, wrtr[1]+4), 4)
    # Hand
    draw_circle_alpha(surf, (205, 165, 128, 255), wrtr, 8)
    # Fingers loosely gripping
    for fi in range(4):
        fa  = math.radians(70 + fi * 22)
        fpx = wrtr[0] + int(math.cos(fa) * 6)
        fpy = wrtr[1] + int(math.sin(fa) * 6)
        draw_circle_alpha(surf, (195, 155, 118, 255), (fpx, fpy), 3)
    # Watch (left wrist area — visible on raised arm)
    wr_wx = wrtr[0] - 8
    wr_wy = wrtr[1] - 3
    pygame.draw.rect(surf, (35, 30, 25), (wr_wx, wr_wy, 14, 9), border_radius=2)
    pygame.draw.rect(surf, (155, 160, 175),(wr_wx+1, wr_wy+1, 12, 7), border_radius=2)
    # Watch face numerals (tiny)
    draw_circle_alpha(surf, (240, 240, 245, 255), (wr_wx+7, wr_wy+4), 4)
    # Watch hands
    pygame.draw.line(surf, (20,20,20), (wr_wx+7, wr_wy+4), (wr_wx+9, wr_wy+2), 1)
    pygame.draw.line(surf, (20,20,20), (wr_wx+7, wr_wy+4), (wr_wx+7, wr_wy+6), 1)
    # Watch strap
    pygame.draw.rect(surf, (20, 15, 10), (wr_wx-2, wr_wy+2, 3, 5))
    pygame.draw.rect(surf, (20, 15, 10), (wr_wx+14, wr_wy+2, 3, 5))

    # ── LEFT ARM — around girl's shoulder ──
    shl    = (x-18, chest_y+6)
    arm_sw = 8 * math.sin(phase + math.pi * 0.5)
    elbl   = (x - 34 + int(arm_sw), chest_y + 18)
    hndl   = (x - 58 + int(arm_sw * 1.2), chest_y - 4)
    _limb(surf, jcol, shl, elbl, 11)
    _limb(surf, jcol, elbl, hndl, 10)
    # Hand resting on shoulder
    draw_circle_alpha(surf, (205, 165, 128, 255), hndl, 8)
    for fi in range(4):
        fa  = math.radians(-30 + fi * 18)
        fpx = hndl[0] + int(math.cos(fa) * 6)
        fpy = hndl[1] + int(math.sin(fa) * 5)
        draw_circle_alpha(surf, (195, 155, 118, 255), (fpx, fpy), 3)

    # ── Neck ──
    pygame.draw.line(surf, (200, 162, 124), (x, neck_y+2), (x, head_cy+20), 9)
    # Adam's apple
    pygame.draw.circle(surf, (185, 148, 112), (x, neck_y+8), 3)

    # ── Head ──
    _face(surf, x, head_cy, (205, 165, 128), (55, 35, 22), (32, 20, 10),
          gender='m', lip_col=(165, 88, 72))

    # Breath mist (cold night)
    if int(t * 3) % 6 < 3:
        for mi in range(3):
            mx = x + random.randint(-4, 4)
            my = head_cy + 18 + mi * 5
            draw_circle_alpha(surf, (200, 210, 230, max(0, 40 - mi*15)), (mx, my), 4 + mi)

    return wrtr, hndl  # (umbrella grip, left hand / shoulder position)


# ─────────────────────────────────────────────────────────────────────────────
#  GIRL
# ─────────────────────────────────────────────────────────────────────────────
def draw_girl(surf, x, y, t, phase):
    x, y = int(x), int(y)

    foot_y  = y
    ankle_y = y - 10
    knee_y  = y - 52
    hip_y   = y - 88
    waist_y = y - 100
    chest_y = y - 124
    neck_y  = y - 138
    head_cy = y - 158

    ls = 14 * math.sin(phase + 0.4)
    rs = 14 * math.sin(phase + math.pi + 0.4)
    body_bob = int(2.5 * abs(math.sin(phase)))
    bob = body_bob
    chest_y -= bob; neck_y -= bob; head_cy -= bob

    skirt_sway = 7 * math.sin(phase * 0.85 + 0.2)

    # ── Heeled boots ──
    for side, swing in [(-10, ls), (10, rs)]:
        fx = x + side + int(swing * 0.35)
        fy = foot_y
        # Heel
        pygame.draw.rect(surf, (45, 25, 18), (fx + 8, fy - 12, 6, 12))
        # Boot body
        pygame.draw.ellipse(surf, (60, 35, 25), (fx-11, fy-20, 23, 13))
        # Ankle strap
        pygame.draw.rect(surf, (50, 28, 20), (fx-10, fy-22, 22, 4))
        # Toe shine
        draw_ellipse_alpha(surf, (100, 65, 50, 80), (fx-8, fy-20, 8, 5))

    # ── Stocking / leg ──
    for side, swing in [(-9, ls), (9, rs)]:
        lx = x + side + int(swing * 0.28)
        pygame.draw.line(surf, (210, 185, 165), (lx, knee_y+2), (lx, ankle_y), 6)

    # ── Skirt (flowing, midnight teal) ──
    scol1 = (28, 95, 105)
    scol2 = (38, 118, 128)
    skirt_pts = [
        (x - 18,  hip_y),
        (x + 18,  hip_y),
        (x + 28 + int(skirt_sway), foot_y - 16),
        (x - 28 + int(skirt_sway), foot_y - 16),
    ]
    pygame.draw.polygon(surf, scol1, skirt_pts)
    # Skirt highlight fold
    pygame.draw.polygon(surf, scol2, [
        (x,      hip_y),
        (x + 8,  hip_y),
        (x + 12 + int(skirt_sway), foot_y - 16),
        (x + 2 + int(skirt_sway),  foot_y - 16),
    ])
    # Skirt shadow fold
    pygame.draw.polygon(surf, (20, 70, 80), [
        (x - 18, hip_y),
        (x - 10, hip_y),
        (x - 16 + int(skirt_sway), foot_y - 16),
        (x - 28 + int(skirt_sway), foot_y - 16),
    ])
    # Hem
    pygame.draw.line(surf, (22, 80, 90),
                     (x - 28 + int(skirt_sway), foot_y - 16),
                     (x + 28 + int(skirt_sway), foot_y - 16), 2)

    # ── Blouse (ivory silk) ──
    bcol = (228, 218, 200)
    pygame.draw.polygon(surf, bcol, [
        (x-14, waist_y), (x+14, waist_y),
        (x+13, chest_y), (x-13, chest_y)
    ])
    # Button line
    for by2 in range(chest_y + 8, waist_y, 10):
        draw_circle_alpha(surf, (200, 190, 175, 200), (x, by2), 2)
    # Collar
    pygame.draw.arc(surf, (210, 200, 185),
                    pygame.Rect(x-9, chest_y, 18, 10), 0, math.pi, 2)

    # ── Cardigan (dusty rose) ──
    ckcol = (175, 100, 88)
    pygame.draw.polygon(surf, ckcol, [
        (x-16, waist_y+2), (x-13, chest_y),
        (x-7,  chest_y-2), (x-9,  waist_y+2)
    ])
    pygame.draw.polygon(surf, ckcol, [
        (x+16, waist_y+2), (x+13, chest_y),
        (x+7,  chest_y-2), (x+9,  waist_y+2)
    ])

    # ── Arms ──
    arm_skin = (218, 180, 145)
    # Right arm (holding handbag)
    arm_sw = 8 * math.sin(phase + 0.3)
    shr = (x+13, chest_y+5)
    elr = (x+22, chest_y+22)
    hnr = (x+20, waist_y+12)
    _limb(surf, arm_skin, shr, elr, 8)
    _limb(surf, arm_skin, elr, hnr, 7)
    draw_circle_alpha(surf, (*arm_skin, 255), hnr, 7)
    # Handbag
    bag_x = hnr[0] + 2
    bag_y = hnr[1] + 4
    pygame.draw.rect(surf, (135, 65, 55), (bag_x-10, bag_y, 22, 18), border_radius=4)
    pygame.draw.rect(surf, (115, 52, 42), (bag_x-9, bag_y+1, 20, 16), border_radius=3)
    # Bag clasp
    pygame.draw.rect(surf, (190, 165, 80), (bag_x-3, bag_y, 6, 4), border_radius=1)
    # Bag strap
    pygame.draw.line(surf, (115, 52, 42),
                     (bag_x-8, bag_y), (bag_x-12, bag_y-10), 2)
    # Strap over hand
    pygame.draw.line(surf, (115, 52, 42),
                     hnr, (bag_x-8, bag_y), 2)

    # Left arm (slightly swinging)
    shl = (x-13, chest_y+5)
    ell = (x - 22 - int(arm_sw*0.5), chest_y + 22)
    hnl = (x - 20 - int(arm_sw), waist_y + 14)
    _limb(surf, arm_skin, shl, ell, 8)
    _limb(surf, arm_skin, ell, hnl, 7)
    draw_circle_alpha(surf, (*arm_skin, 255), hnl, 7)
    # Bracelet
    pygame.draw.rect(surf, (195, 165, 80), (hnl[0]-6, hnl[1]-3, 12, 4), border_radius=2)

    # ── Neck ──
    pygame.draw.line(surf, arm_skin, (x, neck_y+2), (x, head_cy+14), 8)
    # Necklace
    for ni in range(-3, 4):
        nx = x + ni * 4
        ny = chest_y - 4
        draw_circle_alpha(surf, (195, 165, 80, 200), (nx, ny), 2)

    # ── Head ──
    _face(surf, x, head_cy, (218, 180, 145), (50, 32, 20), (38, 22, 10),
          gender='f', lip_col=(195, 80, 78))

    # Earrings (dangling gold)
    for es in [-1, 1]:
        ex2 = x + es * 19
        ey2 = head_cy + 4
        draw_circle_alpha(surf, (195, 165, 80, 255), (ex2, ey2+2), 3)
        pygame.draw.line(surf, (175, 148, 65), (ex2, ey2+5), (ex2, ey2+12), 2)
        draw_circle_alpha(surf, (215, 185, 90, 255), (ex2, ey2+13), 3)

    # Breath mist
    if int(t * 3 + 1.5) % 6 < 3:
        for mi in range(3):
            mx = x + random.randint(-3, 3)
            my = head_cy + 17 + mi * 5
            draw_circle_alpha(surf, (200, 210, 230, max(0, 35 - mi*12)), (mx, my), 3 + mi)

# ─────────────────────────────────────────────────────────────────────────────
#  AMBIENT HEARTS (subtle romantic drift)
# ─────────────────────────────────────────────────────────────────────────────
hearts = []
heart_timer = 0.0

class Heart:
    def __init__(self, x, y):
        self.x    = float(x)
        self.y    = float(y)
        self.vy   = -random.uniform(0.3, 0.9)
        self.vx   = random.uniform(-0.3, 0.3)
        self.life = random.uniform(2.0, 4.0)
        self.age  = 0.0
        self.size = random.uniform(4, 9)
        self.col  = (random.randint(200,240), random.randint(80,130), random.randint(100,150))
        self.rot  = random.uniform(-0.3, 0.3)
        self.angle= 0.0

    def update(self, dt):
        self.x    += self.vx * dt * 30
        self.y    += self.vy * dt * 30
        self.angle+= self.rot * dt * 30
        self.age  += dt

    @property
    def alive(self):
        return self.age < self.life

    def draw(self, surf):
        ratio = 1 - self.age / self.life
        a = int(160 * ratio)
        s = self.size * ratio
        if s < 1:
            return
        # Heart from two circles + triangle
        for ox in [-s*0.32, s*0.32]:
            draw_circle_alpha(surf, (*self.col, a),
                              (self.x + ox, self.y - s*0.28), s*0.52)
        draw_polygon_alpha(surf, (*self.col, a), [
            (self.x - s*0.85, self.y - s*0.1),
            (self.x + s*0.85, self.y - s*0.1),
            (self.x,          self.y + s*0.9),
        ])

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN LOOP STATE
# ─────────────────────────────────────────────────────────────────────────────
couple_x   = float(W + 240)
walk_speed = 0.55
walk_phase = 0.0
t          = 0.0
frame      = 0

splash_timer     = 0.0
puddle_rip_timer = 0.0
lightning_timer  = random.uniform(10, 25)
lightning_flash  = 0.0
last_foot_x      = couple_x

# Font (created once)
try:
    font_italic = pygame.font.SysFont("georgia", 16, italic=True)
    font_bold   = pygame.font.SysFont("georgia", 22, bold=True, italic=True)
except:
    font_italic = pygame.font.SysFont(None, 16)
    font_bold   = pygame.font.SysFont(None, 22)

# ─────────────────────────────────────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────────────────────────────────────
running = True
while running:
    raw_dt = clock.tick(FPS) / 1000.0
    dt     = min(raw_dt, 0.05) * 60      # normalised, capped
    t     += raw_dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # ── Update timers / physics ──────────────────────────────────────────────

    # Moon rises
    moon.update(dt)

    # Clouds drift
    for c in clouds:
        c.update(dt)

    # Rain
    rain_far.update(dt)
    rain_mid.update(dt)
    rain_near.update(dt)

    # Couple walk
    couple_x  -= walk_speed * dt
    walk_phase += 0.038 * dt
    if couple_x < -260:
        couple_x = float(W + 260)

    # Footstep ripples (when foot hits ground)
    if abs(couple_x - last_foot_x) > 38:
        last_foot_x = couple_x
        for side in [-16, 16]:
            footstep_ripples.append([couple_x + side, GROUND_Y + 6,
                                     1.0, 14.0, 0.0, 0.45])

    for rip in footstep_ripples:
        rip[2] += 22 * raw_dt
        rip[4]  = max(0, int(160 * (1 - rip[2] / rip[3])))
    footstep_ripples = [r for r in footstep_ripples if r[2] < r[3]]

    # Splashes
    splash_timer += raw_dt
    if splash_timer > 0.06:
        splash_timer = 0.0
        for _ in range(random.randint(3, 8)):
            sx = random.uniform(0, W)
            sy = GROUND_Y + random.uniform(2, 16)
            splashes.append(Splash(sx, sy, random.uniform(0.5, 1.5)))
    for sp in splashes:
        sp.update(raw_dt)
    splashes = [sp for sp in splashes if sp.alive]

    # Puddle ripples
    puddle_rip_timer += raw_dt
    if puddle_rip_timer > 0.35:
        puddle_rip_timer = 0.0
        for (px, py, pw, ph) in PUDDLES:
            if random.random() < 0.6:
                puddle_ripples.append([
                    px + random.randint(-int(pw*0.3), int(pw*0.3)),
                    py + random.randint(-2, 2),
                    1.0, random.uniform(14, 26), 180
                ])
    for rip in puddle_ripples:
        rip[2] += 18 * raw_dt
        rip[4]  = max(0, int(180 * (1 - rip[2] / rip[3])))
    puddle_ripples = [r for r in puddle_ripples if r[4] > 0]

    # Mist
    for m in mist_particles:
        m.update(raw_dt)

    # Lightning
    lightning_timer -= raw_dt
    if lightning_timer <= 0:
        lightning_flash = random.uniform(0.12, 0.28)
        lightning_timer = random.uniform(8, 22)
    if lightning_flash > 0:
        lightning_flash = max(0, lightning_flash - raw_dt * 4)

    # Hearts
    heart_timer += raw_dt
    if heart_timer > 1.8:
        heart_timer = 0.0
        hx = couple_x - 20 + random.uniform(-15, 15)
        hy = GROUND_Y - 195 + random.uniform(-10, 10)
        hearts.append(Heart(hx, hy))
    for h in hearts:
        h.update(raw_dt)
    hearts = [h for h in hearts if h.alive]

    # ── DRAW ─────────────────────────────────────────────────────────────────
    screen.blit(bg_surf, (0, 0))

    # Lightning sky flash
    if lightning_flash > 0.01:
        fl_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        fl_surf.fill((200, 210, 240, int(lightning_flash * 180)))
        screen.blit(fl_surf, (0, 0))

    # Stars (dimmed near moon)
    for star in stars:
        star.draw(screen, t)

    # Moon
    moon.draw(screen)

    # Far rain layer
    rain_far.draw(screen)

    # Clouds (partially occlude moon)
    for c in clouds:
        c.draw(screen)

    # Mid rain
    rain_mid.draw(screen)

    # Trees (behind lamp)
    for tx in TREE_POSITIONS:
        draw_tree(screen, tx, t, scale=1.0 if tx > 100 else 0.85)

    # Lamps
    draw_lamp(screen, LAMP1_X, t, scale=1.0)
    draw_lamp(screen, LAMP2_X, t, scale=0.82)

    # Ground (pavement, puddles, wet sheen)
    draw_ground(screen, t)

    # Grass
    for blade in grass:
        blade.draw(screen, t)

    # Mist
    for m in mist_particles:
        m.draw(screen)

    # Splashes
    for sp in splashes:
        sp.draw(screen)

    # Near rain (over characters? No — characters drawn after)
    # (near rain goes in front of everything for immersion)

    # ── Characters ───────────────────────────────────────────────────────────
    gx  = int(couple_x) - 44
    bx  = int(couple_x)
    gy  = GROUND_Y
    by_ = GROUND_Y

    # Girl first (boy's arm will overlap her)
    draw_girl(screen, gx, gy, t, walk_phase)
    # Boy (returns grip point)
    grip, left_hand = draw_boy(screen, bx, by_, t, walk_phase)

    # Umbrella (bob with walk)
    bob_umb = 3 * math.sin(walk_phase * 2)
    umb_cx  = (bx + gx) // 2 + 6
    umb_cy  = by_ - 238
    shaft_tip = draw_umbrella(screen, umb_cx, umb_cy, t, bob_umb)

    # Connect boy's right hand to shaft
    pygame.draw.line(screen, (42, 30, 18), grip, shaft_tip, 4)
    pygame.draw.line(screen, (60, 44, 28), grip, shaft_tip, 2)

    # Near rain (front layer, partially over figures)
    rain_near.draw(screen)

    # Hearts
    for h in hearts:
        h.draw(screen)

    # ── Atmospheric horizon mist strip ───────────────────────────────────────
    mist_surf = pygame.Surface((W, 60), pygame.SRCALPHA)
    for mi in range(60):
        a = int(28 * (1 - mi / 60))
        pygame.draw.line(mist_surf, (*C_MIST, a), (0, mi), (W, mi))
    screen.blit(mist_surf, (0, HORIZON_Y - 10))

    # ── Vignette (darken edges) ───────────────────────────────────────────────
    vig_surf = pygame.Surface((W, H), pygame.SRCALPHA)
    for vi in range(100):
        a = int(vi * 0.7)
        pygame.draw.rect(vig_surf, (0, 0, 0, a),
                         (vi, vi, W - vi*2, H - vi*2), 1)
    screen.blit(vig_surf, (0, 0))

    # ── UI Caption ────────────────────────────────────────────────────────────
    title  = font_bold.render("♥  A Rainy Night Walk  ♥", True, (180, 160, 200))
    sub    = font_italic.render("Press ESC to exit", True, (100, 110, 140))
    screen.blit(title, (W//2 - title.get_width()//2, H - 44))
    screen.blit(sub,   (W//2 - sub.get_width()//2,   H - 22))

    pygame.display.flip()
    frame += 1

pygame.quit()
sys.exit()
