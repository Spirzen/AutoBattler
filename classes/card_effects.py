"""Реестр бонусных эффектов карт (~40 механик)."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

import settings

if TYPE_CHECKING:
    from classes.combat import CombatManager
    from classes.enemy import Enemy


# --- Идентификаторы эффектов ---
EFFECT_VULNERABLE = "vulnerable"
EFFECT_WEAK = "weak"
EFFECT_STRENGTH = "strength"
EFFECT_METALLICIZE = "metallicize"
EFFECT_STUN = "stun"
EFFECT_FREEZE = "freeze"
EFFECT_POISON = "poison"
EFFECT_BLEED = "bleed"
EFFECT_BURN = "burn"
EFFECT_MARK = "mark"
EFFECT_BLIND = "blind"
EFFECT_SLOW = "slow"
EFFECT_SILENCE = "silence"
EFFECT_FRAIL = "frail"
EFFECT_END_TURN_DRAW = "end_turn_draw"
EFFECT_END_TURN_BLOCK = "end_turn_block"
EFFECT_END_TURN_HEAL = "end_turn_heal"
EFFECT_NEXT_TURN_ENERGY = "next_turn_energy"
EFFECT_THORNS = "thorns"
EFFECT_DEXTERITY = "dexterity"
EFFECT_HEAL = "heal"
EFFECT_PIERCE = "pierce"
EFFECT_EXECUTE = "execute"
EFFECT_STEAL_BLOCK = "steal_block"
EFFECT_STEAL_STRENGTH = "steal_strength"
EFFECT_CLEAR_BLOCK = "clear_block"
EFFECT_DOUBLE_HIT = "double_hit"
EFFECT_RANDOM_HIT = "random_hit"
EFFECT_DISCARD_BLOCK = "discard_block"
EFFECT_DISCARD_DAMAGE = "discard_damage"
EFFECT_DISCARD_DRAW = "discard_draw"
EFFECT_DISCARD_ENERGY = "discard_energy"
EFFECT_DISCARD_STRENGTH = "discard_strength"
EFFECT_DISCARD_HEAL = "discard_heal"
EFFECT_CHANNEL = "channel"
EFFECT_REGEN = "regen"
EFFECT_IMMUNE = "immune"
EFFECT_REFLECT = "reflect"
EFFECT_RAGE = "rage"
EFFECT_ECHO = "echo"
EFFECT_SHIELD_ALLY = "shield_ally"
EFFECT_WEAKEN_ALL = "weaken_all"
EFFECT_VULN_ALL = "vuln_all"
EFFECT_DRAW = "draw"
EFFECT_ENERGY = "energy"
EFFECT_LIFESTEAL = "lifesteal"
EFFECT_SELF_DAMAGE = "self_damage"

ALL_EFFECT_IDS = {
    EFFECT_VULNERABLE, EFFECT_WEAK, EFFECT_STRENGTH, EFFECT_METALLICIZE,
    EFFECT_STUN, EFFECT_FREEZE, EFFECT_POISON, EFFECT_BLEED, EFFECT_BURN,
    EFFECT_MARK, EFFECT_BLIND, EFFECT_SLOW, EFFECT_SILENCE, EFFECT_FRAIL,
    EFFECT_END_TURN_DRAW, EFFECT_END_TURN_BLOCK, EFFECT_END_TURN_HEAL,
    EFFECT_NEXT_TURN_ENERGY, EFFECT_THORNS, EFFECT_DEXTERITY, EFFECT_HEAL,
    EFFECT_PIERCE, EFFECT_EXECUTE, EFFECT_STEAL_BLOCK, EFFECT_STEAL_STRENGTH,
    EFFECT_CLEAR_BLOCK, EFFECT_DOUBLE_HIT, EFFECT_RANDOM_HIT,
    EFFECT_DISCARD_BLOCK, EFFECT_DISCARD_DAMAGE, EFFECT_DISCARD_DRAW,
    EFFECT_DISCARD_ENERGY, EFFECT_DISCARD_STRENGTH, EFFECT_DISCARD_HEAL,
    EFFECT_CHANNEL, EFFECT_REGEN, EFFECT_IMMUNE, EFFECT_REFLECT, EFFECT_RAGE,
    EFFECT_ECHO, EFFECT_SHIELD_ALLY, EFFECT_WEAKEN_ALL, EFFECT_VULN_ALL,
    EFFECT_DRAW, EFFECT_ENERGY, EFFECT_LIFESTEAL, EFFECT_SELF_DAMAGE,
}

TARGET_SELF = "self"
TARGET_ENEMY = "enemy"
TARGET_ALL_ENEMIES = "all_enemies"
TARGET_RANDOM_ENEMY = "random_enemy"


_ZERO_VALUE_EFFECTS = {
    EFFECT_LIFESTEAL, EFFECT_PIERCE, EFFECT_DOUBLE_HIT, EFFECT_ECHO,
    EFFECT_SILENCE, EFFECT_CLEAR_BLOCK, EFFECT_IMMUNE, EFFECT_EXECUTE,
    EFFECT_RANDOM_HIT, EFFECT_STEAL_BLOCK, EFFECT_STEAL_STRENGTH,
}


def collect_card_bonuses(card) -> list[dict]:
    """Собрать все бонусы карты из bonuses[], effect/effect2 и полей draw/energy и т.д."""
    bonuses: list[dict] = []
    seen: set[tuple] = set()

    def add(effect_id: str, value: int, target: str = TARGET_ENEMY):
        if not effect_id:
            return
        if value == 0 and effect_id not in _ZERO_VALUE_EFFECTS:
            return
        key = (effect_id, value, target)
        if key in seen:
            return
        seen.add(key)
        bonuses.append({"id": effect_id, "value": value, "target": target})

    for entry in getattr(card, "bonuses", None) or []:
        add(entry.get("id", ""), int(entry.get("value", 0)), entry.get("target", TARGET_ENEMY))

    if card.effect:
        add(card.effect, card.effect_value, TARGET_ENEMY)
    if card.effect2:
        add(card.effect2, card.effect2_value, TARGET_ENEMY)

    if card.draw > 0:
        add(EFFECT_DRAW, card.draw, TARGET_SELF)
    if card.energy_gain > 0:
        add(EFFECT_ENERGY, card.energy_gain, TARGET_SELF)
    if card.self_damage > 0:
        add(EFFECT_SELF_DAMAGE, card.self_damage, TARGET_SELF)
    if card.lifesteal:
        add(EFFECT_LIFESTEAL, 1, TARGET_SELF)

    for field, effect_id in (
        ("discard_cost", None),
        ("discard_reward", None),
    ):
        pass

    dc = getattr(card, "discard_cost", 0) or 0
    dr = getattr(card, "discard_reward", None)
    drv = getattr(card, "discard_reward_value", 0) or 0
    if dc > 0 and dr:
        add(dr, drv if drv else dc, TARGET_SELF)
        bonuses[-1]["discard_cost"] = dc

    return bonuses


def _targets(combat: CombatManager, target: str, enemy: Enemy | None) -> list[Enemy]:
    living = combat.encounter.get_living_enemies()
    if target == TARGET_ALL_ENEMIES:
        return living[:]
    if target == TARGET_RANDOM_ENEMY and living:
        return [random.choice(living)]
    if enemy and enemy.is_alive():
        return [enemy]
    if living:
        return [living[0]]
    return []


def _discard_from_hand(combat: CombatManager, count: int, messages: list[str]) -> int:
    """Сбросить до count случайных карт из руки (не включая только что сыгранную)."""
    hand = combat.player.hand.cards
    if not hand or count <= 0:
        return 0
    n = min(count, len(hand))
    indices = random.sample(range(len(hand)), n)
    discarded = []
    for idx in sorted(indices, reverse=True):
        discarded.append(combat.player.hand.remove(idx))
    for c in discarded:
        combat.player.deck.add_to_discard(c)
    names = ", ".join(c.name for c in discarded)
    messages.append(f"Сброшено карт: {n} ({names})")
    return n


def apply_enemy_effect(enemy: Enemy, effect_id: str, value: int, messages: list[str]):
    if effect_id == EFFECT_VULNERABLE:
        enemy.apply_vulnerable(value)
        messages.append(f"{enemy.name}: уязвимость {value}")
    elif effect_id == EFFECT_WEAK:
        enemy.apply_weak(value)
        messages.append(f"{enemy.name}: слабость {value}")
    elif effect_id == EFFECT_STUN:
        enemy.stun_turns = max(enemy.stun_turns, value)
        messages.append(f"{enemy.name}: оглушён на {value} ход(ов)!")
    elif effect_id == EFFECT_FREEZE:
        enemy.stun_turns = max(enemy.stun_turns, value)
        enemy.block = 0
        messages.append(f"{enemy.name}: заморожен! Броня снята.")
    elif effect_id == EFFECT_POISON:
        enemy.poison += value
        messages.append(f"{enemy.name}: яд +{value}")
    elif effect_id == EFFECT_BLEED:
        enemy.bleed += value
        messages.append(f"{enemy.name}: кровотечение +{value}")
    elif effect_id == EFFECT_BURN:
        enemy.burn += value
        messages.append(f"{enemy.name}: горение +{value}")
    elif effect_id == EFFECT_MARK:
        enemy.marked += value
        messages.append(f"{enemy.name}: метка +{value} (бонусный урон)")
    elif effect_id == EFFECT_BLIND:
        enemy.blind_turns = max(enemy.blind_turns, value)
        messages.append(f"{enemy.name}: ослеплён на {value} ход(ов)!")
    elif effect_id == EFFECT_SLOW:
        enemy.slow_turns = max(enemy.slow_turns, value)
        enemy.slow_amount = max(enemy.slow_amount, value)
        messages.append(f"{enemy.name}: замедление −{value} силы")
    elif effect_id == EFFECT_SILENCE:
        removed = enemy.strength
        enemy.strength = 0
        messages.append(f"{enemy.name}: разоружён! Снято {removed} силы.")
    elif effect_id == EFFECT_STEAL_BLOCK:
        stolen = enemy.block
        enemy.block = 0
        messages.append(f"У {enemy.name} украдено {stolen} брони!")
        return stolen
    elif effect_id == EFFECT_STEAL_STRENGTH:
        stolen = enemy.strength
        enemy.strength = 0
        messages.append(f"У {enemy.name} украдено {stolen} силы!")
        return stolen
    elif effect_id == EFFECT_CLEAR_BLOCK:
        cleared = enemy.block
        enemy.block = 0
        messages.append(f"{enemy.name}: броня {cleared} снята!")
    return 0


def apply_self_effect(combat: CombatManager, effect_id: str, value: int, messages: list[str]):
    player = combat.player
    if effect_id == EFFECT_STRENGTH:
        player.strength += value
        messages.append(f"+{value} силы!")
    elif effect_id == EFFECT_METALLICIZE:
        player.metallicize += value
        messages.append(f"Металлизация +{value}!")
    elif effect_id == EFFECT_FRAIL:
        player.apply_frail(value)
        messages.append(f"Хрупкость на {value} ход(ов)!")
    elif effect_id == EFFECT_END_TURN_DRAW:
        player.end_turn_draw += value
        messages.append(f"В конце хода: +{value} карт")
    elif effect_id == EFFECT_END_TURN_BLOCK:
        player.end_turn_block += value
        messages.append(f"В конце хода: +{value} брони")
    elif effect_id == EFFECT_END_TURN_HEAL:
        player.end_turn_heal += value
        messages.append(f"В конце хода: +{value} HP")
    elif effect_id == EFFECT_NEXT_TURN_ENERGY:
        player.next_turn_energy += value
        messages.append(f"Следующий ход: +{value} энергии")
    elif effect_id == EFFECT_THORNS:
        player.thorns += value
        messages.append(f"Шипы +{value}!")
    elif effect_id == EFFECT_DEXTERITY:
        player.dexterity += value
        messages.append(f"Ловкость +{value}!")
    elif effect_id == EFFECT_HEAL:
        player.heal(value)
        messages.append(f"Исцеление +{value} HP!")
    elif effect_id == EFFECT_REGEN:
        player.regen += value
        messages.append(f"Регенерация +{value}/ход")
    elif effect_id == EFFECT_IMMUNE:
        player.immune_turns = max(player.immune_turns, value)
        messages.append(f"Иммунитет к дебафам {value} ход(ов)!")
    elif effect_id == EFFECT_REFLECT:
        player.reflect += value
        messages.append(f"Отражение +{value}!")
    elif effect_id == EFFECT_RAGE:
        player.rage_stacks += value
        messages.append(f"Ярость +{value} (сила при уроне)!")
    elif effect_id == EFFECT_CHANNEL:
        player.channel_energy += value
        messages.append(f"Накоплено {value} энергии!")
    elif effect_id == EFFECT_DRAW:
        if not player.turn_draw_blocked:
            drawn = player.deck.draw(value)
            for c in drawn:
                if not player.hand.add(c):
                    messages.append("Рука полна — карта сгорела!")
            messages.append(f"Взято карт: {len(drawn)}")
        else:
            messages.append("Нельзя брать карты в этот ход!")
    elif effect_id == EFFECT_ENERGY:
        player.gain_energy(value)
        messages.append(f"+{value} энергии!")
    elif effect_id == EFFECT_SELF_DAMAGE:
        dmg = player.take_damage(value)
        messages.append(f"Вы получаете {value} урона ({dmg} прошло)!")
        if player.rage_stacks > 0:
            player.strength += player.rage_stacks
            messages.append(f"Ярость: +{player.rage_stacks} силы!")


def apply_discard_reward(combat: CombatManager, effect_id: str, value: int, count: int, messages: list[str]):
    """Бонус за сброшенные карты."""
    player = combat.player
    total = value * count if value else count
    if effect_id == EFFECT_DISCARD_BLOCK:
        player.gain_block(total)
        messages.append(f"За сброс: +{total} брони!")
    elif effect_id == EFFECT_DISCARD_DAMAGE:
        living = combat.encounter.get_living_enemies()
        if living:
            enemy = living[0]
            dealt = enemy.take_damage(total)
            messages.append(f"За сброс: {total} урона → {enemy.name} ({dealt} прошло)")
    elif effect_id == EFFECT_DISCARD_DRAW:
        drawn = player.deck.draw(total)
        for c in drawn:
            if not player.hand.add(c):
                messages.append("Рука полна!")
        messages.append(f"За сброс: взято {len(drawn)} карт")
    elif effect_id == EFFECT_DISCARD_ENERGY:
        player.gain_energy(total)
        messages.append(f"За сброс: +{total} энергии!")
    elif effect_id == EFFECT_DISCARD_STRENGTH:
        player.strength += total
        messages.append(f"За сброс: +{total} силы!")
    elif effect_id == EFFECT_DISCARD_HEAL:
        player.heal(total)
        messages.append(f"За сброс: +{total} HP!")


def apply_on_play_bonuses(combat: CombatManager, card, target_enemy, messages: list[str]):
    """Применить все бонусы карты при розыгрыше."""
    bonuses = collect_card_bonuses(card)
    player = combat.player
    living = combat.encounter.get_living_enemies()

    for bonus in bonuses:
        effect_id = bonus["id"]
        value = bonus.get("value", 0)
        target = bonus.get("target", TARGET_ENEMY)
        discard_cost = bonus.get("discard_cost", 0)

        if discard_cost > 0:
            n = _discard_from_hand(combat, discard_cost, messages)
            if n > 0:
                apply_discard_reward(combat, effect_id, value, n, messages)
            continue

        if effect_id in (EFFECT_VULNERABLE, EFFECT_WEAK, EFFECT_STUN, EFFECT_FREEZE,
                         EFFECT_POISON, EFFECT_BLEED, EFFECT_BURN, EFFECT_MARK,
                         EFFECT_BLIND, EFFECT_SLOW, EFFECT_SILENCE, EFFECT_CLEAR_BLOCK):
            for enemy in _targets(combat, target, _pick_enemy(combat, target_enemy)):
                apply_enemy_effect(enemy, effect_id, value, messages)

        elif effect_id == EFFECT_STEAL_BLOCK:
            total = 0
            for enemy in _targets(combat, target, _pick_enemy(combat, target_enemy)):
                stolen = apply_enemy_effect(enemy, effect_id, value, messages)
                if isinstance(stolen, int):
                    total += stolen
            if total:
                player.gain_block(total)
                messages.append(f"Получено {total} брони!")

        elif effect_id == EFFECT_STEAL_STRENGTH:
            total = 0
            for enemy in _targets(combat, target, _pick_enemy(combat, target_enemy)):
                stolen = apply_enemy_effect(enemy, effect_id, value, messages)
                if isinstance(stolen, int):
                    total += stolen
            if total:
                player.strength += total
                messages.append(f"Получено {total} силы!")

        elif effect_id == EFFECT_WEAKEN_ALL:
            for enemy in living:
                enemy.apply_weak(value)
            messages.append(f"Все враги: слабость {value}")

        elif effect_id == EFFECT_VULN_ALL:
            for enemy in living:
                enemy.apply_vulnerable(value)
            messages.append(f"Все враги: уязвимость {value}")

        elif effect_id in (EFFECT_STUN, EFFECT_FREEZE, EFFECT_POISON, EFFECT_BLEED, EFFECT_BURN,
                           EFFECT_MARK, EFFECT_BLIND, EFFECT_SLOW, EFFECT_SILENCE, EFFECT_CLEAR_BLOCK,
                           EFFECT_VULNERABLE, EFFECT_WEAK) and target == TARGET_ALL_ENEMIES:
            for enemy in living:
                apply_enemy_effect(enemy, effect_id, value, messages)

        elif effect_id == EFFECT_SHIELD_ALLY:
            player.gain_block(value)
            messages.append(f"Щит союзника: +{value} брони")

        elif effect_id in (EFFECT_STRENGTH, EFFECT_METALLICIZE, EFFECT_FRAIL, EFFECT_END_TURN_DRAW,
                           EFFECT_END_TURN_BLOCK, EFFECT_END_TURN_HEAL, EFFECT_NEXT_TURN_ENERGY,
                           EFFECT_THORNS, EFFECT_DEXTERITY, EFFECT_HEAL, EFFECT_REGEN,
                           EFFECT_IMMUNE, EFFECT_REFLECT, EFFECT_RAGE, EFFECT_CHANNEL,
                           EFFECT_DRAW, EFFECT_ENERGY, EFFECT_SELF_DAMAGE):
            apply_self_effect(combat, effect_id, value, messages)


def _pick_enemy(combat: CombatManager, target_enemy_index: int | None):
    living = combat.encounter.get_living_enemies()
    if target_enemy_index is not None and target_enemy_index < len(living):
        return living[target_enemy_index]
    return living[0] if living else None


def modify_attack_damage(combat: CombatManager, base_damage: int, enemy: Enemy, card) -> int:
    """Модификаторы урона от эффектов карты."""
    damage = base_damage
    bonuses = collect_card_bonuses(card)

    if any(b["id"] == EFFECT_EXECUTE for b in bonuses):
        threshold = max(1, enemy.max_hp // 4)
        if enemy.hp <= threshold:
            damage = int(damage * 1.5)
    if any(b["id"] == EFFECT_RANDOM_HIT for b in bonuses):
        spread = max(2, damage // 3)
        damage = max(1, damage + random.randint(-spread, spread))
    if enemy.marked > 0:
        bonus = enemy.marked
        damage += bonus
        enemy.marked = max(0, enemy.marked - bonus)
    return max(0, damage)


def should_pierce(card) -> bool:
    return any(b["id"] == EFFECT_PIERCE for b in collect_card_bonuses(card))


def should_double_hit(card) -> bool:
    return any(b["id"] == EFFECT_DOUBLE_HIT for b in collect_card_bonuses(card))


def should_lifesteal(card) -> bool:
    return card.lifesteal or any(b["id"] == EFFECT_LIFESTEAL for b in collect_card_bonuses(card))


def should_echo(card) -> bool:
    return any(b["id"] == EFFECT_ECHO for b in collect_card_bonuses(card))


def process_player_end_turn(combat: CombatManager, messages: list[str]):
    """Эффекты в конце хода игрока."""
    player = combat.player
    if player.end_turn_draw > 0 and not player.turn_draw_blocked:
        drawn = player.deck.draw(player.end_turn_draw)
        for c in drawn:
            if not player.hand.add(c):
                messages.append("Рука полна — карта сгорела!")
        messages.append(f"Конец хода: взято {len(drawn)} карт")
    if player.end_turn_block > 0:
        player.gain_block(player.end_turn_block)
        messages.append(f"Конец хода: +{player.end_turn_block} брони")
    if player.end_turn_heal > 0:
        player.heal(player.end_turn_heal)
        messages.append(f"Конец хода: +{player.end_turn_heal} HP")
    player.end_turn_draw = 0
    player.end_turn_block = 0
    player.end_turn_heal = 0


def process_player_start_turn(combat: CombatManager, messages: list[str]):
    """Эффекты в начале хода игрока."""
    player = combat.player
    if player.next_turn_energy > 0:
        player.gain_energy(player.next_turn_energy)
        messages.append(f"Бонус энергии: +{player.next_turn_energy}")
        player.next_turn_energy = 0
    if player.regen > 0:
        player.heal(player.regen)
        messages.append(f"Регенерация: +{player.regen} HP")
    if player.channel_energy > 0:
        player.gain_energy(player.channel_energy)
        messages.append(f"Высвобождено {player.channel_energy} энергии!")
        player.channel_energy = 0


def process_enemy_turn_start(enemy: Enemy, messages: list[str]):
    """DoT и статусы в начале хода врага."""
    if enemy.poison > 0:
        dealt = enemy.take_damage(enemy.poison, ignore_block=True)
        messages.append(f"{enemy.name}: яд {enemy.poison} ({dealt} прошло)")
    if enemy.burn > 0:
        dealt = enemy.take_damage(enemy.burn, ignore_block=True)
        messages.append(f"{enemy.name}: горение {enemy.burn} ({dealt} прошло)")
