import settings
from classes.card import Deck, Hand, create_starting_deck


class Player:
    """Player character with HP, energy, deck, and buffs."""

    def __init__(self):
        self.max_hp = settings.STARTING_HP
        self.hp = settings.STARTING_HP
        self.energy = settings.STARTING_ENERGY
        self.max_energy = settings.STARTING_ENERGY
        self.gold = settings.STARTING_GOLD
        self.block = 0
        self.strength = 0
        self.dexterity = 0
        self.vulnerable = 0
        self.weak = 0
        self.frail = 0
        self.metallicize = 0
        self.thorns = 0
        self.deck = Deck(create_starting_deck())
        self.hand = Hand()
        self.relics: list = []
        self.potions: list = []
        self.turn_draw_blocked = False
        self.end_turn_draw = 0
        self.end_turn_block = 0
        self.end_turn_heal = 0
        self.next_turn_energy = 0
        self.regen = 0
        self.immune_turns = 0
        self.reflect = 0
        self.rage_stacks = 0
        self.channel_energy = 0

    def reset_combat(self):
        self.energy = self.max_energy
        self.block = 0
        self.vulnerable = 0
        self.weak = 0
        self.frail = 0
        self.turn_draw_blocked = False
        self.end_turn_draw = 0
        self.end_turn_block = 0
        self.end_turn_heal = 0
        self.next_turn_energy = 0
        self.regen = 0
        self.immune_turns = 0
        self.reflect = 0
        self.rage_stacks = 0
        self.channel_energy = 0
        self.hand.clear()
        all_cards = self.deck.get_all_cards()
        self.deck = Deck(all_cards)
        self.deck.shuffle()

    def start_turn(self):
        self.energy = self.max_energy
        self.block = 0
        self.turn_draw_blocked = False
        if self.vulnerable > 0:
            self.vulnerable -= 1
        if self.weak > 0:
            self.weak -= 1
        if self.frail > 0:
            self.frail -= 1
        if self.immune_turns > 0:
            self.immune_turns -= 1

    def end_turn(self):
        if self.metallicize > 0:
            self.block += self.metallicize
        cards = self.hand.cards[:]
        self.hand.clear()
        self.deck.discard_all(cards)

    def gain_block(self, amount: int):
        if self.frail > 0:
            amount = int(amount * 0.75)
        if self.dexterity > 0:
            amount += self.dexterity
        self.block += amount

    def take_damage(self, amount: int, reflect_source=None) -> int:
        if self.vulnerable > 0:
            amount = int(amount * 1.5)
        blocked = min(self.block, amount)
        self.block -= blocked
        damage = amount - blocked
        self.hp = max(0, self.hp - damage)
        if damage > 0 and self.rage_stacks > 0:
            self.strength += self.rage_stacks
        return damage

    def heal(self, amount: int):
        self.hp = min(self.max_hp, self.hp + amount)

    def spend_energy(self, cost: int) -> bool:
        if self.energy >= cost:
            self.energy -= cost
            return True
        return False

    def gain_energy(self, amount: int):
        self.energy = min(settings.MAX_ENERGY, self.energy + amount)

    def apply_vulnerable(self, turns: int):
        if self.immune_turns > 0:
            return
        self.vulnerable = max(self.vulnerable, turns)

    def apply_weak(self, turns: int):
        if self.immune_turns > 0:
            return
        self.weak = max(self.weak, turns)

    def apply_frail(self, turns: int):
        if self.immune_turns > 0:
            return
        self.frail = max(self.frail, turns)

    def get_attack_damage(self, base: int, strength_mult: int = 1) -> int:
        bonus = self.strength * strength_mult
        damage = base + bonus
        if self.weak > 0:
            damage = int(damage * 0.75)
        return max(0, damage)

    def is_alive(self) -> bool:
        return self.hp > 0

    def add_card_to_deck(self, card):
        self.deck.add_to_draw(card)

    def remove_card_from_deck(self, card):
        all_cards = self.deck.get_all_cards()
        for i, c in enumerate(all_cards):
            if c.id == card.id and c.name == card.name:
                all_cards.pop(i)
                break
        self.deck = Deck(all_cards)
