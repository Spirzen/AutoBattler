import random
import math
import pygame
import settings


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "color", "life", "max_life", "size")

    def __init__(self, x, y, vx, vy, color, life, size):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.life = self.max_life = life
        self.size = size

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt / 16
        self.y += self.vy * dt / 16
        self.vy += 0.15 * dt / 16
        return self.life > 0


class FloatingText:
    __slots__ = ("x", "y", "text", "color", "life", "max_life", "size", "vy")

    def __init__(self, x, y, text, color, life=900, size=28, vy=-1.2):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.life = self.max_life = life
        self.size = size
        self.vy = vy

    def update(self, dt):
        self.life -= dt
        self.y += self.vy * dt / 16
        return self.life > 0


class FlashRing:
    __slots__ = ("x", "y", "radius", "max_radius", "color", "life", "max_life")

    def __init__(self, x, y, color, max_radius=60, life=400):
        self.x, self.y = x, y
        self.radius = 8
        self.max_radius = max_radius
        self.color = color
        self.life = self.max_life = life

    def update(self, dt):
        self.life -= dt
        t = 1 - self.life / self.max_life
        self.radius = 8 + (self.max_radius - 8) * t
        return self.life > 0


ATTACK_STYLES = {
    "slash": {
        "words": ["РАЗРЫВ!", "РУБИ!", "БАХ!", "УДАР!"],
        "colors": [(255, 80, 60), (255, 140, 80), (255, 200, 100)],
        "shake": 4,
    },
    "boom": {
        "words": ["БУМ!", "БДЫЩ!", "ВЖУХ!", "КРАХ!"],
        "colors": [(255, 200, 50), (255, 150, 30), (255, 100, 40)],
        "shake": 8,
    },
    "fire": {
        "words": ["ЖАР!", "ОГОНЬ!", "ПЫЩ!", "ЖЖЖ!"],
        "colors": [(255, 120, 30), (255, 80, 20), (255, 200, 60)],
        "shake": 5,
    },
    "magic": {
        "words": ["БЫЩ!", "МГИЯ!", "ВЖУУУ!", "ХРУСЬ!"],
        "colors": [(180, 100, 255), (120, 180, 255), (200, 150, 255)],
        "shake": 3,
    },
    "block": {
        "words": ["ЗАЩИТА!", "ЩИТ!", "БРОНЯ!"],
        "colors": [(80, 160, 255), (100, 200, 255), (60, 130, 220)],
        "shake": 1,
    },
    "heal": {
        "words": ["+HP", "ИСЦЕЛЕНИЕ", "ЖИЗНЬ"],
        "colors": [(80, 220, 120), (120, 255, 160)],
        "shake": 0,
    },
    "buff": {
        "words": ["СИЛА!", "УСИЛЕНИЕ!", "МОЩЬ!"],
        "colors": [(255, 210, 80), (255, 180, 50)],
        "shake": 2,
    },
}


class Confetti:
    __slots__ = ("x", "y", "vx", "vy", "color", "life", "max_life", "size", "spin", "angle")

    def __init__(self, x, y, color, life=3000):
        self.x, self.y = x, y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-6, -2)
        self.color = color
        self.life = self.max_life = life
        self.size = random.randint(4, 9)
        self.spin = random.uniform(-0.15, 0.15)
        self.angle = random.random() * 6.28

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt / 16
        self.y += self.vy * dt / 16
        self.vy += 0.12 * dt / 16
        self.angle += self.spin * dt / 16
        return self.life > 0


class ScreenFlash:
    __slots__ = ("color", "life", "max_life")

    def __init__(self, color, life=180):
        self.color = color
        self.life = self.max_life = life

    def update(self, dt):
        self.life -= dt
        return self.life > 0


class CombatEffects:
    """Визуальные эффекты боя."""

    def __init__(self):
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []
        self.rings: list[FlashRing] = []
        self.confetti: list[Confetti] = []
        self.flashes: list[ScreenFlash] = []
        self.shake_timer = 0
        self.shake_intensity = 0
        self.slowmo_timer = 0
        self._fonts: dict[int, pygame.font.Font] = {}

    def _font(self, size):
        if size not in self._fonts:
            self._fonts[size] = pygame.font.SysFont("segoeui", size, bold=True)
        return self._fonts[size]

    def _shake(self, amount):
        self.shake_timer = max(self.shake_timer, 280)
        self.shake_intensity = max(self.shake_intensity, amount)

    def _spawn_particles(self, x, y, colors, count=14, speed=4):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(speed * 0.4, speed)
            self.particles.append(Particle(
                x, y,
                math.cos(angle) * spd,
                math.sin(angle) * spd,
                random.choice(colors),
                random.randint(300, 700),
                random.randint(3, 7),
            ))

    def _spawn_text(self, x, y, style_key, damage=None):
        style = ATTACK_STYLES[style_key]
        word = random.choice(style["words"])
        if damage is not None:
            word = f"{word}  −{damage}"
        color = random.choice(style["colors"])
        self.texts.append(FloatingText(x, y - 20, word, color, size=random.randint(22, 32)))
        self._shake(style["shake"])

    def spawn_attack(self, x, y, damage=0, style=None):
        style = style or random.choice(["slash", "boom", "fire", "magic"])
        s = ATTACK_STYLES[style]
        count = 18 + min(damage // 3, 12)
        self._spawn_particles(x, y, s["colors"], count=count, speed=5)
        self.rings.append(FlashRing(x, y, s["colors"][0], max_radius=70))
        self._spawn_text(x, y, style, damage)
        if damage >= 15:
            self.flashes.append(ScreenFlash(s["colors"][0], life=120))
            self.slowmo_timer = max(self.slowmo_timer, 80)
            self._shake(min(12, 4 + damage // 4))
        if damage >= 25:
            self.texts.append(FloatingText(x, y - 50, "КРИТ!", (255, 220, 60), size=36, life=1100))

    def spawn_block(self, x, y, amount=0):
        s = ATTACK_STYLES["block"]
        self._spawn_particles(x, y, s["colors"], count=10, speed=3)
        self.rings.append(FlashRing(x, y, s["colors"][0], max_radius=50, life=350))
        txt = f"{random.choice(s['words'])} +{amount}" if amount else random.choice(s["words"])
        self.texts.append(FloatingText(x, y, txt, s["colors"][0], size=24))
        self._shake(1)

    def spawn_heal(self, x, y, amount):
        s = ATTACK_STYLES["heal"]
        self._spawn_particles(x, y, s["colors"], count=12, speed=2.5)
        self.texts.append(FloatingText(x, y, f"+{amount}", s["colors"][0], size=26, vy=-0.8))
        self._shake(0)

    def spawn_buff(self, x, y):
        s = ATTACK_STYLES["buff"]
        self._spawn_particles(x, y, s["colors"], count=8, speed=2)
        self._spawn_text(x, y, "buff")

    def spawn_enemy_hit(self, x, y, damage):
        """Враг бьёт игрока."""
        self._spawn_particles(x, y, [(255, 60, 60), (200, 40, 40)], count=12, speed=4)
        self.rings.append(FlashRing(x, y, (255, 60, 60), max_radius=55, life=300))
        self.texts.append(FloatingText(x, y - 10, f"−{damage}", (255, 80, 80), size=30))
        self.flashes.append(ScreenFlash((255, 40, 40), life=100))
        self._shake(6)

    def spawn_victory(self):
        """Конфetti при победе."""
        w, h = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        colors = [
            settings.TEXT_GOLD, settings.ACCENT_GLOW, settings.TEXT_GREEN,
            settings.TEXT_BLUE, (255, 120, 180), (255, 200, 80),
        ]
        for _ in range(120):
            self.confetti.append(Confetti(
                random.randint(0, w), random.randint(-50, h // 3),
                random.choice(colors),
                life=random.randint(2500, 4500),
            ))
        self.flashes.append(ScreenFlash(settings.TEXT_GOLD, life=250))
        self._shake(3)

    def spawn_lightning(self, x1, y1, x2, y2):
        """Молния между двумя точками (для AOE)."""
        mid_x = (x1 + x2) // 2 + random.randint(-30, 30)
        mid_y = (y1 + y2) // 2 + random.randint(-20, 20)
        for px, py in [(x1, y1), (mid_x, mid_y), (x2, y2)]:
            self._spawn_particles(px, py, [(180, 220, 255), (120, 180, 255)], count=8, speed=6)
        self.rings.append(FlashRing(x2, y2, (150, 200, 255), max_radius=90, life=350))

    def get_time_scale(self) -> float:
        if self.slowmo_timer > 0:
            return 0.35
        return 1.0

    def update(self, dt):
        scale = self.get_time_scale()
        eff_dt = dt * scale
        if self.slowmo_timer > 0:
            self.slowmo_timer -= dt
        self.particles = [p for p in self.particles if p.update(eff_dt)]
        self.texts = [t for t in self.texts if t.update(eff_dt)]
        self.rings = [r for r in self.rings if r.update(eff_dt)]
        self.confetti = [c for c in self.confetti if c.update(eff_dt)]
        self.flashes = [f for f in self.flashes if f.update(eff_dt)]
        if self.shake_timer > 0:
            self.shake_timer -= dt
            if self.shake_timer <= 0:
                self.shake_intensity = 0

    def get_shake_offset(self):
        if self.shake_timer <= 0:
            return 0, 0
        i = self.shake_intensity
        return random.randint(-i, i), random.randint(-i, i)

    def draw(self, screen):
        for flash in self.flashes:
            alpha = int(80 * flash.life / flash.max_life)
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((*flash.color, alpha))
            screen.blit(overlay, (0, 0))

        for c in self.confetti:
            alpha = int(255 * min(1, c.life / (c.max_life * 0.3)))
            w, h = c.size, max(2, c.size // 2)
            surf = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
            pts = [
                (1, 1), (w + 1, 1), (w + 1, h + 1), (1, h + 1),
            ]
            pygame.draw.polygon(surf, (*c.color, alpha), pts)
            screen.blit(surf, (int(c.x), int(c.y)))

        for ring in self.rings:
            alpha = int(180 * ring.life / ring.max_life)
            surf = pygame.Surface((ring.max_radius * 2, ring.max_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*ring.color, alpha),
                               (ring.max_radius, ring.max_radius), int(ring.radius), 3)
            screen.blit(surf, (ring.x - ring.max_radius, ring.y - ring.max_radius))

        for p in self.particles:
            alpha = int(255 * p.life / p.max_life)
            s = pygame.Surface((p.size * 2, p.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p.color, alpha), (p.size, p.size), p.size)
            screen.blit(s, (p.x - p.size, p.y - p.size))

        for t in self.texts:
            alpha = int(255 * min(1, t.life / (t.max_life * 0.5)))
            font = self._font(t.size)
            surf = font.render(t.text, True, t.color)
            surf.set_alpha(alpha)
            rect = surf.get_rect(center=(int(t.x), int(t.y)))
            screen.blit(surf, rect)
