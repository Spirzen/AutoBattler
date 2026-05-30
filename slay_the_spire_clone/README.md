# Card Roguelike

Pygame-клон Slay the Spire с механикой, близкой к Hearthstone.

## Запуск

```bash
pip install -r requirements.txt
python main.py
```

## Управление

- **Мышь** — выбор карт, врагов, узлов на карте, кнопок
- **E** — завершить ход в бою
- **Esc** — вернуться в меню (из боя)

## Механики

- **Бой (Hearthstone-style)**: в начале боя добор 3 карт (+ бонусы реликвий), каждый ход +1 карта. Энергия восполняется каждый ход.
- **Карты**: Attack, Block, Buff, Debuff, Draw — с эффектами (Vulnerable, Weak, Strength, AOE).
- **Несколько врагов**: клик по карте атаки → выбор цели.
- **Карта путей**: 15 этажей, процедурная генерация (бои, элиты, босс, костёр, магазин, сокровища, события).
- **Награды**: после боя — выбор 1 из 3 карт.
- **Магазин**: покупка карт (50g), реликвий (150g), удаление карт (75g).
- **Реликвии**: пассивные бонусы (Burning Blood, Vajra, Anchor и др.).
- **Сохранение**: прогресс между забегами в `save_data.json`.

## Структура

```
slay_the_spire_clone/
├── main.py
├── settings.py
├── classes/
│   ├── card.py
│   ├── player.py
│   ├── enemy.py
│   ├── relic.py
│   ├── map.py
│   ├── combat.py
│   ├── game_state.py
│   └── ui.py
├── data/
│   ├── cards.json
│   ├── enemies.json
│   └── relics.json
└── assets/
```
