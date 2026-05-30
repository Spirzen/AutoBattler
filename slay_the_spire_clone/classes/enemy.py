import json
import os
import random
import copy

INTENT_ATTACK = "attack"
INTENT_BLOCK = "block"
INTENT_BUFF = "buff"
INTENT_DEBUFF = "debuff"
INTENT_SPECIAL = "special"
INTENT_BLOCK_ATTACK = "block_attack"
INTENT_UNKNOWN = "unknown"

import locale as loc

INTENT_LABELS = loc.INTENT_LABELS

INTENT_COLORS = {
    INTENT_ATTACK: (200, 60, 60),
    INTENT_BLOCK: (60, 120, 200),
    INTENT_BUFF: (200, 160, 40),
    INTENT_DEBUFF: (140, 60, 180),
    INTENT_SPECIAL: (200, 80, 200),
    INTENT_BLOCK_ATTACK: (180, 100, 60),
    INTENT_UNKNOWN: (100, 100, 100),
}


class Enemy:
    """Single enemy in combat."""

    def __init__(self, data: dict, hp_mult: float = 1.0):
        self.id = data.get("id", "unknown")
        self.name = data["name"]
        self.max_hp = int(data["hp"] * hp_mult)
        self.hp = self.max_hp
        self.block = 0
        self.strength = 0
        self.vulnerable = 0
        self.weak = 0
        self.intent_pattern = data.get("intent_pattern", ["attack"])
        self.attack_damage = data.get("attack_damage", 6)
        self.block_attack_damage = data.get("block_attack_damage", 5)
        self.block_value = data.get("block_value", 5)
        self.buff_value = data.get("buff_value", 2)
        self.debuff_value = data.get("debuff_value", 1)
        self.special_damage = data.get("special_damage", 10)
        self.description = data.get("description", "")
        self.intent_index = 0
        self.current_intent = INTENT_UNKNOWN
        self.intent_value = 0
        self.alive = True
        self.stun_turns = 0
        self.poison = 0
        self.bleed = 0
        self.burn = 0
        self.marked = 0
        self.blind_turns = 0
        self.slow_turns = 0
        self.slow_amount = 0
        self._plan_intent()

    def _plan_intent(self):
        intent = self.intent_pattern[self.intent_index % len(self.intent_pattern)]
        self.intent_index += 1
        self.current_intent = intent

        if intent == INTENT_ATTACK:
            self.intent_value = self._calc_damage(self.attack_damage)
        elif intent == INTENT_BLOCK:
            self.intent_value = self.block_value
        elif intent == INTENT_BUFF:
            self.intent_value = self.buff_value
        elif intent == INTENT_DEBUFF:
            self.intent_value = self.debuff_value
        elif intent == INTENT_SPECIAL:
            self.intent_value = self._calc_damage(self.special_damage)
        elif intent == INTENT_BLOCK_ATTACK:
            self.intent_value = self._calc_damage(self.block_attack_damage)
        else:
            self.intent_value = 0

    def _calc_damage(self, base: int, strength: int | None = None) -> int:
        str_val = self.strength if strength is None else strength
        damage = base + str_val
        if self.weak > 0:
            damage = int(damage * 0.75)
        return max(0, damage)

    def execute_intent(self, player) -> list[str]:
        """Execute planned intent, return log messages."""
        from classes.card_effects import process_enemy_turn_start

        messages = []
        process_enemy_turn_start(self, messages)

        if self.stun_turns > 0:
            self.stun_turns -= 1
            messages.append(f"{self.name} оглушён — пропускает ход!")
            self._tick_statuses()
            self._plan_intent()
            return messages

        intent = self.current_intent
        effective_strength = self.strength
        if self.slow_turns > 0:
            effective_strength = max(0, effective_strength - self.slow_amount)

        if intent == INTENT_ATTACK:
            dmg_val = self._calc_damage(self.attack_damage, effective_strength)
            if self.blind_turns > 0:
                self.blind_turns -= 1
                messages.append(f"{self.name} промахивается (ослепление)!")
            else:
                dmg = player.take_damage(dmg_val, reflect_source=self)
                messages.append(f"{self.name} атакует на {dmg_val} ({dmg} прошло)!")
                if player.reflect > 0:
                    dealt = self.take_damage(player.reflect, ignore_block=True)
                    messages.append(f"Отражение: {player.reflect} → {self.name} ({dealt} прошло)")
        elif intent == INTENT_BLOCK:
            self.block += self.intent_value
            messages.append(f"{self.name} получает {self.intent_value} брони!")
        elif intent == INTENT_BUFF:
            self.strength += self.intent_value
            messages.append(f"{self.name} получает +{self.intent_value} силы!")
        elif intent == INTENT_DEBUFF:
            player.apply_vulnerable(self.intent_value)
            messages.append(f"{self.name} накладывает уязвимость {self.intent_value}!")
        elif intent == INTENT_SPECIAL:
            dmg_val = self._calc_damage(self.special_damage, effective_strength)
            if self.blind_turns > 0:
                self.blind_turns -= 1
                messages.append(f"{self.name} промахивается (ослепление)!")
            else:
                dmg = player.take_damage(dmg_val, reflect_source=self)
                messages.append(f"{self.name}: особая атака {dmg_val} ({dmg} прошло)!")
        elif intent == INTENT_BLOCK_ATTACK:
            self.block += self.block_value
            dmg_val = self._calc_damage(self.block_attack_damage, effective_strength)
            if self.blind_turns > 0:
                self.blind_turns -= 1
                messages.append(f"{self.name} промахивается (ослепление)!")
            else:
                dmg = player.take_damage(dmg_val, reflect_source=self)
                messages.append(f"{self.name}: {self.block_value} брони и {dmg_val} урона!")

        self._tick_statuses()
        self._plan_intent()
        return messages

    def _tick_statuses(self):
        if self.vulnerable > 0:
            self.vulnerable -= 1
        if self.weak > 0:
            self.weak -= 1
        if self.slow_turns > 0:
            self.slow_turns -= 1

    def take_damage(self, amount: int, ignore_block: bool = False) -> int:
        if self.vulnerable > 0:
            amount = int(amount * 1.5)
        if not ignore_block:
            blocked = min(self.block, amount)
            self.block -= blocked
            damage = amount - blocked
        else:
            damage = amount
        if self.bleed > 0 and damage > 0:
            damage += self.bleed
        self.hp = max(0, self.hp - damage)
        if self.hp <= 0:
            self.alive = False
        return damage

    def apply_vulnerable(self, turns: int):
        self.vulnerable = max(self.vulnerable, turns)

    def apply_weak(self, turns: int):
        self.weak = max(self.weak, turns)

    def is_alive(self) -> bool:
        return self.alive and self.hp > 0


class Encounter:
    """Group of enemies for a combat encounter."""

    def __init__(self, enemy_ids: list[str], hp_mult: float = 1.0):
        self.enemies: list[Enemy] = []
        db = load_enemy_database()
        for eid in enemy_ids:
            if eid in db:
                data = copy.deepcopy(db[eid])
                data["id"] = eid
                self.enemies.append(Enemy(data, hp_mult))

    def get_living_enemies(self) -> list[Enemy]:
        return [e for e in self.enemies if e.is_alive()]

    def all_dead(self) -> bool:
        return len(self.get_living_enemies()) == 0

    def get_enemy_at(self, index: int) -> Enemy | None:
        living = self.get_living_enemies()
        if 0 <= index < len(living):
            return living[index]
        return None


def load_enemy_database() -> dict:
    path = os.path.join(os.path.dirname(__file__), "..", "data", "enemies.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_combat_encounter(is_elite: bool = False, is_boss: bool = False, floor: int = 0) -> Encounter:
    if is_boss:
        bosses = ["hexaghost", "slime_boss", "guardian"]
        return Encounter([random.choice(bosses)], hp_mult=1.0)
    if is_elite:
        elites = ["gremlin_nob", "sentry"]
        return Encounter([random.choice(elites)], hp_mult=1.1)
    # Обычный бой — сложность растёт с этажом
    if floor <= 0:
        pool = ["louse", "slime"]
        count = 1
    elif floor <= 2:
        pool = ["louse", "slime", "cultist"]
        count = random.choices([1, 2], weights=[65, 35])[0]
    else:
        pool = ["cultist", "jaw_worm", "louse", "slime"]
        count = random.choices([1, 2, 3], weights=[50, 40, 10])[0]
    enemies = [random.choice(pool) for _ in range(count)]
    return Encounter(enemies)
