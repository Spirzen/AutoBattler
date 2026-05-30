"""Настройки игры."""

# Экран
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Тени Шпиля — Эпический Рогалик"

# Цветовая палитра — тёмная фэнтези-тема
BG_DARK = (8, 6, 18)
BG_DARK2 = (18, 14, 32)
BG_DARK3 = (28, 22, 48)
BG_AURORA1 = (60, 30, 90)
BG_AURORA2 = (30, 60, 100)
BG_AURORA3 = (90, 40, 70)
BG_PANEL = (28, 24, 48)
BG_PANEL_LIGHT = (38, 32, 62)
BG_CARD = (32, 28, 52)
BG_CARD_HOVER = (48, 42, 72)
BG_CARD_SELECTED = (90, 60, 130)
BG_INPUT = (20, 18, 35)

TEXT_WHITE = (245, 240, 255)
TEXT_GRAY = (150, 145, 170)
TEXT_GOLD = (255, 215, 90)
TEXT_RED = (235, 75, 75)
TEXT_GREEN = (75, 210, 130)
TEXT_BLUE = (90, 170, 255)
TEXT_PURPLE = (180, 120, 255)

ENERGY_COLOR = (255, 200, 50)
HP_COLOR = (220, 55, 65)
BLOCK_COLOR = (70, 150, 230)
MANA_COLOR = (60, 130, 255)

ACCENT = (140, 90, 220)
ACCENT_GLOW = (180, 130, 255)
BORDER_GOLD = (200, 170, 80)

RARITY_COLORS = {
    "basic": (160, 160, 170),
    "common": (120, 180, 255),
    "uncommon": (100, 210, 130),
    "rare": (255, 180, 80),
    "custom": (200, 130, 255),
}

# Типы карт (механика)
CARD_ATTACK = "attack"
CARD_BLOCK = "block"
CARD_BUFF = "buff"
CARD_DEBUFF = "debuff"
CARD_DRAW = "draw"
CARD_CREATURE = "creature"

# Hearthstone-типы
CARD_KIND_SPELL = "spell"
CARD_KIND_CREATURE = "creature"

# Эффекты редактора
CARD_EFFECT_DAMAGE = "damage"
CARD_EFFECT_BLOCK = "block"
CARD_EFFECT_BUFF = "buff"
CARD_EFFECT_DEBUFF = "debuff"
CARD_EFFECT_DRAW = "draw"

CARD_TYPE_COLORS = {
    CARD_ATTACK: (200, 55, 55),
    CARD_BLOCK: (55, 110, 200),
    CARD_BUFF: (200, 150, 40),
    CARD_DEBUFF: (130, 55, 180),
    CARD_DRAW: (55, 170, 120),
    CARD_CREATURE: (180, 120, 50),
}

# Узлы карты
NODE_COMBAT = "combat"
NODE_ELITE = "elite"
NODE_BOSS = "boss"
NODE_REST = "rest"
NODE_SHOP = "shop"
NODE_TREASURE = "treasure"
NODE_EVENT = "event"

NODE_COLORS = {
    NODE_COMBAT: (200, 70, 70),
    NODE_ELITE: (220, 130, 45),
    NODE_BOSS: (170, 45, 170),
    NODE_REST: (70, 175, 90),
    NODE_SHOP: (220, 190, 55),
    NODE_TREASURE: (240, 210, 70),
    NODE_EVENT: (90, 150, 220),
}

# Баланс
STARTING_HP = 85
STARTING_ENERGY = 3
MAX_ENERGY = 10
STARTING_GOLD = 99
HAND_SIZE = 10
DRAW_PER_TURN = 5
MAX_HAND = 10
STARTING_HAND = 5

# Размеры карт
CARD_WIDTH = 160
CARD_HEIGHT = 240
CARD_SPACING = 12
CARD_OVERLAP_MIN = 6

# HUD
HUD_STAT_W = 130
HUD_STAT_H = 72
HUD_STAT_GAP = 10

SAVE_FILE = "save_data.json"

# Шрифты (кириллица)
FONT_NAMES = ["segoeui", "arial", "tahoma", "calibri", "verdana"]
