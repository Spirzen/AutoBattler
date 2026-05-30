"""Тексты карт: механика для подсказок и подписи бонусов."""

import settings
import locale as loc

BONUS_LABELS = {
    "vulnerable": "Уязвимость",
    "weak": "Слабость",
    "strength": "Сила",
    "metallicize": "Металлизация",
    "stun": "Оглушение",
    "freeze": "Заморозка",
    "poison": "Яд",
    "bleed": "Кровотечение",
    "burn": "Горение",
    "mark": "Метка",
    "blind": "Ослепление",
    "slow": "Замедление",
    "silence": "Разоружение",
    "frail": "Хрупкость",
    "end_turn_draw": "Добор в конце хода",
    "end_turn_block": "Броня в конце хода",
    "end_turn_heal": "Лечение в конце хода",
    "next_turn_energy": "Энергия на след. ход",
    "thorns": "Шипы",
    "dexterity": "Ловкость",
    "heal": "Исцеление",
    "pierce": "Пробивание брони",
    "execute": "Казнь (×1.5 по раненым)",
    "steal_block": "Кража брони",
    "steal_strength": "Кража силы",
    "clear_block": "Снятие брони",
    "double_hit": "Двойной удар",
    "random_hit": "Случайный урон",
    "discard_block": "Броня за сброс",
    "discard_damage": "Урон за сброс",
    "discard_draw": "Добор за сброс",
    "discard_energy": "Энергия за сброс",
    "discard_strength": "Сила за сброс",
    "discard_heal": "Лечение за сброс",
    "channel": "Накопление энергии",
    "regen": "Регенерация",
    "immune": "Иммунитет к дебафам",
    "reflect": "Отражение урона",
    "rage": "Ярость",
    "echo": "Эхо-удар",
    "weaken_all": "Слабость всем",
    "vuln_all": "Уязвимость всем",
    "draw": "Добор",
    "energy": "Энергия",
    "lifesteal": "Вампиризм",
    "self_damage": "Урон себе",
}

RARITY_LABELS = {
    "basic": "Базовая",
    "common": "Обычная",
    "uncommon": "Необычная",
    "rare": "Редкая",
    "custom": "Своя",
}


def _bonus_line(bonus: dict) -> str:
    bid = bonus.get("id", "")
    val = bonus.get("value", 0)
    label = BONUS_LABELS.get(bid, bid)
    target = bonus.get("target", "enemy")
    if bid in ("pierce", "double_hit", "echo", "execute", "silence", "clear_block", "random_hit",
               "steal_block", "steal_strength", "lifesteal"):
        prefix = "→ все враги" if target == "all_enemies" else "→ враг"
        return f"• {label} {prefix}"
    if target == "self":
        return f"• {label} +{val}" if val else f"• {label}"
    if target == "all_enemies":
        return f"• {label} {val} всем врагам"
    if val:
        return f"• {label} {val}"
    return f"• {label}"


def build_mechanical_lines(card) -> list[str]:
    """Строки механики для подсказки."""
    lines: list[str] = []

    if card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE) and card.value > 0:
        dmg = f"• Урон: {card.value}"
        if getattr(card, "aoe", False):
            dmg += " (всем врагам)"
        if card.strength_mult and card.strength_mult > 1:
            dmg += f", сила ×{card.strength_mult}"
        lines.append(dmg)

    if card.type == settings.CARD_BLOCK and card.value > 0:
        lines.append(f"• Броня: {card.value}")
    elif getattr(card, "block", 0) > 0:
        lines.append(f"• Броня: {card.block}")

    if card.type == settings.CARD_CREATURE and getattr(card, "health", 0) > 0:
        lines.append(f"• Здоровье существа: {card.health}")

    if card.draw > 0:
        lines.append(f"• Взять {card.draw} карт(ы)")
    if card.energy_gain > 0:
        lines.append(f"• +{card.energy_gain} энергии")
    if card.self_damage > 0:
        lines.append(f"• −{card.self_damage} HP себе")

    if card.effect:
        el = BONUS_LABELS.get(card.effect, card.effect)
        if card.effect_value:
            lines.append(f"• {el} {card.effect_value}")
        else:
            lines.append(f"• {el}")
    if card.effect2:
        el = BONUS_LABELS.get(card.effect2, card.effect2)
        if card.effect2_value:
            lines.append(f"• {el} {card.effect2_value}")

    for bonus in getattr(card, "bonuses", None) or []:
        line = _bonus_line(bonus)
        if line not in lines:
            lines.append(line)

    dc = getattr(card, "discard_cost", 0) or 0
    if dc > 0:
        lines.append(f"• Сбрось {dc} карт(ы) для бонуса")

    if card.lifesteal and not any("Вампиризм" in l for l in lines):
        lines.append("• Вампиризм (лечение = урон)")

    kind = loc.CARD_KIND_LABELS.get(getattr(card, "kind", ""), "")
    ctype = loc.CARD_TYPE_LABELS.get(card.type, card.type)
    if kind:
        lines.insert(0, f"{kind} · {ctype}")
    else:
        lines.insert(0, ctype)

    return lines


def build_tooltip_lines(card, player_energy: int | None = None) -> list[str]:
    """Полная подсказка: название, редкость, механика, описание."""
    lines: list[str] = []
    rarity = RARITY_LABELS.get(card.rarity, card.rarity)
    lines.append(f"{card.name}  [{rarity}]")
    lines.append(f"Стоимость: {card.cost} ⚡")

    if player_energy is not None and card.cost > player_energy:
        lines.append(f"⚠ Нужно {card.cost - player_energy} энергии ещё")

    lines.append("—")
    lines.extend(build_mechanical_lines(card))

    if card.description:
        lines.append("—")
        lines.append(f"«{card.description}»")

    return lines
