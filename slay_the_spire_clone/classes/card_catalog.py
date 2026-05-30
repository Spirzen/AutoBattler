import json
import os
import copy
import uuid

import settings
from classes.card import Card, create_card


def _data_dir():
    return os.path.join(os.path.dirname(__file__), "..", "data")


def _custom_path():
    return os.path.join(_data_dir(), "custom_cards.json")


def load_builtin_cards() -> list[dict]:
    path = os.path.join(_data_dir(), "cards.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_custom_cards() -> list[dict]:
    path = _custom_path()
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_custom_cards(cards: list[dict]):
    path = _custom_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cards, f, indent=2, ensure_ascii=False)


def load_all_cards() -> list[dict]:
    return load_builtin_cards() + load_custom_cards()


def effect_to_type(effect: str, kind: str) -> str:
    if kind == settings.CARD_KIND_CREATURE:
        return settings.CARD_CREATURE
    mapping = {
        settings.CARD_EFFECT_DAMAGE: settings.CARD_ATTACK,
        settings.CARD_EFFECT_BLOCK: settings.CARD_BLOCK,
        settings.CARD_EFFECT_BUFF: settings.CARD_BUFF,
        settings.CARD_EFFECT_DEBUFF: settings.CARD_DEBUFF,
        settings.CARD_EFFECT_DRAW: settings.CARD_DRAW,
    }
    return mapping.get(effect, settings.CARD_ATTACK)


def build_description(name: str, effect: str, damage: int, health: int, kind: str, custom_desc: str) -> str:
    if custom_desc.strip():
        return custom_desc.strip()
    if kind == settings.CARD_KIND_CREATURE:
        return f"Существо: {damage} урона, {health} здоровья."
    labels = {
        settings.CARD_EFFECT_DAMAGE: f"Наносит {damage} урона.",
        settings.CARD_EFFECT_BLOCK: f"Даёт {damage} брони.",
        settings.CARD_EFFECT_BUFF: f"Даёт +{damage} силы.",
        settings.CARD_EFFECT_DEBUFF: f"Ослабляет врага на {damage}.",
        settings.CARD_EFFECT_DRAW: f"Берёт {damage} карт.",
    }
    return labels.get(effect, "")


def editor_data_to_card_dict(data: dict) -> dict:
    effect = data.get("effect", settings.CARD_EFFECT_DAMAGE)
    kind = data.get("kind", settings.CARD_KIND_SPELL)
    damage = int(data.get("damage", 0))
    health = int(data.get("health", 0))
    cost = int(data.get("cost", 1))
    card_type = effect_to_type(effect, kind)

    card_dict = {
        "id": data.get("id") or f"custom_{uuid.uuid4().hex[:8]}",
        "name": data.get("name", "Без названия"),
        "type": card_type,
        "kind": kind,
        "cost": max(0, min(10, cost)),
        "value": damage,
        "health": health,
        "description": build_description(
            data.get("name", ""), effect, damage, health, kind, data.get("description", "")
        ),
        "rarity": "custom",
        "custom": True,
        "effect_key": effect,
    }

    if card_type == settings.CARD_DRAW:
        card_dict["draw"] = max(1, damage)
        card_dict["value"] = 0
    elif card_type == settings.CARD_BUFF:
        card_dict["effect"] = "strength"
        card_dict["effect_value"] = max(1, damage)
    elif card_type == settings.CARD_DEBUFF:
        card_dict["effect"] = "vulnerable"
        card_dict["effect_value"] = max(1, damage)
    elif kind == settings.CARD_KIND_CREATURE:
        card_dict["block"] = health

    return card_dict


def add_custom_card(data: dict) -> dict:
    cards = load_custom_cards()
    card_dict = editor_data_to_card_dict(data)
    cards.append(card_dict)
    save_custom_cards(cards)
    return card_dict


def update_custom_card(card_id: str, data: dict) -> dict | None:
    cards = load_custom_cards()
    for i, c in enumerate(cards):
        if c["id"] == card_id:
            data["id"] = card_id
            cards[i] = editor_data_to_card_dict(data)
            save_custom_cards(cards)
            return cards[i]
    return None


def delete_custom_card(card_id: str) -> bool:
    cards = load_custom_cards()
    new_cards = [c for c in cards if c["id"] != card_id]
    if len(new_cards) == len(cards):
        return False
    save_custom_cards(new_cards)
    return True


def get_card_database() -> list[dict]:
    return load_all_cards()


def _unique_cards(db: list[dict], exclude_basic: bool = False) -> list[dict]:
    """Один шаблон на id — без дубликатов в пуле наград."""
    seen: set[str] = set()
    pool = []
    for c in db:
        if exclude_basic and c.get("rarity") == "basic":
            continue
        cid = c.get("id", "")
        if cid in seen:
            continue
        seen.add(cid)
        pool.append(c)
    return pool


def create_starting_deck() -> list[Card]:
    db = load_all_cards()
    by_id: dict[str, dict] = {}
    for c in db:
        cid = c.get("id", "")
        if cid not in by_id:
            by_id[cid] = c

    deck: list[Card] = []
    for _ in range(3):
        if "strike" in by_id:
            deck.append(create_card(by_id["strike"]))
    for _ in range(3):
        if "defend" in by_id:
            deck.append(create_card(by_id["defend"]))
    for bonus_id in ("iron_wave", "shrug_it_off", "pommel_strike"):
        if bonus_id in by_id:
            deck.append(create_card(by_id[bonus_id]))
    return deck


def get_reward_cards(count: int = 3, exclude_basic: bool = True) -> list[Card]:
    import random
    db = get_card_database()
    pool = _unique_cards(db, exclude_basic=exclude_basic)
    if len(pool) < count:
        pool = _unique_cards(db, exclude_basic=False)
        pool = [c for c in pool if c.get("rarity") != "basic"] or pool
    chosen = random.sample(pool, min(count, len(pool)))
    return [create_card(c) for c in chosen]


def get_shop_cards(count: int = 5) -> list[Card]:
    import random
    db = get_card_database()
    pool = _unique_cards(db, exclude_basic=True)
    chosen = random.sample(pool, min(count, len(pool)))
    return [create_card(c) for c in chosen]
