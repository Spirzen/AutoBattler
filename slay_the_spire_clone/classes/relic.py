import json
import os
import random

from classes.card import Card


class Relic:
    """Passive item with permanent effect."""

    def __init__(self, data: dict):
        self.id = data["id"]
        self.name = data["name"]
        self.description = data["description"]
        self.effect = data["effect"]
        self.value = data.get("value", 0)
        self.rarity = data.get("rarity", "common")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "effect": self.effect,
            "value": self.value,
            "rarity": self.rarity,
        }


def load_relic_database() -> list[dict]:
    path = os.path.join(os.path.dirname(__file__), "..", "data", "relics.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_relic(data: dict) -> Relic:
    return Relic(data)


def get_random_relics(count: int = 3) -> list[Relic]:
    db = load_relic_database()
    chosen = random.sample(db, min(count, len(db)))
    return [create_relic(r) for r in chosen]


def get_starter_relic() -> Relic:
    db = load_relic_database()
    for r in db:
        if r.get("rarity") == "starter":
            return create_relic(r)
    return create_relic(db[0])


def apply_relic_on_combat_start(player, relic: Relic):
    """Apply relic effects at combat start."""
    effect = relic.effect
    val = relic.value

    if effect == "start_strength":
        player.strength += val
    elif effect == "start_block":
        player.block += val
    elif effect == "start_heal":
        player.heal(val)
    elif effect == "start_vulnerable":
        pass  # Applied to enemies in combat manager
    elif effect == "extra_draw":
        pass  # Handled in combat draw
    elif effect == "extra_energy":
        player.max_energy += val
        player.energy += val
    elif effect == "thorns":
        player.thorns += val


def apply_relic_on_combat_end(player, relic: Relic):
    effect = relic.effect
    val = relic.value
    if effect == "heal_after_combat":
        player.heal(val)


def get_shop_discount(relics: list[Relic]) -> float:
    discount = 0
    for r in relics:
        if r.effect == "shop_discount":
            discount += r.value
    return discount / 100.0
