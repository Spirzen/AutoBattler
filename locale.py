"""Русская локализация игры."""

# Меню
MENU_TITLE = "Тени Шпиля"
MENU_SUBTITLE = "Восходи. Сражайся. Покори вершину."
MENU_TAGLINE = "⚔  Эпический карточный рогалик  ⚔"
MENU_NEW_RUN = "Новый забег"
MENU_CONTINUE = "Продолжить"
MENU_CARD_EDITOR = "Редактор карт"
MENU_QUIT = "Выход"
MENU_PROGRESS = "— Прогресс —"

# Статистика
STAT_RUNS = "Забегов"
STAT_WINS = "Побед"
STAT_BEST_FLOOR = "Лучший этаж"
STAT_KILLS = "Убийств"
STAT_CARDS = "Открыто карт"
STAT_RELICS = "Открыто реликвий"

# Карта
MAP_ACT = "Акт"
MAP_FLOOR = "Этаж"

# Узлы
NODE_LABELS = {
    "combat": "Бой",
    "elite": "Элита",
    "boss": "Босс",
    "rest": "Костёр",
    "shop": "Лавка",
    "treasure": "Сундук",
    "event": "Событие",
}

# Бой
COMBAT_END_TURN = "Конец хода (E)"
COMBAT_TURN = "Ход"
COMBAT_DRAW = "Колода"
COMBAT_DISCARD = "Сброс"
COMBAT_VICTORY = "ПОБЕДА!"
COMBAT_DEFEAT = "ПАДЕНИЕ..."
COMBAT_STARTED = "Бой начался!"
COMBAT_BOSS = "БОСС"
COMBAT_BOSS_SUB = "Судьба забега решается здесь"
COMBAT_ELITE = "ЭЛИТНЫЙ БОЙ"
COMBAT_ELITE_SUB = "Опасный противник!"
COMBAT_FIGHT = "БОЙ!"
COMBAT_YOUR_TURN = "— ваш ход."
COMBAT_END_YOUR_TURN = "Конец вашего хода."
COMBAT_HAND_FULL = "Рука полна — карта сгорела!"
COMBAT_DEFEATED = "Вы погибли..."
COMBAT_SELECT_TARGET = "Выберите цель"

# HUD
HUD_HP = "Здоровье"
HUD_BLOCK = "Броня"
HUD_ENERGY = "Энергия"
HUD_GOLD = "Золото"
HUD_STR = "Сила"
HUD_VULN = "Уязв."
HUD_WEAK = "Слаб."

# Намерения врагов
INTENT_LABELS = {
    "attack": "Атака",
    "block": "Защита",
    "buff": "Усиление",
    "debuff": "Ослабление",
    "special": "Особое",
    "block_attack": "Защ.+Атк",
    "unknown": "???",
}

# Награда
REWARD_VICTORY = "Победа!"
REWARD_GOLD = "золота"
REWARD_CHOOSE = "Выберите карту для колоды:"
REWARD_SKIP = "Пропустить"

# Магазин
SHOP_TITLE = "Лавка торговца"
SHOP_CARDS = "Карты (50 з.)"
SHOP_RELICS = "Реликвии (150 з.)"
SHOP_REMOVE = "Удалить карту (75 з.)"
SHOP_LEAVE = "Уйти"

# Костёр
REST_TITLE = "Привал"
REST_HEAL = "Отдых"
REST_SMITH = "Кузница"

# События
EVENT_TITLE = "Событие"
EVENT_CONTINUE = "Продолжить"

EVENTS = [
    "Вы нашли светящийся источник. +15 здоровья.",
    "Странствующий торговец дарит 30 золота.",
    "Рискованная тропа: −8 здоровья, +50 золота.",
    "Духи предков благословляют вас. +1 макс. здоровья.",
    "Ловушка! Вы получаете 12 урона.",
]

# Сокровище
TREASURE_TITLE = "Сокровище!"
TREASURE_CHOOSE = "Выберите реликвию:"

# Конец игры
GAME_OVER_VICTORY = "ТРИУМФ!"
GAME_OVER_VICTORY_DESC = "Шпиль покорён. Легенда написана."
GAME_OVER_DEFEAT = "ПАДЕНИЕ"
GAME_OVER_DEFEAT_DESC = "Тьма поглотила тебя... но шпиль ждёт снова."
GAME_OVER_FLOOR = "Достигнут этаж"
GAME_OVER_KILLS = "Убийств"
GAME_OVER_BOSS = "Босс повержен!"
GAME_OVER_MENU = "Главное меню"

# Типы карт
CARD_KIND_SPELL = "spell"
CARD_KIND_CREATURE = "creature"
CARD_KIND_LABELS = {
    "spell": "Заклинание",
    "creature": "Существо",
}

CARD_EFFECT_DAMAGE = "damage"
CARD_EFFECT_BLOCK = "block"
CARD_EFFECT_BUFF = "buff"
CARD_EFFECT_DEBUFF = "debuff"
CARD_EFFECT_DRAW = "draw"
CARD_EFFECT_LABELS = {
    "damage": "Урон",
    "block": "Защита",
    "buff": "Усиление",
    "debuff": "Ослабление",
    "draw": "Добор",
}

CARD_TYPE_LABELS = {
    "attack": "Атака",
    "block": "Защита",
    "buff": "Усиление",
    "debuff": "Ослабление",
    "draw": "Добор",
    "creature": "Существо",
}

# Редактор карт
EDITOR_TITLE = "Редактор карт"
EDITOR_CATALOG = "Каталог карт"
EDITOR_NEW = "Новая карта"
EDITOR_SAVE = "Сохранить"
EDITOR_DELETE = "Удалить"
EDITOR_BACK = "Назад"
EDITOR_NAME = "Название"
EDITOR_DESC = "Описание"
EDITOR_KIND = "Тип карты"
EDITOR_EFFECT = "Эффект"
EDITOR_COST = "Стоимость"
EDITOR_DAMAGE = "Урон"
EDITOR_HEALTH = "Здоровье"
EDITOR_PREVIEW = "Предпросмотр"
EDITOR_SAVED = "Карта сохранена!"
EDITOR_DELETED = "Карта удалена"
EDITOR_CUSTOM = "Свои"
EDITOR_BUILTIN = "Встроенные"
EDITOR_EMPTY = "Нет карт — создайте новую"
