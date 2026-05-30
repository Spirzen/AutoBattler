"""Экранные переходы и кинематографичные баннеры."""

import math
import pygame
import settings


class ScreenFade:
    """Плавное затемнение / осветление экрана."""

    def __init__(self):
        self.active = False
        self.alpha = 0
        self.target = 0
        self.speed = 900  # alpha per second
        self.on_complete = None
        self.color = (0, 0, 0)

    def fade_to(self, target: int, on_complete=None, speed: int | None = None):
        self.active = True
        self.target = max(0, min(255, target))
        self.on_complete = on_complete
        if speed:
            self.speed = speed

    def fade_out(self, on_complete=None, speed: int | None = None):
        self.fade_to(255, on_complete, speed)

    def fade_in(self, on_complete=None, speed: int | None = None):
        self.fade_to(0, on_complete, speed)

    def snap(self, alpha: int):
        self.alpha = max(0, min(255, alpha))
        self.target = self.alpha
        self.active = self.alpha != self.target

    def update(self, dt: float):
        if not self.active:
            return
        step = self.speed * dt / 1000
        if self.alpha < self.target:
            self.alpha = min(self.target, self.alpha + step)
        elif self.alpha > self.target:
            self.alpha = max(self.target, self.alpha - step)
        if self.alpha == self.target:
            self.active = self.alpha != 0 and self.alpha != 255
            cb = self.on_complete
            self.on_complete = None
            if cb:
                cb()

    def draw(self, screen: pygame.Surface):
        if self.alpha <= 0:
            return
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((*self.color, int(self.alpha)))
        screen.blit(overlay, (0, 0))

    @property
    def blocking(self) -> bool:
        return self.active or self.alpha >= 200


class CinematicBanner:
    """Эпичный баннер: «БОСС», «ЭЛИТА», «БОЙ!» с анимацией."""

    __slots__ = ("text", "subtitle", "color", "life", "max_life", "style")

    def __init__(self, text: str, subtitle: str = "", color=None, duration: int = 2400, style: str = "default"):
        self.text = text
        self.subtitle = subtitle
        self.color = color or settings.TEXT_GOLD
        self.life = duration
        self.max_life = duration
        self.style = style

    def update(self, dt: float) -> bool:
        self.life -= dt
        return self.life > 0

    def draw(self, screen: pygame.Surface, fonts: dict):
        if self.life <= 0:
            return
        w, h = screen.get_size()
        t = 1 - self.life / self.max_life
        # Вход: 0→0.3, удержание: 0.3→0.7, выход: 0.7→1
        if t < 0.15:
            prog = t / 0.15
            alpha = int(255 * prog)
            scale = 1.4 - 0.4 * prog
        elif t < 0.75:
            alpha = 255
            scale = 1.0
        else:
            prog = (t - 0.75) / 0.25
            alpha = int(255 * (1 - prog))
            scale = 1.0 + 0.2 * prog

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, int(140 * alpha / 255)))
        screen.blit(overlay, (0, 0))

        font_xl = fonts.get("xl")
        font_md = fonts.get("md")
        if not font_xl:
            return

        title_surf = font_xl.render(self.text, True, self.color)
        if scale != 1.0:
            tw = max(1, int(title_surf.get_width() * scale))
            th = max(1, int(title_surf.get_height() * scale))
            title_surf = pygame.transform.smoothscale(title_surf, (tw, th))
        title_surf.set_alpha(alpha)

        bar_h = int(90 * scale)
        bar_y = h // 2 - bar_h // 2
        bar = pygame.Surface((w, bar_h), pygame.SRCALPHA)
        bar_color = self.color if self.style == "boss" else settings.ACCENT
        pygame.draw.rect(bar, (*bar_color, int(40 * alpha / 255)), bar.get_rect())
        pygame.draw.line(bar, (*bar_color, int(180 * alpha / 255)), (0, 0), (w, 0), 3)
        pygame.draw.line(bar, (*bar_color, int(180 * alpha / 255)), (0, bar_h), (w, bar_h), 3)
        screen.blit(bar, (0, bar_y))

        if self.style == "boss":
            pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 120)
            glow = pygame.Surface((w, bar_h + 20), pygame.SRCALPHA)
            gc = (*settings.TEXT_RED, int(30 * pulse * alpha / 255))
            pygame.draw.rect(glow, gc, glow.get_rect(), border_radius=0)
            screen.blit(glow, (0, bar_y - 10))

        tr = title_surf.get_rect(center=(w // 2, h // 2))
        screen.blit(title_surf, tr)

        if self.subtitle and font_md:
            sub_surf = font_md.render(self.subtitle, True, settings.TEXT_GRAY)
            sub_surf.set_alpha(int(alpha * 0.85))
            sr = sub_surf.get_rect(center=(w // 2, h // 2 + int(50 * scale)))
            screen.blit(sub_surf, sr)


class BannerQueue:
    """Очередь баннеров — показывает по одному."""

    def __init__(self):
        self.current: CinematicBanner | None = None
        self._pending: list[CinematicBanner] = []

    def show(self, text: str, subtitle: str = "", color=None, duration: int = 2400, style: str = "default"):
        banner = CinematicBanner(text, subtitle, color, duration, style)
        if self.current is None:
            self.current = banner
        else:
            self._pending.append(banner)

    def update(self, dt: float):
        if self.current:
            if not self.current.update(dt):
                self.current = self._pending.pop(0) if self._pending else None

    def draw(self, screen: pygame.Surface, fonts: dict):
        if self.current:
            self.current.draw(screen, fonts)

    @property
    def active(self) -> bool:
        return self.current is not None
