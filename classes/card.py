import json
import os
import random
import copy

import settings


class Card:
    """Single card instance."""

    def __init__(self, data: dict):
        self.id = data["id"]
        self.name = data["name"]
        self.type = data["type"]
        self.cost = data["cost"]
        self.value = data.get("value", 0)
        self.description = data.get("description", "")
        self.rarity = data.get("rarity", "common")
        self.aoe = data.get("aoe", False)
        self.block = data.get("block", 0)
        self.draw = data.get("draw", 0)
        self.effect = data.get("effect")
        self.effect_value = data.get("effect_value", 0)
        self.effect2 = data.get("effect2")
        self.effect2_value = data.get("effect2_value", 0)
        self.energy_gain = data.get("energy_gain", 0)
        self.self_damage = data.get("self_damage", 0)
        self.strength_mult = data.get("strength_mult", 1)
        self.lifesteal = data.get("lifesteal", False)
        self.upgraded = data.get("upgraded", False)
        self.kind = data.get("kind", settings.CARD_KIND_SPELL)
        self.health = data.get("health", 0)
        self.custom = data.get("custom", False)
        self.bonuses = data.get("bonuses", [])
        self.discard_cost = data.get("discard_cost", 0)
        self.discard_reward = data.get("discard_reward")
        self.discard_reward_value = data.get("discard_reward_value", 0)

    def copy(self):
        return Card(self.to_dict())

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "cost": self.cost,
            "value": self.value,
            "description": self.description,
            "rarity": self.rarity,
            "aoe": self.aoe,
            "block": self.block,
            "draw": self.draw,
            "effect": self.effect,
            "effect_value": self.effect_value,
            "effect2": self.effect2,
            "effect2_value": self.effect2_value,
            "energy_gain": self.energy_gain,
            "self_damage": self.self_damage,
            "strength_mult": self.strength_mult,
            "lifesteal": self.lifesteal,
            "upgraded": self.upgraded,
            "kind": self.kind,
            "health": self.health,
            "custom": self.custom,
            "bonuses": self.bonuses,
            "discard_cost": self.discard_cost,
            "discard_reward": self.discard_reward,
            "discard_reward_value": self.discard_reward_value,
        }

    @property
    def color(self):
        return settings.CARD_TYPE_COLORS.get(self.type, settings.BG_CARD)

    @property
    def rarity_color(self):
        return settings.RARITY_COLORS.get(self.rarity, settings.TEXT_GRAY)

    def get_tooltip_lines(self, player_energy: int | None = None) -> list[str]:
        from classes.card_text import build_tooltip_lines
        return build_tooltip_lines(self, player_energy)


class Deck:
    """Draw pile, discard pile, and exhaust pile."""

    def __init__(self, cards: list[Card] | None = None):
        self.draw_pile: list[Card] = cards or []
        self.discard_pile: list[Card] = []
        self.exhaust_pile: list[Card] = []
        self.shuffle()

    def shuffle(self):
        random.shuffle(self.draw_pile)

    def draw(self, count: int = 1) -> list[Card]:
        drawn = []
        for _ in range(count):
            if not self.draw_pile and self.discard_pile:
                self.draw_pile = self.discard_pile[:]
                self.discard_pile.clear()
                self.shuffle()
            if self.draw_pile:
                drawn.append(self.draw_pile.pop())
        return drawn

    def add_to_draw(self, card: Card):
        self.draw_pile.append(card)

    def add_to_discard(self, card: Card):
        self.discard_pile.append(card)

    def exhaust(self, card: Card):
        self.exhaust_pile.append(card)

    def discard_all(self, cards: list[Card]):
        self.discard_pile.extend(cards)

    @property
    def total_size(self):
        return len(self.draw_pile) + len(self.discard_pile) + len(self.exhaust_pile)

    def get_all_cards(self) -> list[Card]:
        return self.draw_pile + self.discard_pile + self.exhaust_pile


class Hand:
    """Player's hand of cards."""

    def __init__(self, max_size: int = settings.MAX_HAND):
        self.cards: list[Card] = []
        self.max_size = max_size
        self.selected_index: int | None = None

    def add(self, card: Card) -> bool:
        if len(self.cards) >= self.max_size:
            return False
        self.cards.append(card)
        return True

    def remove(self, index: int) -> Card | None:
        if 0 <= index < len(self.cards):
            return self.cards.pop(index)
        return None

    def select(self, index: int):
        if 0 <= index < len(self.cards):
            self.selected_index = index if self.selected_index != index else None

    def get_selected(self) -> Card | None:
        if self.selected_index is not None and 0 <= self.selected_index < len(self.cards):
            return self.cards[self.selected_index]
        return None

    def clear(self):
        self.cards.clear()
        self.selected_index = None

    def __len__(self):
        return len(self.cards)


def load_card_database() -> list[dict]:
    from classes.card_catalog import get_card_database
    return get_card_database()


def create_card(data: dict) -> Card:
    return Card(copy.deepcopy(data))


def create_starting_deck() -> list[Card]:
    from classes.card_catalog import create_starting_deck as _build
    return _build()


def get_reward_cards(count: int = 3, exclude_basic: bool = True) -> list[Card]:
    from classes.card_catalog import get_reward_cards as _get
    return _get(count, exclude_basic)


def get_shop_cards(count: int = 5) -> list[Card]:
    from classes.card_catalog import get_shop_cards as _get
    return _get(count)
