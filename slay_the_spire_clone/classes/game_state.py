import json
import os
import random

import locale as loc
import settings
from classes.card import Card
from classes.relic import Relic, get_starter_relic
from classes.player import Player
from classes.map import GameMap


class SaveSystem:
    """Persistent progression between runs."""

    def __init__(self, save_path: str = "save_data.json"):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.save_path = os.path.join(base, save_path)
        self.data = self._default_data()
        self.load()

    def _default_data(self) -> dict:
        return {
            "total_runs": 0,
            "total_wins": 0,
            "total_kills": 0,
            "unlocked_cards": [],
            "unlocked_relics": [],
            "best_floor": 0,
            "achievements": [],
        }

    def load(self):
        if os.path.exists(self.save_path):
            try:
                with open(self.save_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    self.data.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self):
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except IOError:
            pass

    def record_run_end(self, floor_reached: int, won: bool, kills: int):
        self.data["total_runs"] += 1
        if won:
            self.data["total_wins"] += 1
        self.data["total_kills"] += kills
        self.data["best_floor"] = max(self.data["best_floor"], floor_reached)
        self.save()

    def unlock_card(self, card_id: str):
        if card_id not in self.data["unlocked_cards"]:
            self.data["unlocked_cards"].append(card_id)
            self.save()

    def unlock_relic(self, relic_id: str):
        if relic_id not in self.data["unlocked_relics"]:
            self.data["unlocked_relics"].append(relic_id)
            self.save()

    def is_card_unlocked(self, card_id: str) -> bool:
        return card_id in self.data["unlocked_cards"] or len(self.data["unlocked_cards"]) == 0

    @property
    def stats_text(self) -> list[str]:
        d = self.data
        return [
            f"{loc.STAT_RUNS}: {d['total_runs']}",
            f"{loc.STAT_WINS}: {d['total_wins']}",
            f"{loc.STAT_BEST_FLOOR}: {d['best_floor']}",
            f"{loc.STAT_KILLS}: {d['total_kills']}",
            f"{loc.STAT_CARDS}: {len(d['unlocked_cards'])}",
            f"{loc.STAT_RELICS}: {len(d['unlocked_relics'])}",
        ]


class RunState:
    """State for a single roguelike run."""

    SCREEN_MENU = "menu"
    SCREEN_MAP = "map"
    SCREEN_COMBAT = "combat"
    SCREEN_REWARD = "reward"
    SCREEN_SHOP = "shop"
    SCREEN_REST = "rest"
    SCREEN_EVENT = "event"
    SCREEN_TREASURE = "treasure"
    SCREEN_GAME_OVER = "game_over"
    SCREEN_VICTORY = "victory"
    SCREEN_CARD_EDITOR = "card_editor"

    def __init__(self, save_system: SaveSystem):
        self.save = save_system
        self.screen = self.SCREEN_MENU
        self.player = Player()
        self.game_map: GameMap | None = None
        self.combat = None
        self.reward_cards: list[Card] = []
        self.shop_cards: list[Card] = []
        self.shop_relics: list[Relic] = []
        self.treasure_relics: list[Relic] = []
        self.kills = 0
        self.event_message = ""
        self.pending_node = None

    def start_new_run(self):
        self.player = Player()
        starter = get_starter_relic()
        self.player.relics.append(starter)
        self.game_map = GameMap()
        self.combat = None
        self.kills = 0
        self.screen = self.SCREEN_MAP

    def enter_node(self, node):
        from classes.enemy import create_combat_encounter
        from classes.card import get_reward_cards, get_shop_cards
        from classes.relic import get_random_relics, get_shop_discount

        self.pending_node = node
        ntype = node.type

        if ntype in (settings.NODE_COMBAT, settings.NODE_ELITE, settings.NODE_BOSS):
            is_elite = ntype == settings.NODE_ELITE
            is_boss = ntype == settings.NODE_BOSS
            floor = node.floor if node else 0
            encounter = create_combat_encounter(is_elite, is_boss, floor=floor)
            from classes.combat import CombatManager
            self.combat = CombatManager(self.player, encounter)
            self.screen = self.SCREEN_COMBAT
        elif ntype == settings.NODE_REST:
            self.screen = self.SCREEN_REST
        elif ntype == settings.NODE_SHOP:
            self.shop_cards = get_shop_cards(5)
            self.shop_relics = get_random_relics(2)
            self.screen = self.SCREEN_SHOP
        elif ntype == settings.NODE_TREASURE:
            from classes.relic import get_random_relics
            self.treasure_relics = get_random_relics(3)
            self.screen = self.SCREEN_TREASURE
        elif ntype == settings.NODE_EVENT:
            self._trigger_event()
            self.screen = self.SCREEN_EVENT

    def _trigger_event(self):
        import random
        idx = random.randint(0, len(loc.EVENTS) - 1)
        self.event_message = loc.EVENTS[idx]
        [self._event_heal_15, self._event_gold_30, self._event_risky_path, self._event_max_hp, self._event_trap][idx]()

    def _event_heal_15(self):
        self.player.heal(15)

    def _event_gold_30(self):
        self.player.gold += 30

    def _event_risky_path(self):
        self.player.take_damage(8)
        self.player.gold += 50

    def _event_max_hp(self):
        self.player.max_hp += 1
        self.player.hp += 1

    def _event_trap(self):
        self.player.take_damage(12)

    def on_combat_victory(self):
        from classes.card import get_reward_cards
        self.kills += len(self.combat.encounter.enemies)
        self.reward_cards = get_reward_cards(3)
        self.screen = self.SCREEN_REWARD

    def on_combat_defeat(self):
        floor, _ = self.game_map.get_floor_progress() if self.game_map else (0, 15)
        self.save.record_run_end(floor, False, self.kills)
        self.screen = self.SCREEN_GAME_OVER

    def pick_reward_card(self, index: int):
        if 0 <= index < len(self.reward_cards):
            self.player.add_card_to_deck(self.reward_cards[index])
            self.save.unlock_card(self.reward_cards[index].id)
        self._complete_node()

    def skip_reward(self):
        self._complete_node()

    def pick_treasure_relic(self, index: int):
        if 0 <= index < len(self.treasure_relics):
            self.player.relics.append(self.treasure_relics[index])
            self.save.unlock_relic(self.treasure_relics[index].id)
        self._complete_node()

    def rest_heal(self):
        heal = self.player.max_hp // 4
        self.player.heal(heal)
        self._complete_node()

    def rest_upgrade(self):
        self._complete_node()

    def buy_shop_card(self, index: int):
        from classes.relic import get_shop_discount
        if 0 <= index < len(self.shop_cards):
            card = self.shop_cards[index]
            discount = get_shop_discount(self.player.relics)
            price = int(50 * (1 - discount))
            if self.player.gold >= price:
                self.player.gold -= price
                self.player.add_card_to_deck(card)
                self.shop_cards.pop(index)

    def remove_shop_card(self, index: int):
        from classes.relic import get_shop_discount
        all_cards = self.player.deck.get_all_cards()
        if 0 <= index < len(all_cards):
            discount = get_shop_discount(self.player.relics)
            price = int(75 * (1 - discount))
            if self.player.gold >= price:
                self.player.gold -= price
                card = all_cards[index]
                self.player.remove_card_from_deck(card)

    def buy_shop_relic(self, index: int):
        from classes.relic import get_shop_discount
        if 0 <= index < len(self.shop_relics):
            relic = self.shop_relics[index]
            discount = get_shop_discount(self.player.relics)
            price = int(150 * (1 - discount))
            if self.player.gold >= price:
                self.player.gold -= price
                self.player.relics.append(relic)
                self.save.unlock_relic(relic.id)
                self.shop_relics.pop(index)

    def leave_shop(self):
        self._complete_node()

    def _complete_node(self):
        if self.game_map and self.pending_node:
            self.game_map.complete_current_node()
            if self.game_map.is_boss_floor() and self.pending_node.completed:
                self.save.record_run_end(self.game_map.FLOORS, True, self.kills)
                self.screen = self.SCREEN_VICTORY
                return
        self.screen = self.SCREEN_MAP
        self.pending_node = None

    def continue_from_event(self):
        self._complete_node()
