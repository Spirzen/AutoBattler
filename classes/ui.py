import pygame
import math
import settings
import locale as loc
from classes.enemy import INTENT_COLORS
from classes.hover_anim import hover_val, lerp, lerp_color


class UI:
    """Отрисовка интерфейса."""

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font_sm = self.font_md = self.font_lg = self.font_xl = None
        self.font_title = None
        self._bg_cache = None
        self.hover = None
        self._frame_dt = 16.0
        self._init_fonts()

    def set_hover_anim(self, anim):
        self.hover = anim

    def _init_fonts(self):
        pygame.font.init()
        font_name = None
        for name in settings.FONT_NAMES:
            try:
                test = pygame.font.SysFont(name, 16)
                if test:
                    font_name = name
                    break
            except Exception:
                continue
        fn = font_name or None
        self.font_sm = pygame.font.SysFont(fn, 15)
        self.font_md = pygame.font.SysFont(fn, 18)
        self.font_lg = pygame.font.SysFont(fn, 26, bold=True)
        self.font_xl = pygame.font.SysFont(fn, 42, bold=True)
        self.font_title = pygame.font.SysFont(fn, 52, bold=True)
        self.font_card_name = pygame.font.SysFont(fn, 17, bold=True)
        self.font_card_desc = pygame.font.SysFont(fn, 12)
        self.font_card_stat = pygame.font.SysFont(fn, 22, bold=True)
        self.font_card_flavor = pygame.font.SysFont(fn, 11, italic=True)
        self._bg_cache = None
        self._bg_stars = None
        self._tooltip_card = None
        self._tooltip_anchor = None
        self._tooltip_energy = None

    def draw_gradient_bg(self, variant: str = "default"):
        w, h = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        if self._bg_cache is None or self._bg_cache.get_size() != (w, h):
            self._bg_cache = pygame.Surface((w, h))
            for y in range(h):
                t = y / h
                t2 = t * t
                r = int(settings.BG_DARK[0] * (1 - t) + settings.BG_DARK2[0] * t + settings.BG_DARK3[0] * t2 * 0.3)
                g = int(settings.BG_DARK[1] * (1 - t) + settings.BG_DARK2[1] * t + settings.BG_DARK3[1] * t2 * 0.3)
                b = int(settings.BG_DARK[2] * (1 - t) + settings.BG_DARK2[2] * t + settings.BG_DARK3[2] * t2 * 0.3)
                pygame.draw.line(self._bg_cache, (min(r, 255), min(g, 255), min(b, 255)), (0, y), (w, y))

            if self._bg_stars is None:
                import random
                random.seed(42)
                self._bg_stars = []
                for _ in range(80):
                    self._bg_stars.append({
                        "x": random.randint(0, w),
                        "y": random.randint(0, h),
                        "size": random.choice([1, 1, 2, 2, 3]),
                        "phase": random.random() * 6.28,
                        "speed": 0.5 + random.random() * 2,
                    })

        self.screen.blit(self._bg_cache, (0, 0))

        t = pygame.time.get_ticks() / 1000
        aurora = pygame.Surface((w, h), pygame.SRCALPHA)
        for i, (color, ox, oy, freq) in enumerate([
            (settings.BG_AURORA1, 0.2, 0.15, 0.15),
            (settings.BG_AURORA2, 0.7, 0.25, 0.12),
            (settings.BG_AURORA3, 0.45, 0.6, 0.18),
        ]):
            cx = int(w * ox + math.sin(t * freq + i) * w * 0.08)
            cy = int(h * oy + math.cos(t * freq * 0.7 + i * 2) * h * 0.06)
            radius = int(180 + 40 * math.sin(t * 0.3 + i))
            for r in range(radius, 0, -8):
                alpha = int(12 * (r / radius) ** 2)
                pygame.draw.circle(aurora, (*color, alpha), (cx, cy), r)
        self.screen.blit(aurora, (0, 0))

        if self._bg_stars:
            for star in self._bg_stars:
                twinkle = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * star["speed"] + star["phase"]))
                alpha = int(80 + 120 * twinkle)
                sz = star["size"]
                s = pygame.Surface((sz * 2 + 2, sz * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (220, 210, 255, alpha), (sz + 1, sz + 1), sz)
                self.screen.blit(s, (star["x"], star["y"]))

        for i in range(20):
            x = (math.sin(t * 0.25 + i * 1.9) * 0.5 + 0.5) * w
            y = (math.cos(t * 0.18 + i * 2.1) * 0.5 + 0.5) * h
            alpha = int(20 + 15 * math.sin(t * 0.8 + i))
            glow = pygame.Surface((6, 6), pygame.SRCALPHA)
            glow.fill((*settings.ACCENT_GLOW, alpha))
            self.screen.blit(glow, (int(x), int(y)))

        vignette = pygame.Surface((w, h), pygame.SRCALPHA)
        for edge in range(80):
            alpha = int(edge * 1.2)
            pygame.draw.rect(vignette, (0, 0, 0, alpha), (edge, edge, w - edge * 2, h - edge * 2), 1)
        self.screen.blit(vignette, (0, 0))

    def draw_text(self, text, x, y, color=settings.TEXT_WHITE, font=None, center=False, shadow=True):
        font = font or self.font_md
        if shadow:
            sh = font.render(str(text), True, (0, 0, 0))
            sr = sh.get_rect()
            if center:
                sr.center = (x + 1, y + 1)
            else:
                sr.topleft = (x + 1, y + 1)
            sh.set_alpha(120)
            self.screen.blit(sh, sr)
        surf = font.render(str(text), True, color)
        rect = surf.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surf, rect)
        return rect

    def _fit_text(self, text, font, max_w):
        """Обрезает текст с многоточием если не влезает."""
        text = str(text)
        if font.size(text)[0] <= max_w:
            return text
        while len(text) > 1 and font.size(text + "…")[0] > max_w:
            text = text[:-1]
        return text + "…"

    def draw_button(self, text, rect: pygame.Rect, hover=False, active=True, accent=False):
        h = hover_val(hover)
        lift = int(4 * h)
        draw_rect = rect.copy()
        draw_rect.y -= lift

        if not active:
            bg = (30, 28, 40)
            border = (60, 55, 75)
        else:
            bg = lerp_color(settings.BG_PANEL, settings.BG_PANEL_LIGHT, h)
            border = lerp_color(
                settings.ACCENT if accent else (80, 70, 110),
                settings.ACCENT_GLOW if accent else settings.BORDER_GOLD,
                h,
            )

        shadow = draw_rect.copy()
        shadow.y += 3 + int(2 * h)
        pygame.draw.rect(self.screen, (0, 0, 0, 80), shadow, border_radius=10)
        pygame.draw.rect(self.screen, bg, draw_rect, border_radius=10)
        pygame.draw.rect(self.screen, border, draw_rect, 2, border_radius=10)
        if h > 0.01:
            glow = draw_rect.inflate(int(4 + 4 * h), int(4 + 4 * h))
            glow_surf = pygame.Surface(glow.size, pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (*settings.ACCENT_GLOW, int(50 * h)), glow_surf.get_rect(), 1, border_radius=12)
            self.screen.blit(glow_surf, glow.topleft)

        tc = settings.TEXT_WHITE if active else settings.TEXT_GRAY
        label = self._fit_text(text, self.font_md, draw_rect.width - 16)
        self.draw_text(label, draw_rect.centerx, draw_rect.centery, tc, self.font_md, center=True, shadow=False)
        return rect

    def draw_panel(self, rect: pygame.Rect, alpha=220, border=True):
        surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        surf.fill((*settings.BG_PANEL, alpha))
        self.screen.blit(surf, rect.topleft)
        if border:
            pygame.draw.rect(self.screen, (70, 60, 100), rect, 1, border_radius=8)

    def draw_input(self, rect: pygame.Rect, text: str, placeholder: str, active: bool, cursor: bool):
        bg = settings.BG_INPUT if not active else (35, 30, 55)
        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        border_c = settings.ACCENT_GLOW if active else (60, 55, 80)
        pygame.draw.rect(self.screen, border_c, rect, 2, border_radius=8)
        display = self._fit_text(text if text else placeholder, self.font_md, rect.width - 20)
        color = settings.TEXT_WHITE if text else settings.TEXT_GRAY
        self.draw_text(display, rect.x + 10, rect.centery, color, self.font_md, center=False, shadow=False)
        if active and cursor:
            cx = rect.x + 10 + self.font_md.size(text)[0] + 2
            pygame.draw.line(self.screen, settings.ACCENT_GLOW, (cx, rect.y + 8), (cx, rect.bottom - 8), 2)

    def draw_number_input(self, ni, label):
        label_rect = pygame.Rect(ni.rect.x, ni.rect.y - 20, ni.rect.width, 18)
        self.draw_text(label, label_rect.x, label_rect.centery, settings.TEXT_GRAY, self.font_sm, shadow=False)
        self.draw_button("−", ni.minus_rect, hover=getattr(ni, "_minus_hover_amount", 0.0))
        self.draw_button("+", ni.plus_rect, hover=getattr(ni, "_plus_hover_amount", 0.0))
        val_w = ni.rect.width - 80
        val_rect = pygame.Rect(ni.minus_rect.right + 4, ni.rect.y, val_w, 36)
        pygame.draw.rect(self.screen, settings.BG_INPUT, val_rect, border_radius=8)
        pygame.draw.rect(self.screen, (60, 55, 80), val_rect, 1, border_radius=8)
        self.draw_text(str(ni.value), val_rect.centerx, val_rect.centery, settings.TEXT_GOLD, self.font_lg, center=True, shadow=False)

    def draw_stat_box(self, rect, label, value, color, icon_char=""):
        pygame.draw.rect(self.screen, settings.BG_PANEL, rect, border_radius=10)
        pygame.draw.rect(self.screen, (*color, ), rect, 2, border_radius=10)
        inner = rect.inflate(-8, -6)
        self.draw_text(label, inner.centerx, inner.y + 12, settings.TEXT_GRAY, self.font_sm, center=True, shadow=False)
        val = self._fit_text(f"{icon_char}{value}".strip(), self.font_lg, inner.width - 4)
        self.draw_text(val, inner.centerx, inner.y + 40, color, self.font_lg, center=True, shadow=False)

    def draw_card(self, card, x, y, selected=False, playable=True, hover=0.0, scale=1.0):
        h = hover_val(hover)
        sel_amt = 1.0 if selected else 0.0
        lift = int(20 * sel_amt + 14 * h * (1.0 - sel_amt * 0.4))
        scale_boost = 1.0 + 0.07 * h + 0.04 * sel_amt
        actual_scale = scale * scale_boost
        w = int(settings.CARD_WIDTH * actual_scale)
        h_px = int(settings.CARD_HEIGHT * actual_scale)
        cx = x + int(settings.CARD_WIDTH * scale) // 2
        draw_x = cx - w // 2
        rect = pygame.Rect(draw_x, y - lift, w, h_px)
        pad = max(6, int(8 * actual_scale))

        shadow = rect.copy()
        shadow.y += 6 + int(5 * h)
        pygame.draw.rect(self.screen, (0, 0, 0), shadow, border_radius=12)

        if not playable:
            bg = (28, 26, 38)
        elif selected:
            bg = settings.BG_CARD_SELECTED
        else:
            bg = lerp_color(settings.BG_CARD, settings.BG_CARD_HOVER, h)
        pygame.draw.rect(self.screen, bg, rect, border_radius=12)

        header_h = int(32 * actual_scale)
        header = pygame.Rect(rect.x, rect.y, rect.width, header_h)
        pygame.draw.rect(self.screen, card.color, header, border_top_left_radius=12, border_top_right_radius=12)

        kind_label = loc.CARD_KIND_LABELS.get(getattr(card, 'kind', ''), '')
        type_label = loc.CARD_TYPE_LABELS.get(card.type, card.type)
        label = self._fit_text(kind_label or type_label, self.font_sm, rect.width - pad * 2 - 20)
        self.draw_text(label, rect.x + pad, rect.y + header_h // 2, settings.TEXT_WHITE, self.font_sm, shadow=False)

        rarity_r = int(7 * actual_scale)
        rarity_cx = rect.right - pad - rarity_r
        rarity_cy = rect.y + header_h // 2
        pygame.draw.circle(self.screen, card.rarity_color, (rarity_cx, rarity_cy), rarity_r)
        pygame.draw.circle(self.screen, (255, 255, 255, 80), (rarity_cx, rarity_cy), rarity_r, 1)

        cost_r = int(16 * actual_scale)
        cost_cx = rect.x + pad + cost_r
        cost_cy = rect.y + header_h + pad + cost_r
        pygame.draw.circle(self.screen, settings.ENERGY_COLOR if playable else settings.TEXT_GRAY, (cost_cx, cost_cy), cost_r)
        pygame.draw.circle(self.screen, (200, 160, 30), (cost_cx, cost_cy), cost_r, 2)
        self.draw_text(str(card.cost), cost_cx, cost_cy, (20, 15, 5), self.font_md, center=True, shadow=False)

        name_y = rect.y + header_h + pad + cost_r * 2 + 6
        name = self._fit_text(card.name, self.font_card_name, rect.width - pad * 2)
        name_surf = self.font_card_name.render(name, True, settings.TEXT_WHITE)
        name_rect = name_surf.get_rect(centerx=rect.centerx, top=name_y)
        self.screen.blit(name_surf, name_rect)

        stats_y = name_rect.bottom + 6
        stat_x = rect.x + pad + 20
        if card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE) and card.value > 0:
            atk_c = (stat_x, stats_y + 18)
            pygame.draw.circle(self.screen, (180, 50, 50), atk_c, 17)
            pygame.draw.circle(self.screen, (120, 30, 30), atk_c, 17, 2)
            self.draw_text(str(card.value), atk_c[0], atk_c[1], settings.TEXT_WHITE, self.font_card_stat, center=True, shadow=False)
            stat_x += 44
        elif card.type == settings.CARD_BLOCK and card.value > 0:
            blk_c = (stat_x, stats_y + 18)
            pygame.draw.circle(self.screen, (50, 100, 180), blk_c, 17)
            pygame.draw.circle(self.screen, (30, 70, 130), blk_c, 17, 2)
            self.draw_text(str(card.value), blk_c[0], blk_c[1], settings.TEXT_WHITE, self.font_card_stat, center=True, shadow=False)
            stat_x += 44

        if getattr(card, 'block', 0) > 0 and card.type != settings.CARD_BLOCK:
            blk_c = (stat_x, stats_y + 18)
            pygame.draw.circle(self.screen, (50, 100, 180), blk_c, 17)
            pygame.draw.circle(self.screen, (30, 70, 130), blk_c, 17, 2)
            self.draw_text(str(card.block), blk_c[0], blk_c[1], settings.TEXT_WHITE, self.font_card_stat, center=True, shadow=False)

        if card.type == settings.CARD_CREATURE and getattr(card, 'health', 0) > 0:
            hp_c = (rect.right - pad - 22, stats_y + 18)
            pygame.draw.circle(self.screen, (50, 160, 80), hp_c, 17)
            pygame.draw.circle(self.screen, (30, 110, 55), hp_c, 17, 2)
            self.draw_text(str(card.health), hp_c[0], hp_c[1], settings.TEXT_WHITE, self.font_card_stat, center=True, shadow=False)

        if getattr(card, 'draw', 0) > 0:
            draw_c = (rect.right - pad - 22, stats_y + 18)
            if card.type == settings.CARD_CREATURE:
                draw_c = (rect.right - pad - 22, stats_y + 44)
            pygame.draw.circle(self.screen, (55, 140, 100), draw_c, 12)
            self.draw_text(f"+{card.draw}", draw_c[0], draw_c[1], settings.TEXT_WHITE, self.font_sm, center=True, shadow=False)

        desc_top = stats_y + 46
        desc_area = pygame.Rect(rect.x + pad, desc_top, rect.width - pad * 2, rect.bottom - desc_top - pad)
        pygame.draw.rect(self.screen, (18, 16, 30), desc_area, border_radius=6)
        pygame.draw.rect(self.screen, (45, 40, 65), desc_area, 1, border_radius=6)

        if card.description:
            desc_lines = self._wrap_text(card.description, self.font_card_flavor, desc_area.width - 10)
            line_h = 14
            max_lines = max(1, desc_area.height // line_h)
            for i, line in enumerate(desc_lines[:max_lines]):
                line = self._fit_text(line, self.font_card_flavor, desc_area.width - 10)
                flavor_surf = self.font_card_flavor.render(line, True, (180, 175, 200))
                self.screen.blit(flavor_surf, (desc_area.x + 5, desc_area.y + 5 + i * line_h))
        else:
            self.draw_text("...", desc_area.centerx, desc_area.centery, settings.TEXT_GRAY, self.font_card_desc, center=True, shadow=False)

        if selected:
            border_c = settings.BORDER_GOLD
        elif playable:
            border_c = lerp_color((100, 90, 130), settings.BORDER_GOLD, h)
        else:
            border_c = (45, 42, 55)
        pygame.draw.rect(self.screen, border_c, rect, 2, border_radius=12)
        hit_w = int(settings.CARD_WIDTH * scale)
        hit_h = int(settings.CARD_HEIGHT * scale)
        return pygame.Rect(x, y, hit_w, hit_h)

    def _wrap_text(self, text, font, max_width):
        words = text.split()
        lines, current = [], ""
        for word in words:
            test = f"{current} {word}".strip()
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def compute_hand_layout(self, card_count: int):
        """Центрированная раскладка руки с перекрытием при нехватке места."""
        if card_count <= 0:
            return 0, settings.CARD_SPACING
        card_w = settings.CARD_WIDTH
        margin = 24
        max_w = settings.SCREEN_WIDTH - margin * 2
        spacing = settings.CARD_SPACING
        total = card_count * card_w + (card_count - 1) * spacing
        if total > max_w and card_count > 1:
            spacing = max(settings.CARD_OVERLAP_MIN, (max_w - card_count * card_w) // (card_count - 1))
            total = card_count * card_w + (card_count - 1) * spacing
        start_x = (settings.SCREEN_WIDTH - total) // 2
        return start_x, spacing

    def clear_card_tooltip(self):
        self._tooltip_card = None
        self._tooltip_anchor = None
        self._tooltip_energy = None

    def queue_card_tooltip(self, card, anchor: pygame.Rect, hover: float, player_energy=None):
        if hover_val(hover) > 0.45:
            self._tooltip_card = card
            self._tooltip_anchor = anchor
            self._tooltip_energy = player_energy

    def draw_card_tooltip(self):
        """Отрисовка всплывающей подсказки (вызывать последней)."""
        if not self._tooltip_card or not self._tooltip_anchor:
            return
        card = self._tooltip_card
        anchor = self._tooltip_anchor
        lines = card.get_tooltip_lines(self._tooltip_energy)
        pad_x, pad_y = 14, 10
        line_h = 18
        max_w = 0
        for line in lines:
            max_w = max(max_w, self.font_sm.size(line)[0])
        tip_w = min(380, max_w + pad_x * 2)
        tip_h = len(lines) * line_h + pad_y * 2

        tip_x = anchor.centerx - tip_w // 2
        tip_y = anchor.y - tip_h - 12
        if tip_y < 8:
            tip_y = anchor.bottom + 12
        tip_x = max(8, min(tip_x, settings.SCREEN_WIDTH - tip_w - 8))
        if tip_y + tip_h > settings.SCREEN_HEIGHT - 8:
            tip_y = max(8, anchor.y - tip_h - 12)

        tip = pygame.Rect(tip_x, tip_y, tip_w, tip_h)
        shadow = tip.copy()
        shadow.y += 4
        pygame.draw.rect(self.screen, (0, 0, 0), shadow, border_radius=10)
        self.draw_panel(tip, alpha=245)
        pygame.draw.rect(self.screen, card.rarity_color, tip, 2, border_radius=10)

        title_done = False
        for i, line in enumerate(lines):
            if line == "—":
                y = tip.y + pad_y + i * line_h + line_h // 2
                pygame.draw.line(self.screen, (60, 55, 80), (tip.x + 10, y), (tip.right - 10, y), 1)
                continue
            color = settings.TEXT_WHITE
            font = self.font_sm
            if i == 0:
                color = settings.TEXT_GOLD
                font = self.font_md
                title_done = True
            elif title_done and line.startswith("«"):
                color = (190, 185, 210)
                font = self.font_card_flavor
            elif line.startswith("⚠"):
                color = settings.TEXT_RED
            elif line.startswith("•"):
                color = settings.TEXT_GRAY
            self.draw_text(line, tip.x + pad_x, tip.y + pad_y + i * line_h, color, font, shadow=False)

    def draw_enemy(self, enemy, x, y, selected=False, index=0, targetable=False, hover=0.0):
        h = hover_val(hover)
        sel_amt = 1.0 if selected else 0.0
        tar_amt = 0.5 if targetable else 0.0
        highlight = max(h, sel_amt, tar_amt)
        lift = int(12 * highlight)
        w, eh = 150, 175
        rect = pygame.Rect(x, y - lift, w, eh)

        shadow = rect.copy()
        shadow.y += 4 + int(3 * h)
        pygame.draw.rect(self.screen, (0, 0, 0), shadow, border_radius=14)

        if selected:
            bg = lerp_color((55, 48, 82), (70, 55, 100), max(h, sel_amt))
            border = settings.BORDER_GOLD
        elif targetable:
            bg = lerp_color((45, 38, 65), (55, 48, 82), highlight)
            border = lerp_color((80, 70, 110), (160, 130, 60), highlight)
        else:
            bg = lerp_color((45, 38, 65), (58, 50, 88), h)
            border = lerp_color((80, 70, 110), settings.BORDER_GOLD, h)
        pygame.draw.rect(self.screen, bg, rect, border_radius=14)
        pygame.draw.rect(self.screen, border, rect, 2, border_radius=14)
        if h > 0.05:
            glow = rect.inflate(int(6 * h), int(6 * h))
            glow_surf = pygame.Surface(glow.size, pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (*settings.ACCENT_GLOW, int(45 * h)), glow_surf.get_rect(), 1, border_radius=16)
            self.screen.blit(glow_surf, glow.topleft)

        name = self._fit_text(enemy.name, self.font_md, w - 16)
        self.draw_text(name, rect.centerx, rect.y + 18, settings.TEXT_WHITE, self.font_md, center=True, shadow=False)

        bar_w = w - 24
        bar_rect = pygame.Rect(rect.x + 12, rect.y + 44, bar_w, 16)
        pygame.draw.rect(self.screen, (25, 22, 35), bar_rect, border_radius=5)
        hp_pct = enemy.hp / max(enemy.max_hp, 1)
        hp_fill = pygame.Rect(bar_rect.x, bar_rect.y, int(bar_w * hp_pct), 16)
        pygame.draw.rect(self.screen, settings.HP_COLOR, hp_fill, border_radius=5)
        self.draw_text(f"{enemy.hp}/{enemy.max_hp}", rect.centerx, bar_rect.centery, settings.TEXT_WHITE, self.font_sm, center=True, shadow=False)

        if enemy.block > 0:
            self.draw_text(f"{loc.HUD_BLOCK}: {enemy.block}", rect.centerx, rect.y + 68, settings.BLOCK_COLOR, self.font_sm, center=True)

        intent_color = INTENT_COLORS.get(enemy.current_intent, (100, 100, 100))
        intent_label = loc.INTENT_LABELS.get(enemy.current_intent, "???")
        intent_rect = pygame.Rect(rect.x + 12, rect.y + 88, w - 24, 34)
        pygame.draw.rect(self.screen, intent_color, intent_rect, border_radius=8)
        itxt = intent_label
        if enemy.intent_value > 0:
            itxt += f" {enemy.intent_value}"
        self.draw_text(itxt, intent_rect.centerx, intent_rect.centery, settings.TEXT_WHITE, self.font_sm, center=True, shadow=False)

        sy = rect.y + 130
        if enemy.vulnerable > 0:
            self.draw_text(f"{loc.HUD_VULN} {enemy.vulnerable}", rect.x + 10, sy, settings.TEXT_RED, self.font_sm, shadow=False)
        if enemy.weak > 0:
            self.draw_text(f"{loc.HUD_WEAK} {enemy.weak}", rect.x + 10, sy + 16, settings.TEXT_BLUE, self.font_sm, shadow=False)
        if enemy.strength > 0:
            self.draw_text(f"{loc.HUD_STR} {enemy.strength}", rect.x + 75, sy, settings.TEXT_GOLD, self.font_sm, shadow=False)
        return pygame.Rect(x, y, w, eh)

    def draw_player_hud(self, player, x=None, y=None):
        """Отдельные блоки: здоровье, броня, энергия, золото."""
        if x is None:
            x = 16
        if y is None:
            y = settings.SCREEN_HEIGHT - settings.HUD_STAT_H - 16
        sw = settings.HUD_STAT_W
        sh = settings.HUD_STAT_H
        gap = settings.HUD_STAT_GAP
        stats = [
            (loc.HUD_HP, f"{player.hp}/{player.max_hp}", settings.HP_COLOR),
            (loc.HUD_BLOCK, str(player.block), settings.BLOCK_COLOR),
            (loc.HUD_ENERGY, f"{player.energy}/{player.max_energy}", settings.ENERGY_COLOR),
            (loc.HUD_GOLD, str(player.gold), settings.TEXT_GOLD),
        ]
        for i, (label, value, color) in enumerate(stats):
            rect = pygame.Rect(x + i * (sw + gap), y, sw, sh)
            self.draw_stat_box(rect, label, value, color)
        if player.strength > 0:
            extra = pygame.Rect(x + 4 * (sw + gap), y, sw, sh)
            self.draw_stat_box(extra, loc.HUD_STR, str(player.strength), settings.TEXT_GOLD)

    def draw_relics_bar(self, relics, y=10, mouse_pos=None):
        """Горизонтальная полоса реликвий с полными названиями."""
        if not relics:
            return
        self.draw_text("Реликвии:", 16, y, settings.TEXT_GRAY, self.font_sm, shadow=False)
        x, ry = 16, y + 22
        for i, relic in enumerate(relics):
            key = f"relic_{id(relic)}"
            h = self.hover.get(key) if self.hover else 0.0
            name = self._fit_text(relic.name, self.font_sm, 160)
            tw = self.font_sm.size(name)[0]
            w = max(tw + 20, 90)
            lift = int(4 * h)
            rect = pygame.Rect(x, ry - lift, w, 34)
            bg = lerp_color(settings.BG_PANEL, settings.BG_PANEL_LIGHT, h)
            pygame.draw.rect(self.screen, bg, rect, border_radius=8)
            border = lerp_color(settings.BORDER_GOLD, settings.ACCENT_GLOW, h)
            pygame.draw.rect(self.screen, border, rect, 2, border_radius=8)
            self.draw_text(name, rect.centerx, rect.centery, settings.TEXT_GOLD, self.font_sm, center=True, shadow=False)
            relic._bar_rect = pygame.Rect(x, ry, w, 34)
            if h > 0.5 and relic.description:
                tip_w = min(320, self.font_sm.size(relic.description)[0] + 24)
                tip = pygame.Rect(rect.x, rect.bottom + 6, tip_w, 36)
                if tip.right > settings.SCREEN_WIDTH - 8:
                    tip.x = settings.SCREEN_WIDTH - tip.width - 8
                self.draw_panel(tip, alpha=240)
                self.draw_text(
                    self._fit_text(relic.description, self.font_sm, tip.width - 16),
                    tip.x + 8, tip.centery, settings.TEXT_WHITE, self.font_sm, shadow=False,
                )
            x += w + 8

    def draw_combat_log(self, log, x, y, w=340, h=150):
        panel = pygame.Rect(x, y, w, h)
        self.draw_panel(panel)
        self.draw_text("Журнал боя", panel.x + 10, panel.y + 8, settings.TEXT_GRAY, self.font_sm, shadow=False)
        line_h = 17
        max_lines = (h - 32) // line_h
        for i, msg in enumerate(log[-max_lines:]):
            line = self._fit_text(msg, self.font_sm, w - 20)
            self.draw_text(line, panel.x + 10, panel.y + 28 + i * line_h, settings.TEXT_GRAY, self.font_sm, shadow=False)

    def draw_map(self, game_map, player, mouse_pos=None):
        self.draw_gradient_bg()
        self.draw_relics_bar(player.relics, mouse_pos=mouse_pos)
        floor, total = game_map.get_floor_progress()
        self.draw_text(f"{loc.MAP_ACT} {game_map.act} — {loc.MAP_FLOOR} {floor}/{total}",
                       settings.SCREEN_WIDTH // 2, 35, settings.TEXT_GOLD, self.font_lg, center=True)
        self.draw_player_hud(player)

        node_w, node_h = 64, 64
        floor_spacing = (settings.SCREEN_WIDTH - 120) // max(len(game_map.floors) - 1, 1)
        start_x = 90
        base_y = 130
        node_positions = {}

        for fi, floor in enumerate(game_map.floors):
            for node in floor:
                nx = start_x + fi * floor_spacing
                ny = base_y + node.row * 85
                node_positions[id(node)] = (nx, ny)

        for floor in game_map.floors:
            for node in floor:
                for conn in node.connections:
                    if id(node) in node_positions and id(conn) in node_positions:
                        x1, y1 = node_positions[id(node)]
                        x2, y2 = node_positions[id(conn)]
                        c1 = (x1 + node_w // 2, y1 + node_h // 2)
                        c2 = (x2 + node_w // 2, y2 + node_h // 2)
                        col = (50, 45, 75) if not node.visited else (90, 80, 130)
                        pygame.draw.line(self.screen, col, c1, c2, 3)

        for floor in game_map.floors:
            for node in floor:
                nx, ny = node_positions[id(node)]
                key = f"map_{id(node)}"
                h = self.hover.get(key) if self.hover else 0.0
                lift = int(8 * h) if node.available and not node.visited else 0
                rect = pygame.Rect(nx, ny - lift, node_w, node_h)
                if node.visited:
                    color = tuple(min(c + 50, 255) for c in node.color)
                elif node.available:
                    color = lerp_color(
                        node.color,
                        tuple(min(255, c + 50) for c in node.color),
                        h,
                    )
                else:
                    color = tuple(c // 2 for c in node.color)

                shadow = rect.copy()
                shadow.y += 3
                pygame.draw.rect(self.screen, (0, 0, 0), shadow, border_radius=32)
                pygame.draw.rect(self.screen, color, rect, border_radius=32)

                if node.available and not node.visited:
                    pulse = abs(math.sin(pygame.time.get_ticks() / 450)) * 0.4 + 0.6
                    glow = rect.inflate(int(8 + 6 * h), int(8 + 6 * h))
                    gc = tuple(int(c * pulse) for c in settings.ACCENT_GLOW)
                    pygame.draw.rect(self.screen, gc, glow, 2, border_radius=36)
                    if h > 0.05:
                        hg = rect.inflate(int(12 * h), int(12 * h))
                        hg_surf = pygame.Surface(hg.size, pygame.SRCALPHA)
                        pygame.draw.rect(hg_surf, (*settings.BORDER_GOLD, int(60 * h)), hg_surf.get_rect(), 2, border_radius=38)
                        self.screen.blit(hg_surf, hg.topleft)

                if game_map.current_node == node:
                    pygame.draw.rect(self.screen, settings.BORDER_GOLD, rect.inflate(4, 4), 3, border_radius=36)

                label = loc.NODE_LABELS.get(node.type, "?")[:5]
                self.draw_text(label, rect.centerx, rect.centery, settings.TEXT_WHITE, self.font_sm, center=True, shadow=False)
                node._screen_rect = pygame.Rect(nx, ny, node_w, node_h)

    def draw_menu(self, buttons, stats=None):
        self.draw_gradient_bg()
        t = pygame.time.get_ticks() / 1000
        title_y = 110

        # Пульсирующее свечение за заголовком
        pulse = 0.55 + 0.45 * math.sin(t * 1.8)
        glow_r = int(220 + 30 * pulse)
        cx = settings.SCREEN_WIDTH // 2
        glow_surf = pygame.Surface((glow_r * 2, glow_r), pygame.SRCALPHA)
        for r in range(glow_r, 0, -6):
            alpha = int(18 * pulse * (r / glow_r) ** 2)
            pygame.draw.ellipse(glow_surf, (*settings.ACCENT_GLOW, alpha), glow_surf.get_rect().inflate(-(glow_r - r) * 2, -(glow_r - r)))
        self.screen.blit(glow_surf, (cx - glow_r, title_y - glow_r // 2 + 10))

        # Заголовок с лёгким покачиванием
        title_offset = int(3 * math.sin(t * 2.2))
        title_color = lerp_color(settings.TEXT_GOLD, settings.ACCENT_GLOW, pulse * 0.4)
        self.draw_text(loc.MENU_TITLE, cx, title_y + title_offset, title_color, self.font_title, center=True)

        # Подзаголовок
        self.draw_text(loc.MENU_SUBTITLE, cx, title_y + 58, settings.TEXT_GRAY, self.font_md, center=True)

        # Тэглайн с мерцанием
        tag_alpha = int(140 + 80 * math.sin(t * 3.5))
        tag_surf = self.font_sm.render(loc.MENU_TAGLINE, True, settings.ACCENT_GLOW)
        tag_surf.set_alpha(tag_alpha)
        tag_rect = tag_surf.get_rect(center=(cx, title_y + 92))
        self.screen.blit(tag_surf, tag_rect)

        deco_y = title_y + 118
        line_w = int(120 + 20 * pulse)
        pygame.draw.line(self.screen, settings.ACCENT, (cx - line_w, deco_y), (cx - 24, deco_y), 2)
        pygame.draw.circle(self.screen, settings.ACCENT_GLOW, (cx, deco_y), int(5 + 2 * pulse))
        pygame.draw.line(self.screen, settings.ACCENT, (cx + 24, deco_y), (cx + line_w, deco_y), 2)

        btn_start_y = 270
        for i, btn in enumerate(buttons):
            btn["rect"].y = btn_start_y + i * 62
            btn["rect"].centerx = cx
            accent = btn.get("action") in ("new_run",)
            ha = btn.get("hover_amount", 0.0)
            self.draw_button(btn["text"], btn["rect"], hover=ha, accent=accent)

        if stats:
            y = 520
            panel = pygame.Rect(cx - 200, y - 16, 400, 32 + len(stats) * 24 + 16)
            self.draw_panel(panel, alpha=180)
            self.draw_text(loc.MENU_PROGRESS, cx, y, settings.TEXT_GOLD, self.font_md, center=True)
            for i, line in enumerate(stats):
                self.draw_text(line, cx, y + 32 + i * 24, settings.TEXT_WHITE, self.font_sm, center=True)

    def draw_reward_screen(self, cards, gold=0):
        self.draw_gradient_bg()
        self.clear_card_tooltip()
        self.draw_text(loc.REWARD_VICTORY, settings.SCREEN_WIDTH // 2, 50, settings.TEXT_GOLD, self.font_xl, center=True)
        self.draw_text(f"+{gold} {loc.REWARD_GOLD}", settings.SCREEN_WIDTH // 2, 100, settings.TEXT_GOLD, self.font_lg, center=True)
        self.draw_text(loc.REWARD_CHOOSE, settings.SCREEN_WIDTH // 2, 150, settings.TEXT_WHITE, self.font_md, center=True)
        total_w = len(cards) * (settings.CARD_WIDTH + 40)
        start_x = (settings.SCREEN_WIDTH - total_w) // 2
        for i, card in enumerate(cards):
            ha = getattr(card, "_hover_amount", 0.0)
            rect = self.draw_card(card, start_x + i * (settings.CARD_WIDTH + 40), 200, hover=ha, scale=1.12)
            card._screen_rect = rect
            self.queue_card_tooltip(card, rect, ha)
        skip_rect = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, 510, 180, 44)
        skip_h = getattr(self, "_skip_hover_amount", 0.0)
        self.draw_button(loc.REWARD_SKIP, skip_rect, hover=skip_h)
        self.draw_card_tooltip()

    def draw_shop(self, player, shop_cards, shop_relics, deck_cards):
        self.draw_gradient_bg()
        self.clear_card_tooltip()
        self.draw_text(loc.SHOP_TITLE, settings.SCREEN_WIDTH // 2, 28, settings.TEXT_GOLD, self.font_xl, center=True)

        gold_panel = pygame.Rect(settings.SCREEN_WIDTH - 200, 24, 180, 44)
        self.draw_panel(gold_panel, alpha=200)
        self.draw_text(f"{loc.HUD_GOLD}: {player.gold}", gold_panel.centerx, gold_panel.centery, settings.TEXT_GOLD, self.font_lg, center=True)

        self.draw_text(loc.SHOP_CARDS, 30, 82, settings.TEXT_WHITE, self.font_md)
        cards_total = len(shop_cards) * (settings.CARD_WIDTH + 18)
        cards_start = max(30, (settings.SCREEN_WIDTH - cards_total) // 2)
        for i, card in enumerate(shop_cards):
            ha = getattr(card, "_hover_amount", 0.0)
            rect = self.draw_card(card, cards_start + i * (settings.CARD_WIDTH + 18), 110, hover=ha, scale=0.98)
            card._screen_rect = rect
            self.queue_card_tooltip(card, rect, ha)
            price_rect = pygame.Rect(rect.centerx - 35, rect.bottom + 6, 70, 22)
            pygame.draw.rect(self.screen, settings.BG_PANEL, price_rect, border_radius=6)
            self.draw_text("50 з.", price_rect.centerx, price_rect.centery, settings.TEXT_GOLD, self.font_sm, center=True, shadow=False)

        self.draw_text(loc.SHOP_RELICS, 30, 330, settings.TEXT_WHITE, self.font_md)
        relics_total = len(shop_relics) * 230
        relics_start = max(30, (settings.SCREEN_WIDTH - relics_total) // 2)
        for i, relic in enumerate(shop_relics):
            rect = pygame.Rect(relics_start + i * 230, 360, 210, 85)
            ha = getattr(relic, "_hover_amount", 0.0)
            self.draw_button(relic.name, rect, hover=ha)
            self.draw_text(self._fit_text(relic.description, self.font_sm, rect.width - 16),
                           rect.x + 8, rect.y + 48, settings.TEXT_GRAY, self.font_sm, shadow=False)
            relic._screen_rect = rect

        self.draw_text(loc.SHOP_REMOVE, 30, 468, settings.TEXT_WHITE, self.font_md)
        remove_cards = deck_cards[:8]
        remove_total = len(remove_cards) * 108
        remove_start = max(30, (settings.SCREEN_WIDTH - remove_total) // 2)
        for i, card in enumerate(remove_cards):
            rect = pygame.Rect(remove_start + i * 108, 498, 98, 34)
            ha = getattr(card, "_hover_amount", 0.0)
            self.draw_button(self._fit_text(card.name, self.font_sm, 90), rect, hover=ha)
            card._screen_rect = rect
            self.queue_card_tooltip(card, rect, ha)

        leave_rect = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, settings.SCREEN_HEIGHT - 62, 180, 44)
        leave_h = getattr(self, "_leave_hover_amount", 0.0)
        self.draw_button(loc.SHOP_LEAVE, leave_rect, hover=leave_h)
        self._leave_rect = leave_rect
        self.draw_card_tooltip()

    def draw_rest_screen(self, player):
        self.draw_gradient_bg()
        self.draw_text(loc.REST_TITLE, settings.SCREEN_WIDTH // 2, 75, settings.TEXT_GOLD, self.font_xl, center=True)
        self.draw_text(f"{loc.HUD_HP}: {player.hp}/{player.max_hp}", settings.SCREEN_WIDTH // 2, 135, settings.HP_COLOR, self.font_lg, center=True)
        heal_rect = pygame.Rect(settings.SCREEN_WIDTH // 2 - 230, 240, 210, 65)
        smith_rect = pygame.Rect(settings.SCREEN_WIDTH // 2 + 20, 240, 210, 65)
        heal_h = getattr(self, "_heal_hover_amount", 0.0)
        smith_h = getattr(self, "_smith_hover_amount", 0.0)
        self.draw_button(f"{loc.REST_HEAL} (+{player.max_hp // 4})", heal_rect, hover=heal_h, accent=True)
        self.draw_button(loc.REST_SMITH, smith_rect, hover=smith_h)
        self._heal_rect = heal_rect
        self._smith_rect = smith_rect

    def draw_event_screen(self, message):
        self.draw_gradient_bg()
        self.draw_text(loc.EVENT_TITLE, settings.SCREEN_WIDTH // 2, 90, settings.TEXT_GOLD, self.font_xl, center=True)
        panel = pygame.Rect(settings.SCREEN_WIDTH // 2 - 350, 180, 700, 120)
        self.draw_panel(panel)
        self.draw_text(message, settings.SCREEN_WIDTH // 2, 240, settings.TEXT_WHITE, self.font_lg, center=True)
        cont_rect = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, 400, 180, 44)
        cont_h = getattr(self, "_cont_hover_amount", 0.0)
        self.draw_button(loc.EVENT_CONTINUE, cont_rect, hover=cont_h, accent=True)
        self._cont_rect = cont_rect

    def draw_treasure_screen(self, relics):
        self.draw_gradient_bg()
        self.draw_text(loc.TREASURE_TITLE, settings.SCREEN_WIDTH // 2, 75, settings.TEXT_GOLD, self.font_xl, center=True)
        self.draw_text(loc.TREASURE_CHOOSE, settings.SCREEN_WIDTH // 2, 130, settings.TEXT_WHITE, self.font_md, center=True)
        total_w = len(relics) * 270
        start_x = (settings.SCREEN_WIDTH - total_w) // 2
        for i, relic in enumerate(relics):
            rect = pygame.Rect(start_x + i * 270, 210, 250, 130)
            ha = getattr(relic, "_hover_amount", 0.0)
            self.draw_button(relic.name, rect, hover=ha, accent=True)
            self.draw_text(relic.description, rect.x + 12, rect.y + 55, settings.TEXT_GRAY, self.font_sm, shadow=False)
            relic._screen_rect = rect

    def draw_game_over(self, won=False, stats=None):
        self.draw_gradient_bg()
        t = pygame.time.get_ticks() / 1000
        cx = settings.SCREEN_WIDTH // 2

        if won:
            pulse = 0.5 + 0.5 * math.sin(t * 2.5)
            glow_r = int(180 + 40 * pulse)
            glow_surf = pygame.Surface((glow_r * 2, glow_r), pygame.SRCALPHA)
            for r in range(glow_r, 0, -8):
                alpha = int(25 * pulse * (r / glow_r) ** 2)
                pygame.draw.ellipse(glow_surf, (*settings.TEXT_GOLD, alpha), glow_surf.get_rect().inflate(-(glow_r - r) * 2, -(glow_r - r)))
            self.screen.blit(glow_surf, (cx - glow_r, 150))

            title_y = 190 + int(4 * math.sin(t * 2))
            self.draw_text(loc.GAME_OVER_VICTORY, cx, title_y, settings.TEXT_GOLD, self.font_xl, center=True)
            self.draw_text(loc.GAME_OVER_VICTORY_DESC, cx, 255, settings.TEXT_WHITE, self.font_lg, center=True)
        else:
            self.draw_text(loc.GAME_OVER_DEFEAT, cx, 190, settings.TEXT_RED, self.font_xl, center=True)
            fade = int(160 + 40 * math.sin(t * 1.5))
            desc_surf = self.font_lg.render(loc.GAME_OVER_DEFEAT_DESC, True, settings.TEXT_GRAY)
            desc_surf.set_alpha(fade)
            dr = desc_surf.get_rect(center=(cx, 255))
            self.screen.blit(desc_surf, dr)

        if stats:
            panel = pygame.Rect(cx - 220, 300, 440, 28 + len(stats) * 28 + 20)
            self.draw_panel(panel, alpha=200, border=True)
            for i, line in enumerate(stats):
                col = settings.TEXT_GOLD if won and i == 0 else settings.TEXT_WHITE
                self.draw_text(line, cx, 320 + i * 28, col, self.font_md, center=True)

        menu_rect = pygame.Rect(cx - 110, 490, 220, 50)
        menu_h = getattr(self, "_menu_hover_amount", 0.0)
        self.draw_button(loc.GAME_OVER_MENU, menu_rect, hover=menu_h, accent=True)
        self._menu_rect = menu_rect

    def draw_card_editor_list(self, editor, mouse_pos):
        self.draw_gradient_bg()
        self.clear_card_tooltip()
        self.draw_text(loc.EDITOR_TITLE, settings.SCREEN_WIDTH // 2, 30, settings.TEXT_GOLD, self.font_xl, center=True)

        filter_custom = pygame.Rect(30, 70, 140, 36)
        filter_all = pygame.Rect(180, 70, 160, 36)
        self.draw_button(loc.EDITOR_CUSTOM, filter_custom, editor.catalog_filter == "custom", accent=editor.catalog_filter == "custom")
        self.draw_button(loc.EDITOR_BUILTIN, filter_all, editor.catalog_filter == "all", accent=editor.catalog_filter == "all")
        self._editor_filter_custom = filter_custom
        self._editor_filter_all = filter_all

        panel = pygame.Rect(30, 120, 380, settings.SCREEN_HEIGHT - 150)
        self.draw_panel(panel)
        self.draw_text(loc.EDITOR_CATALOG, panel.x + 15, panel.y + 10, settings.TEXT_GOLD, self.font_md, shadow=False)

        if not editor.cards:
            self.draw_text(loc.EDITOR_EMPTY, panel.centerx, panel.centery, settings.TEXT_GRAY, self.font_md, center=True)
        else:
            for i, card in enumerate(editor.cards):
                item_rect = pygame.Rect(panel.x + 10, panel.y + 45 + i * 48, panel.width - 20, 42)
                sel = editor.selected_index == i
                ha = getattr(card, "_hover_amount", 0.0)
                lift = int(3 * ha)
                draw_rect = item_rect.copy()
                draw_rect.y -= lift
                if sel:
                    bg = settings.BG_CARD_SELECTED
                else:
                    bg = lerp_color(settings.BG_CARD, settings.BG_CARD_HOVER, ha)
                pygame.draw.rect(self.screen, bg, draw_rect, border_radius=8)
                if ha > 0.05 and not sel:
                    pygame.draw.rect(self.screen, lerp_color((80, 70, 110), settings.BORDER_GOLD, ha),
                                     draw_rect, 2, border_radius=8)
                tag = " ★" if card.get("custom") else ""
                name = self._fit_text(f"{card.get('name', '?')}{tag}", self.font_md, item_rect.width - 50)
                self.draw_text(name, draw_rect.x + 10, draw_rect.centery, settings.TEXT_WHITE, self.font_md, center=False, shadow=False)
                cost_txt = f"{card.get('cost', 0)}⚡"
                self.draw_text(cost_txt, draw_rect.right - 36, draw_rect.centery, settings.ENERGY_COLOR, self.font_sm, shadow=False)
                card._list_rect = item_rect

        new_rect = pygame.Rect(430, 120, 200, 44)
        back_rect = pygame.Rect(settings.SCREEN_WIDTH - 170, 70, 140, 36)
        self.draw_button(loc.EDITOR_NEW, new_rect, hover=getattr(self, "_editor_new_hover", 0.0), accent=True)
        self.draw_button(loc.EDITOR_BACK, back_rect, hover=getattr(self, "_editor_back_hover", 0.0))
        self._editor_new_rect = new_rect
        self._editor_back_rect = back_rect

        preview_x = 430
        if editor.selected_index is not None and 0 <= editor.selected_index < len(editor.cards):
            c = editor.cards[editor.selected_index]
            from classes.card import create_card
            preview = create_card(c)
            preview_rect = self.draw_card(preview, preview_x, 190, scale=1.05)
            preview._screen_rect = preview_rect
            ha = getattr(preview, "_hover_amount", 0.0)
            if ha > 0.45:
                self.queue_card_tooltip(preview, preview_rect, ha)
            if c.get("custom"):
                edit_rect = pygame.Rect(preview_x, 190 + int(settings.CARD_HEIGHT * 1.05) + 20, 160, 40)
                del_rect = pygame.Rect(preview_x + 170, edit_rect.y, 160, 40)
                self.draw_button("Редактировать", edit_rect, hover=getattr(self, "_editor_edit_hover", 0.0), accent=True)
                self.draw_button(loc.EDITOR_DELETE, del_rect, hover=getattr(self, "_editor_del_hover", 0.0))
                self._editor_edit_rect = edit_rect
                self._editor_del_list_rect = del_rect

        if editor.message:
            self.draw_text(editor.message, settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 40,
                           settings.TEXT_GREEN, self.font_md, center=True)
        self.draw_card_tooltip()

    def draw_card_editor_form(self, editor, inputs, mouse_pos):
        self.draw_gradient_bg()
        self.draw_text(loc.EDITOR_TITLE, settings.SCREEN_WIDTH // 2, 22, settings.TEXT_GOLD, self.font_xl, center=True)

        form_w = 560
        form = pygame.Rect(24, 58, form_w, settings.SCREEN_HEIGHT - 78)
        preview = pygame.Rect(form.right + 20, 58, settings.SCREEN_WIDTH - form_w - 68, settings.SCREEN_HEIGHT - 78)
        self.draw_panel(form)
        self.draw_panel(preview)

        fx = form.x + 20
        fw = form.width - 40
        y = form.y + 16
        gap = 14
        field_h = 38

        def next_field(label_text, input_key=None, draw_fn=None):
            nonlocal y
            self.draw_text(label_text, fx, y, settings.TEXT_GRAY, self.font_sm, shadow=False)
            y += 20
            if input_key:
                inputs[input_key].rect = pygame.Rect(fx, y, fw, field_h)
            if draw_fn:
                draw_fn(fx, y, fw, field_h)
            y += field_h + gap

        next_field(loc.EDITOR_NAME, "name")
        self.draw_input(inputs["name"].rect, inputs["name"].text, "Введите название...",
                        inputs["name"].active, inputs["name"].cursor_visible)

        next_field(loc.EDITOR_DESC, "desc")
        self.draw_input(inputs["desc"].rect, inputs["desc"].text, "Описание (необязательно)...",
                        inputs["desc"].active, inputs["desc"].cursor_visible)

        self.draw_text(loc.EDITOR_KIND, fx, y, settings.TEXT_GRAY, self.font_sm, shadow=False)
        y += 20
        inputs["kind"].layout(fx, y, fw)
        for rect, key in inputs["kind"].rects:
            label = loc.CARD_KIND_LABELS.get(key, key)
            ha = self.hover.amount(f"editor_kind_{key}", rect.collidepoint(mouse_pos), self._frame_dt) if self.hover else 0.0
            self.draw_button(label, rect, hover=ha, accent=inputs["kind"].selected == key)
        y = inputs["kind"].rects[-1][0].bottom + gap if inputs["kind"].rects else y + 46

        if inputs["kind"].selected == settings.CARD_KIND_SPELL:
            self.draw_text(loc.EDITOR_EFFECT, fx, y, settings.TEXT_GRAY, self.font_sm, shadow=False)
            y += 20
            inputs["effect"].layout(fx, y, fw)
            for rect, key in inputs["effect"].rects:
                label = loc.CARD_EFFECT_LABELS.get(key, key)
                ha = self.hover.amount(f"editor_effect_{key}", rect.collidepoint(mouse_pos), self._frame_dt) if self.hover else 0.0
                self.draw_button(label, rect, hover=ha, accent=inputs["effect"].selected == key)
            y = max(r.bottom for r, _ in inputs["effect"].rects) + gap

        num_w = (fw - 16) // 3
        num_y = y
        for i, (key, label) in enumerate([
            ("cost", loc.EDITOR_COST),
            ("damage", loc.EDITOR_DAMAGE),
            ("health", loc.EDITOR_HEALTH),
        ]):
            if key == "health" and inputs["kind"].selected != settings.CARD_KIND_CREATURE:
                continue
            nx = fx + i * (num_w + 8) if key != "health" or inputs["kind"].selected == settings.CARD_KIND_CREATURE else fx
            if key == "health":
                nx = fx + 2 * (num_w + 8)
            inputs[key].set_rect(nx, num_y + 20, num_w)
            if self.hover and mouse_pos:
                inputs[key]._minus_hover_amount = self.hover.amount(
                    f"editor_num_{key}_minus", inputs[key].minus_rect.collidepoint(mouse_pos), self._frame_dt)
                inputs[key]._plus_hover_amount = self.hover.amount(
                    f"editor_num_{key}_plus", inputs[key].plus_rect.collidepoint(mouse_pos), self._frame_dt)
            self.draw_number_input(inputs[key], label)
        y = num_y + 20 + 36 + 28 + gap

        btn_y = form.bottom - 52
        save_rect = pygame.Rect(fx, btn_y, 150, 42)
        del_rect = pygame.Rect(fx + 160, btn_y, 150, 42)
        back_rect = pygame.Rect(fx + 320, btn_y, 150, 42)
        save_h = self.hover.amount("editor_save", save_rect.collidepoint(mouse_pos), self._frame_dt) if self.hover else 0.0
        del_h = self.hover.amount("editor_del", del_rect.collidepoint(mouse_pos), self._frame_dt) if self.hover else 0.0
        back_h = self.hover.amount("editor_form_back", back_rect.collidepoint(mouse_pos), self._frame_dt) if self.hover else 0.0
        self.draw_button(loc.EDITOR_SAVE, save_rect, hover=save_h, accent=True)
        if editor.editing_id:
            self.draw_button(loc.EDITOR_DELETE, del_rect, hover=del_h)
        self.draw_button(loc.EDITOR_BACK, back_rect, hover=back_h)
        self._editor_save_rect = save_rect
        self._editor_del_rect = del_rect
        self._editor_form_back_rect = back_rect

        self.draw_text(loc.EDITOR_PREVIEW, preview.centerx, preview.y + 14, settings.TEXT_GOLD, self.font_lg, center=True)
        pcard = editor.get_preview_card()
        preview_rect = self.draw_card(
            pcard,
            preview.centerx - int(settings.CARD_WIDTH * 0.6),
            preview.y + 50,
            scale=1.2,
        )
        pcard._screen_rect = preview_rect
        if self.hover and mouse_pos and preview_rect.collidepoint(mouse_pos):
            self.queue_card_tooltip(pcard, preview_rect, 1.0)

        if editor.message:
            self.draw_text(editor.message, settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 24,
                           settings.TEXT_GREEN, self.font_md, center=True)
        self.draw_card_tooltip()
