import pygame
import locale as loc


class TextInput:
    def __init__(self, placeholder="", max_len=40):
        self.rect = pygame.Rect(0, 0, 100, 40)
        self.text = ""
        self.placeholder = placeholder
        self.max_len = max_len
        self.active = False
        self.cursor_visible = True
        self._cursor_timer = 0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if not self.active:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key == pygame.K_RETURN:
                self.active = False
            elif event.unicode and len(self.text) < self.max_len:
                if event.unicode.isprintable():
                    self.text += event.unicode

    def set_text(self, text):
        self.text = text[: self.max_len]

    def update(self, dt):
        self._cursor_timer += dt
        if self._cursor_timer > 500:
            self.cursor_visible = not self.cursor_visible
            self._cursor_timer = 0


class NumberInput:
    def __init__(self, value=0, min_val=0, max_val=99):
        self.rect = pygame.Rect(0, 0, 160, 36)
        self.minus_rect = pygame.Rect(0, 0, 36, 36)
        self.plus_rect = pygame.Rect(0, 0, 36, 36)
        self.value = value
        self.min_val = min_val
        self.max_val = max_val

    def set_rect(self, x, y, w=160):
        self.rect = pygame.Rect(x, y, w, 36)
        self.minus_rect = pygame.Rect(x, y, 36, 36)
        self.plus_rect = pygame.Rect(x + w - 36, y, 36, 36)

    def handle_click(self, pos) -> bool:
        if self.minus_rect.collidepoint(pos):
            self.value = max(self.min_val, self.value - 1)
            return True
        if self.plus_rect.collidepoint(pos):
            self.value = min(self.max_val, self.value + 1)
            return True
        return False

    def set_value(self, v):
        self.value = max(self.min_val, min(self.max_val, int(v)))


class OptionPicker:
    def __init__(self, options: list[tuple[str, str]], selected: str):
        self.options = options
        self.selected = selected
        self.rects: list[tuple[pygame.Rect, str]] = []
        self.x = self.y = 0
        self.max_width = 480

    def layout(self, x, y, max_width=None):
        self.x, self.y = x, y
        if max_width:
            self.max_width = max_width
        self.rects.clear()
        cx, cy = x, y
        row_h = 38
        gap = 8
        for label, key in self.options:
            w = min(max(len(label) * 11 + 28, 90), self.max_width)
            if cx + w > x + self.max_width and cx > x:
                cx = x
                cy += row_h + gap
            self.rects.append((pygame.Rect(cx, cy, w, row_h), key))
            cx += w + gap

    @property
    def height(self):
        if not self.rects:
            self.layout(self.x, self.y)
        return max(r.bottom for r, _ in self.rects) - self.y

    def handle_click(self, pos) -> bool:
        for rect, key in self.rects:
            if rect.collidepoint(pos):
                self.selected = key
                return True
        return False
