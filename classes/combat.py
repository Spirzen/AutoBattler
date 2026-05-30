import random

import locale as loc

from classes.enemy import Encounter, create_combat_encounter

from classes.relic import apply_relic_on_combat_start, apply_relic_on_combat_end

from classes.card_effects import (

    apply_on_play_bonuses,

    modify_attack_damage,

    should_pierce,

    should_double_hit,

    should_lifesteal,

    should_echo,

    process_player_end_turn,

    process_player_start_turn,

)

import settings





class CombatManager:

    """Пошаговый бой в стиле Hearthstone."""



    STATE_PLAYER_TURN = "player_turn"

    STATE_ENEMY_TURN = "enemy_turn"

    STATE_VICTORY = "victory"

    STATE_DEFEAT = "defeat"



    def __init__(self, player, encounter: Encounter):

        self.player = player

        self.encounter = encounter

        self.state = self.STATE_PLAYER_TURN

        self.turn = 0

        self.log: list[str] = []

        self.selected_card_index: int | None = None

        self.selected_enemy_index: int | None = None

        self.combat_over = False

        self.victory = False

        self.gold_reward = 0

        self._init_combat()



    def _init_combat(self):

        self.player.reset_combat()

        for relic in self.player.relics:

            apply_relic_on_combat_start(self.player, relic)



        extra_draw = sum(r.value for r in self.player.relics if r.effect == "extra_draw")

        drawn = self.player.deck.draw(settings.STARTING_HAND + extra_draw)

        for card in drawn:

            self.player.hand.add(card)



        for relic in self.player.relics:

            if relic.effect == "start_vulnerable":

                for enemy in self.encounter.get_living_enemies():

                    enemy.apply_vulnerable(relic.value)



        for relic in self.player.relics:

            if relic.effect == "extra_energy":

                for enemy in self.encounter.get_living_enemies():

                    enemy.strength += relic.value



        self.turn = 1

        self.log.append(loc.COMBAT_STARTED)

        self._add_log(f"{loc.COMBAT_TURN} {self.turn}{loc.COMBAT_YOUR_TURN}")



    def _add_log(self, msg: str):

        self.log.append(msg)

        if len(self.log) > 8:

            self.log = self.log[-8:]



    def can_play_card(self, card_index: int) -> bool:

        if self.state != self.STATE_PLAYER_TURN:

            return False

        if card_index < 0 or card_index >= len(self.player.hand):

            return False

        return self.player.energy >= self.player.hand.cards[card_index].cost

    def card_needs_target(self, card) -> bool:
        living = self.encounter.get_living_enemies()
        return (
            card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE, settings.CARD_DEBUFF)
            and not card.aoe
            and len(living) > 0
        )

    def resolve_target_index(self, card, target_enemy_index: int | None) -> int | None:
        if not self.card_needs_target(card):
            return target_enemy_index
        living = self.encounter.get_living_enemies()
        if not living:
            return None
        if target_enemy_index is not None and 0 <= target_enemy_index < len(living):
            return target_enemy_index
        if len(living) == 1:
            return 0
        return None

    def play_card(self, card_index: int, target_enemy_index: int | None = None) -> bool:
        if not self.can_play_card(card_index):
            return False
        card = self.player.hand.cards[card_index]
        target = self.resolve_target_index(card, target_enemy_index)
        if self.card_needs_target(card) and target is None:
            return False

        if not self.player.spend_energy(card.cost):

            return False

        card = self.player.hand.remove(card_index)

        for msg in self._resolve_card(card, target):

            self._add_log(msg)

        self.player.deck.add_to_discard(card)

        if self.encounter.all_dead():

            self._end_combat_victory()

        return True



    def _deal_damage_to_enemy(self, enemy, base_dmg: int, card, messages: list[str]) -> int:

        dmg = modify_attack_damage(self, base_dmg, enemy, card)

        if should_pierce(card):

            enemy.hp = max(0, enemy.hp - dmg)

            if enemy.hp <= 0:

                enemy.alive = False

            dealt = dmg

            messages.append(f"{card.name}: {dmg} пробивного урона → {enemy.name}")

        else:

            dealt = enemy.take_damage(dmg)

            messages.append(f"{card.name}: {dmg} урона → {enemy.name} ({dealt} прошло)")

        return dealt



    def _resolve_card(self, card, target_enemy_index: int | None) -> list[str]:

        messages = []

        living = self.encounter.get_living_enemies()



        if card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE, settings.CARD_DEBUFF) or card.block > 0:

            if card.aoe:

                targets = living[:]

            elif target_enemy_index is not None and target_enemy_index < len(living):

                targets = [living[target_enemy_index]]

            elif living:

                targets = [living[0]]

            else:

                targets = []



            if card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE):

                total_lifesteal = 0

                hits = 2 if should_double_hit(card) else 1

                per_hit = max(1, card.value // hits) if should_double_hit(card) else card.value

                for _ in range(hits):

                    for enemy in targets:

                        base = self.player.get_attack_damage(per_hit, card.strength_mult)

                        dealt = self._deal_damage_to_enemy(enemy, base, card, messages)

                        if should_lifesteal(card):

                            total_lifesteal += dealt

                if total_lifesteal > 0:

                    self.player.heal(total_lifesteal)

                    messages.append(f"Исцеление +{total_lifesteal}!")

                if card.type == settings.CARD_CREATURE and card.health > 0:

                    self.player.gain_block(card.health)

                    messages.append(f"Существо даёт {card.health} брони!")



            if card.block > 0 and card.type != settings.CARD_CREATURE:

                self.player.gain_block(card.block)

                messages.append(f"+{card.block} брони!")



        if card.type == settings.CARD_BLOCK:

            self.player.gain_block(card.value)

            messages.append(f"+{card.value} брони!")



        if card.type == settings.CARD_DEBUFF and card.aoe and not card.bonuses:
            for enemy in living:
                if card.effect == "vulnerable":
                    enemy.apply_vulnerable(card.effect_value)
                if card.effect2 == "weak":
                    enemy.apply_weak(card.effect2_value)
            messages.append("Ослабление всех врагов!")
        else:
            apply_on_play_bonuses(self, card, target_enemy_index, messages)



        if should_echo(card) and card.type in (settings.CARD_ATTACK, settings.CARD_CREATURE):

            messages.append("Эхо — повтор эффекта!")

            if card.aoe:

                targets = living[:]

            elif target_enemy_index is not None and target_enemy_index < len(living):

                targets = [living[target_enemy_index]]

            elif living:

                targets = [living[0]]

            else:

                targets = []

            for enemy in targets:

                base = self.player.get_attack_damage(max(1, card.value // 2), card.strength_mult)

                self._deal_damage_to_enemy(enemy, base, card, messages)



        return messages



    def end_player_turn(self):

        if self.state != self.STATE_PLAYER_TURN:

            return

        end_msgs = []

        process_player_end_turn(self, end_msgs)

        for msg in end_msgs:

            self._add_log(msg)

        self.player.end_turn()

        self.state = self.STATE_ENEMY_TURN

        self._add_log(loc.COMBAT_END_YOUR_TURN)

        if not self.player.is_alive():

            self._end_combat_defeat()

            return

        self._enemy_turn()



    def _enemy_turn(self):

        for enemy in self.encounter.get_living_enemies():

            if not self.player.is_alive():

                break

            for msg in enemy.execute_intent(self.player):

                self._add_log(msg)

            if self.player.thorns > 0 and enemy.is_alive():

                enemy.take_damage(self.player.thorns)

                self._add_log(f"Шипы: {self.player.thorns} → {enemy.name}")



        if self.encounter.all_dead():

            self._end_combat_victory()

            return

        if not self.player.is_alive():

            self._end_combat_defeat()

            return



        self.turn += 1

        start_msgs = []

        process_player_start_turn(self, start_msgs)

        for msg in start_msgs:

            self._add_log(msg)

        self.player.start_turn()

        drawn = self.player.deck.draw(settings.DRAW_PER_TURN)

        for card in drawn:

            if not self.player.hand.add(card):

                self._add_log(loc.COMBAT_HAND_FULL)

        if any(r.effect == "energy_every_n" for r in self.player.relics) and self.turn % 3 == 0:

            self.player.gain_energy(1)

            self._add_log("Счастливый цветок: +1 энергия!")

        self.state = self.STATE_PLAYER_TURN

        self._add_log(f"{loc.COMBAT_TURN} {self.turn}{loc.COMBAT_YOUR_TURN}")



    def _end_combat_victory(self):

        self.state = self.STATE_VICTORY

        self.combat_over = True

        self.victory = True

        self.gold_reward = random.randint(10, 25)

        if any(e.id in ("gremlin_nob", "sentry") for e in self.encounter.enemies):

            self.gold_reward += 15

        if any(e.id in ("hexaghost", "slime_boss", "guardian") for e in self.encounter.enemies):

            self.gold_reward += 50

        self.player.gold += self.gold_reward

        for relic in self.player.relics:

            apply_relic_on_combat_end(self.player, relic)

        self._add_log(f"Победа! +{self.gold_reward} золота.")



    def _end_combat_defeat(self):

        self.state = self.STATE_DEFEAT

        self.combat_over = True

        self.victory = False

        self._add_log(loc.COMBAT_DEFEATED)



    def select_card(self, index: int):

        if 0 <= index < len(self.player.hand):

            self.selected_card_index = index if self.selected_card_index != index else None



    def select_enemy(self, index: int):

        living = self.encounter.get_living_enemies()

        if 0 <= index < len(living):

            self.selected_enemy_index = index if self.selected_enemy_index != index else None

