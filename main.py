import sys
import random
import pygame

import settings
import locale as loc
from classes.ui import UI
from classes.game_state import RunState, SaveSystem
from classes.card_editor import CardEditorState
from classes.widgets import TextInput, NumberInput, OptionPicker
from classes.effects import CombatEffects
from classes.hover_anim import HoverAnimator
from classes.audio import GameAudio
from classes.transitions import ScreenFade, BannerQueue


class Game:
    """Главный контроллер игры."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()
        self.hover = HoverAnimator()
        self.ui = UI(self.screen)
        self.ui.set_hover_anim(self.hover)
        self.save = SaveSystem()
        self.run = RunState(self.save)
        self.editor = CardEditorState()
        self.effects = CombatEffects()
        self.audio = GameAudio()
        self.fade = ScreenFade()
        self.banners = BannerQueue()
        self._prev_screen = RunState.SCREEN_MENU
        self._combat_intro_pending = False
        self._victory_fx_played = False
        self.running = True
        self.menu_buttons = self._create_menu_buttons()
        self._init_editor_inputs()

    def _create_menu_buttons(self):
        cx = settings.SCREEN_WIDTH // 2
        return [
            {"text": loc.MENU_NEW_RUN, "rect": pygame.Rect(cx - 130, 260, 260, 50), "action": "new_run"},
            {"text": loc.MENU_CONTINUE, "rect": pygame.Rect(cx - 130, 320, 260, 50), "action": "continue"},
            {"text": loc.MENU_CARD_EDITOR, "rect": pygame.Rect(cx - 130, 380, 260, 50), "action": "card_editor"},
            {"text": loc.MENU_QUIT, "rect": pygame.Rect(cx - 130, 440, 260, 50), "action": "quit"},
        ]

    def _init_editor_inputs(self):
        self.editor_inputs = {
            "name": TextInput("Название"),
            "desc": TextInput("Описание"),
            "kind": OptionPicker([
                (loc.CARD_KIND_LABELS["spell"], settings.CARD_KIND_SPELL),
                (loc.CARD_KIND_LABELS["creature"], settings.CARD_KIND_CREATURE),
            ], settings.CARD_KIND_SPELL),
            "effect": OptionPicker([
                (loc.CARD_EFFECT_LABELS["damage"], settings.CARD_EFFECT_DAMAGE),
                (loc.CARD_EFFECT_LABELS["block"], settings.CARD_EFFECT_BLOCK),
                (loc.CARD_EFFECT_LABELS["buff"], settings.CARD_EFFECT_BUFF),
                (loc.CARD_EFFECT_LABELS["debuff"], settings.CARD_EFFECT_DEBUFF),
                (loc.CARD_EFFECT_LABELS["draw"], settings.CARD_EFFECT_DRAW),
            ], settings.CARD_EFFECT_DAMAGE),
            "cost": NumberInput(1, 0, 10),
            "damage": NumberInput(5, 0, 99),
            "health": NumberInput(3, 0, 99),
        }

    def _sync_editor_inputs_from_draft(self):
        d = self.editor.draft
        self.editor_inputs["name"].set_text(d.get("name", ""))
        self.editor_inputs["desc"].set_text(d.get("description", ""))
        self.editor_inputs["kind"].selected = d.get("kind", settings.CARD_KIND_SPELL)
        self.editor_inputs["effect"].selected = d.get("effect", settings.CARD_EFFECT_DAMAGE)
        self.editor_inputs["cost"].set_value(d.get("cost", 1))
        self.editor_inputs["damage"].set_value(d.get("damage", 5))
        self.editor_inputs["health"].set_value(d.get("health", 3))

    def _on_screen_changed(self, old_screen, new_screen):
        """Реакция на смену экрана: fade, баннеры, звуки."""
        combat_screens = {RunState.SCREEN_COMBAT, RunState.SCREEN_REWARD}
        if old_screen == RunState.SCREEN_MAP and new_screen == RunState.SCREEN_COMBAT:
            self.fade.snap(255)
            self.fade.fade_in(speed=700)
            node = self.run.pending_node
            if node:
                if node.type == settings.NODE_BOSS:
                    self.banners.show(loc.COMBAT_BOSS, loc.COMBAT_BOSS_SUB, settings.TEXT_RED, 2800, "boss")
                    self.audio.play("boss", 0.55)
                elif node.type == settings.NODE_ELITE:
                    self.banners.show(loc.COMBAT_ELITE, loc.COMBAT_ELITE_SUB, settings.TEXT_GOLD, 2200, "default")
                    self.audio.play("elite")
                else:
                    self.banners.show(loc.COMBAT_FIGHT, "", settings.TEXT_GOLD, 1600, "default")
                    self.audio.play("turn")
            self._victory_fx_played = False
        elif old_screen in combat_screens and new_screen == RunState.SCREEN_MAP:
            self.fade.fade_in(speed=600)
        elif old_screen == RunState.SCREEN_MENU and new_screen == RunState.SCREEN_MAP:
            self.fade.snap(255)
            self.fade.fade_in(speed=800)
        elif old_screen == RunState.SCREEN_COMBAT and new_screen == RunState.SCREEN_REWARD:
            self.audio.play("victory_fanfare", 0.4)
            self.effects.spawn_victory()
            self._victory_fx_played = True
        elif new_screen in (RunState.SCREEN_GAME_OVER, RunState.SCREEN_VICTORY):
            if new_screen == RunState.SCREEN_VICTORY:
                self.audio.play("victory_fanfare", 0.5)
                self.effects.spawn_victory()
            else:
                self.audio.play("defeat", 0.45)
        self._prev_screen = new_screen

    def _track_screen_change(self):
        if self.run.screen != self._prev_screen:
            self._on_screen_changed(self._prev_screen, self.run.screen)

    def _input_blocked(self) -> bool:
        return self.fade.blocking or self.banners.active

    def _sync_draft_from_inputs(self):
        self.editor.draft["name"] = self.editor_inputs["name"].text
        self.editor.draft["description"] = self.editor_inputs["desc"].text
        self.editor.draft["kind"] = self.editor_inputs["kind"].selected
        self.editor.draft["effect"] = self.editor_inputs["effect"].selected
        self.editor.draft["cost"] = self.editor_inputs["cost"].value
        self.editor.draft["damage"] = self.editor_inputs["damage"].value
        self.editor.draft["health"] = self.editor_inputs["health"].value

    def run_loop(self):
        while self.running:
            dt = self.clock.tick(settings.FPS)
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif not self._input_blocked():
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self._handle_click(event.pos)
                    elif event.type == pygame.KEYDOWN:
                        self._handle_key(event.key)
                if self.run.screen == RunState.SCREEN_CARD_EDITOR and self.editor.mode == CardEditorState.MODE_EDIT:
                    self.editor_inputs["name"].handle_event(event)
                    self.editor_inputs["desc"].handle_event(event)

            self._track_screen_change()
            self._update_hover(mouse_pos)
            self.hover.update(dt)
            self.ui._frame_dt = dt
            if self.run.screen == RunState.SCREEN_CARD_EDITOR:
                self.editor.update(dt)
                if self.editor.mode == CardEditorState.MODE_EDIT:
                    self._sync_draft_from_inputs()
                    self.editor_inputs["name"].update(dt)
                    self.editor_inputs["desc"].update(dt)
            self.effects.update(dt)
            self.fade.update(dt)
            self.banners.update(dt)

            self._draw()
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _update_hover(self, mouse_pos):
        h = self.hover
        screen = self.run.screen

        if screen == RunState.SCREEN_MENU:
            for btn in self.menu_buttons:
                h.set(f"menu_{btn['action']}", btn["rect"].collidepoint(mouse_pos))
                btn["hover_amount"] = h.get(f"menu_{btn['action']}")

        elif screen == RunState.SCREEN_MAP and self.run.game_map:
            game_map = self.run.game_map
            node_w, node_h = 64, 64
            floor_spacing = (settings.SCREEN_WIDTH - 120) // max(len(game_map.floors) - 1, 1)
            start_x = 90
            base_y = 130
            for fi, floor in enumerate(game_map.floors):
                for node in floor:
                    nx = start_x + fi * floor_spacing
                    ny = base_y + node.row * 85
                    rect = pygame.Rect(nx, ny, node_w, node_h)
                    h.set(f"map_{id(node)}", rect.collidepoint(mouse_pos) and node.available)
            ry = 32
            x = 16
            for relic in self.run.player.relics:
                tw = max(self.ui.font_sm.size(relic.name[:20])[0] + 20, 90)
                rect = pygame.Rect(x, ry, tw, 34)
                h.set(f"relic_{id(relic)}", rect.collidepoint(mouse_pos))
                x += tw + 8

        elif screen == RunState.SCREEN_COMBAT and self.run.combat:
            combat = self.run.combat
            hand = combat.player.hand
            hx, spacing = self.ui.compute_hand_layout(len(hand))
            hy = settings.SCREEN_HEIGHT - settings.CARD_HEIGHT - settings.HUD_STAT_H - 36
            for i, card in enumerate(hand.cards):
                base = pygame.Rect(hx + i * (settings.CARD_WIDTH + spacing), hy,
                                   settings.CARD_WIDTH, settings.CARD_HEIGHT)
                h.set(f"combat_card_{i}", base.collidepoint(mouse_pos))
            living = combat.encounter.get_living_enemies()
            start_x = (settings.SCREEN_WIDTH - len(living) * 170) // 2
            for i, enemy in enumerate(living):
                base = pygame.Rect(start_x + i * 170, 100, 150, 175)
                h.set(f"combat_enemy_{i}", base.collidepoint(mouse_pos))
            end_rect = pygame.Rect(settings.SCREEN_WIDTH - 195, settings.SCREEN_HEIGHT - settings.HUD_STAT_H - 18, 180, 48)
            h.set("combat_end_turn", end_rect.collidepoint(mouse_pos))
            rx, ry = 16, 32
            for relic in combat.player.relics:
                name = relic.name[:20]
                tw = max(self.ui.font_sm.size(name)[0] + 20, 90)
                rect = pygame.Rect(rx, ry, tw, 34)
                h.set(f"relic_{id(relic)}", rect.collidepoint(mouse_pos))
                rx += tw + 8

        elif screen == RunState.SCREEN_REWARD:
            cards = self.run.reward_cards
            total_w = len(cards) * (settings.CARD_WIDTH + 40)
            start_x = (settings.SCREEN_WIDTH - total_w) // 2
            for i, card in enumerate(cards):
                rect = pygame.Rect(start_x + i * (settings.CARD_WIDTH + 40), 200,
                                   settings.CARD_WIDTH, settings.CARD_HEIGHT)
                h.set(f"reward_card_{i}", rect.collidepoint(mouse_pos))
                card._hover_amount = h.get(f"reward_card_{i}")
            skip = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, 510, 180, 44)
            h.set("reward_skip", skip.collidepoint(mouse_pos))
            self.ui._skip_hover_amount = h.get("reward_skip")

        elif screen == RunState.SCREEN_SHOP:
            shop_cards = self.run.shop_cards
            cards_total = len(shop_cards) * (settings.CARD_WIDTH + 18)
            cards_start = max(30, (settings.SCREEN_WIDTH - cards_total) // 2)
            for i, card in enumerate(shop_cards):
                rect = pygame.Rect(cards_start + i * (settings.CARD_WIDTH + 18), 110,
                                   settings.CARD_WIDTH, settings.CARD_HEIGHT)
                h.set(f"shop_card_{i}", rect.collidepoint(mouse_pos))
                card._hover_amount = h.get(f"shop_card_{i}")
            relics = self.run.shop_relics
            relics_total = len(relics) * 230
            relics_start = max(30, (settings.SCREEN_WIDTH - relics_total) // 2)
            for i, relic in enumerate(relics):
                rect = pygame.Rect(relics_start + i * 230, 360, 210, 85)
                h.set(f"shop_relic_{i}", rect.collidepoint(mouse_pos))
                relic._hover_amount = h.get(f"shop_relic_{i}")
            deck = self.run.player.deck.get_all_cards()[:8]
            remove_total = len(deck) * 108
            remove_start = max(30, (settings.SCREEN_WIDTH - remove_total) // 2)
            for i, card in enumerate(deck):
                rect = pygame.Rect(remove_start + i * 108, 498, 98, 34)
                h.set(f"shop_remove_{i}", rect.collidepoint(mouse_pos))
                card._hover_amount = h.get(f"shop_remove_{i}")
            leave = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, settings.SCREEN_HEIGHT - 62, 180, 44)
            h.set("shop_leave", leave.collidepoint(mouse_pos))
            self.ui._leave_hover_amount = h.get("shop_leave")

        elif screen == RunState.SCREEN_REST:
            heal = pygame.Rect(settings.SCREEN_WIDTH // 2 - 230, 240, 210, 65)
            smith = pygame.Rect(settings.SCREEN_WIDTH // 2 + 20, 240, 210, 65)
            h.set("rest_heal", heal.collidepoint(mouse_pos))
            h.set("rest_smith", smith.collidepoint(mouse_pos))
            self.ui._heal_hover_amount = h.get("rest_heal")
            self.ui._smith_hover_amount = h.get("rest_smith")

        elif screen == RunState.SCREEN_EVENT:
            cont = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, 400, 180, 44)
            h.set("event_cont", cont.collidepoint(mouse_pos))
            self.ui._cont_hover_amount = h.get("event_cont")

        elif screen == RunState.SCREEN_TREASURE:
            relics = self.run.treasure_relics
            total_w = len(relics) * 270
            start_x = (settings.SCREEN_WIDTH - total_w) // 2
            for i, relic in enumerate(relics):
                rect = pygame.Rect(start_x + i * 270, 210, 250, 130)
                h.set(f"treasure_{i}", rect.collidepoint(mouse_pos))
                relic._hover_amount = h.get(f"treasure_{i}")

        elif screen in (RunState.SCREEN_GAME_OVER, RunState.SCREEN_VICTORY):
            menu = pygame.Rect(settings.SCREEN_WIDTH // 2 - 110, 490, 220, 50)
            h.set("game_over_menu", menu.collidepoint(mouse_pos))
            self.ui._menu_hover_amount = h.get("game_over_menu")

        elif screen == RunState.SCREEN_CARD_EDITOR:
            if self.editor.mode == CardEditorState.MODE_LIST:
                for i, card in enumerate(self.editor.cards):
                    rect = getattr(card, "_list_rect", pygame.Rect(0, 0, 0, 0))
                    h.set(f"editor_item_{i}", rect.collidepoint(mouse_pos))
                    card._hover_amount = h.get(f"editor_item_{i}")
                new_r = pygame.Rect(430, 120, 200, 44)
                back_r = pygame.Rect(settings.SCREEN_WIDTH - 170, 70, 140, 36)
                h.set("editor_new", new_r.collidepoint(mouse_pos))
                h.set("editor_back", back_r.collidepoint(mouse_pos))
                self.ui._editor_new_hover = h.get("editor_new")
                self.ui._editor_back_hover = h.get("editor_back")
                if self.editor.selected_index is not None:
                    c = self.editor.cards[self.editor.selected_index]
                    if c.get("custom"):
                        preview_x = 430
                        edit_r = pygame.Rect(preview_x, 190 + int(settings.CARD_HEIGHT * 1.05) + 20, 160, 40)
                        del_r = pygame.Rect(preview_x + 170, edit_r.y, 160, 40)
                        h.set("editor_edit", edit_r.collidepoint(mouse_pos))
                        h.set("editor_del", del_r.collidepoint(mouse_pos))
                        self.ui._editor_edit_hover = h.get("editor_edit")
                        self.ui._editor_del_hover = h.get("editor_del")

    def _handle_key(self, key):
        if self.run.screen == RunState.SCREEN_COMBAT and self.run.combat:
            if key == pygame.K_e:
                hp_before = self.run.combat.player.hp
                self.run.combat.end_player_turn()
                self.audio.play("turn")
                if self.run.combat.player.hp < hp_before:
                    hx = 16 + settings.HUD_STAT_W // 2
                    hy = settings.SCREEN_HEIGHT - settings.HUD_STAT_H // 2 - 16
                    self.effects.spawn_enemy_hit(hx, hy, hp_before - self.run.combat.player.hp)
                    self.audio.play("enemy_hit")
                self._check_combat_end()
            elif key == pygame.K_ESCAPE:
                self.run.screen = RunState.SCREEN_MENU
        elif self.run.screen == RunState.SCREEN_CARD_EDITOR and key == pygame.K_ESCAPE:
            if self.editor.mode == CardEditorState.MODE_EDIT:
                self.editor.back_to_list()
            else:
                self.run.screen = RunState.SCREEN_MENU

    def _spawn_card_effects(self, card, target_index):
        import settings as s
        styles = ["slash", "boom", "fire", "magic"]
        if card.type == s.CARD_BLOCK:
            self.effects.spawn_block(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 280, card.value)
            self.audio.play("block")
        elif card.type == s.CARD_BUFF:
            self.effects.spawn_buff(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 280)
            self.audio.play("heal")
        elif card.type in (s.CARD_ATTACK, s.CARD_CREATURE):
            living = self.run.combat.encounter.get_living_enemies()
            targets = living if getattr(card, 'aoe', False) else []
            if not targets:
                idx = target_index if target_index is not None else 0
                if idx < len(living):
                    targets = [living[idx]]
            style = "boom" if card.type == s.CARD_CREATURE else random.choice(styles)
            player_rect = pygame.Rect(16, settings.SCREEN_HEIGHT - settings.HUD_STAT_H - 16, settings.HUD_STAT_W, settings.HUD_STAT_H)
            for enemy in targets:
                rect = getattr(enemy, '_screen_rect', None)
                if rect:
                    if getattr(card, 'aoe', False):
                        self.effects.spawn_lightning(player_rect.centerx, player_rect.centery, rect.centerx, rect.centery)
                    self.effects.spawn_attack(rect.centerx, rect.centery, card.value, style)
            self.audio.play("attack" if card.value < 15 else "crit", 0.35 if card.value < 15 else 0.5)
        elif card.type == s.CARD_DEBUFF and target_index is not None:
            living = self.run.combat.encounter.get_living_enemies()
            if target_index < len(living):
                rect = getattr(living[target_index], '_screen_rect', None)
                if rect:
                    self.effects.spawn_attack(rect.centerx, rect.centery, 0, "magic")
            self.audio.play("card")
        else:
            self.audio.play("card")

    def _check_combat_end(self):
        if self.run.combat and self.run.combat.combat_over:
            if self.run.combat.victory:
                self.run.on_combat_victory()
            else:
                self.run.on_combat_defeat()

    def _play_card_with_fx(self, card_index, target_index):
        combat = self.run.combat
        card = combat.player.hand.cards[card_index]
        if combat.play_card(card_index, target_index):
            self._spawn_card_effects(card, target_index)
            self._check_combat_end()

    def _handle_click(self, pos):
        screen = self.run.screen
        handlers = {
            RunState.SCREEN_MENU: self._handle_menu_click,
            RunState.SCREEN_MAP: self._handle_map_click,
            RunState.SCREEN_COMBAT: self._handle_combat_click,
            RunState.SCREEN_REWARD: self._handle_reward_click,
            RunState.SCREEN_SHOP: self._handle_shop_click,
            RunState.SCREEN_REST: self._handle_rest_click,
            RunState.SCREEN_EVENT: self._handle_event_click,
            RunState.SCREEN_TREASURE: self._handle_treasure_click,
            RunState.SCREEN_CARD_EDITOR: self._handle_editor_click,
        }
        if screen in handlers:
            handlers[screen](pos)
        elif screen in (RunState.SCREEN_GAME_OVER, RunState.SCREEN_VICTORY):
            self._handle_game_over_click(pos)

    def _handle_menu_click(self, pos):
        for btn in self.menu_buttons:
            if btn["rect"].collidepoint(pos):
                self.audio.play("click")
                action = btn["action"]
                if action == "new_run":
                    self.run.start_new_run()
                elif action == "continue":
                    self.run.screen = RunState.SCREEN_MAP if self.run.game_map else RunState.SCREEN_MENU
                    if not self.run.game_map:
                        self.run.start_new_run()
                elif action == "card_editor":
                    self.run.screen = RunState.SCREEN_CARD_EDITOR
                    self.editor.refresh()
                elif action == "quit":
                    self.running = False

    def _handle_editor_click(self, pos):
        if self.editor.mode == CardEditorState.MODE_LIST:
            if hasattr(self.ui, '_editor_back_rect') and self.ui._editor_back_rect.collidepoint(pos):
                self.run.screen = RunState.SCREEN_MENU
                return
            if hasattr(self.ui, '_editor_filter_custom') and self.ui._editor_filter_custom.collidepoint(pos):
                self.editor.catalog_filter = "custom"
                self.editor.refresh()
                return
            if hasattr(self.ui, '_editor_filter_all') and self.ui._editor_filter_all.collidepoint(pos):
                self.editor.catalog_filter = "all"
                self.editor.refresh()
                return
            if hasattr(self.ui, '_editor_new_rect') and self.ui._editor_new_rect.collidepoint(pos):
                self.editor.new_card()
                self._sync_editor_inputs_from_draft()
                return
            for i, card in enumerate(self.editor.cards):
                rect = getattr(card, '_list_rect', None)
                if rect and rect.collidepoint(pos):
                    self.editor.selected_index = i
                    return
            if hasattr(self.ui, '_editor_edit_rect') and self.ui._editor_edit_rect.collidepoint(pos):
                if self.editor.selected_index is not None:
                    self.editor.edit_card(self.editor.selected_index)
                    self._sync_editor_inputs_from_draft()
                return
            if hasattr(self.ui, '_editor_del_list_rect') and self.ui._editor_del_list_rect.collidepoint(pos):
                self.editor.delete_current()
                return
        else:
            for key in ("cost", "damage", "health"):
                self.editor_inputs[key].handle_click(pos)
            if self.editor_inputs["kind"].handle_click(pos):
                pass
            if self.editor_inputs["effect"].handle_click(pos):
                pass
            if hasattr(self.ui, '_editor_save_rect') and self.ui._editor_save_rect.collidepoint(pos):
                self._sync_draft_from_inputs()
                self.editor.save_draft()
                return
            if hasattr(self.ui, '_editor_del_rect') and self.ui._editor_del_rect.collidepoint(pos):
                self.editor.delete_current()
                self._sync_editor_inputs_from_draft()
                return
            if hasattr(self.ui, '_editor_form_back_rect') and self.ui._editor_form_back_rect.collidepoint(pos):
                self.editor.back_to_list()
                return

    def _handle_map_click(self, pos):
        if not self.run.game_map:
            return
        for node in self.run.game_map.get_available_nodes():
            rect = getattr(node, '_screen_rect', None)
            if rect and rect.collidepoint(pos):
                if self.run.game_map.select_node(node):
                    self.run.enter_node(node)
                break

    def _handle_combat_click(self, pos):
        combat = self.run.combat
        if not combat or combat.combat_over:
            return
        if getattr(self, '_end_turn_rect', None) and self._end_turn_rect.collidepoint(pos):
            hp_before = combat.player.hp
            combat.end_player_turn()
            self.audio.play("turn")
            if combat.player.hp < hp_before:
                hx = 16 + settings.HUD_STAT_W // 2
                hy = settings.SCREEN_HEIGHT - settings.HUD_STAT_H // 2 - 16
                self.effects.spawn_enemy_hit(hx, hy, hp_before - combat.player.hp)
                self.audio.play("enemy_hit")
            self._check_combat_end()
            return
        for i, card in enumerate(combat.player.hand.cards):
            rect = getattr(card, '_screen_rect', None)
            if rect and rect.collidepoint(pos):
                if combat.can_play_card(i):
                    if combat.card_needs_target(card):
                        target = combat.resolve_target_index(card, combat.selected_enemy_index)
                        if target is None:
                            combat.selected_card_index = i
                        else:
                            combat.selected_card_index = None
                            combat.selected_enemy_index = None
                            self._play_card_with_fx(i, target)
                    else:
                        combat.selected_card_index = None
                        self._play_card_with_fx(i, None)
                return
        for i, enemy in enumerate(combat.encounter.get_living_enemies()):
            rect = getattr(enemy, '_screen_rect', None)
            if rect and rect.collidepoint(pos):
                if combat.selected_card_index is not None:
                    idx = combat.selected_card_index
                    combat.selected_card_index = None
                    combat.selected_enemy_index = None
                    self._play_card_with_fx(idx, i)
                else:
                    combat.select_enemy(i)
                return

    def _handle_reward_click(self, pos):
        for i, card in enumerate(self.run.reward_cards):
            if getattr(card, '_screen_rect', None) and card._screen_rect.collidepoint(pos):
                self.run.pick_reward_card(i)
                return
        skip = pygame.Rect(settings.SCREEN_WIDTH // 2 - 90, 510, 180, 44)
        if skip.collidepoint(pos):
            self.run.skip_reward()

    def _handle_shop_click(self, pos):
        for i, card in enumerate(self.run.shop_cards):
            if getattr(card, '_screen_rect', None) and card._screen_rect.collidepoint(pos):
                self.run.buy_shop_card(i)
                return
        for i, relic in enumerate(self.run.shop_relics):
            if getattr(relic, '_screen_rect', None) and relic._screen_rect.collidepoint(pos):
                self.run.buy_shop_relic(i)
                return
        for i, card in enumerate(self.run.player.deck.get_all_cards()[:8]):
            if getattr(card, '_screen_rect', None) and card._screen_rect.collidepoint(pos):
                self.run.remove_shop_card(i)
                return
        if hasattr(self.ui, '_leave_rect') and self.ui._leave_rect.collidepoint(pos):
            self.run.leave_shop()

    def _handle_rest_click(self, pos):
        if hasattr(self.ui, '_heal_rect') and self.ui._heal_rect.collidepoint(pos):
            self.run.rest_heal()
        elif hasattr(self.ui, '_smith_rect') and self.ui._smith_rect.collidepoint(pos):
            self.run.rest_upgrade()

    def _handle_event_click(self, pos):
        if hasattr(self.ui, '_cont_rect') and self.ui._cont_rect.collidepoint(pos):
            self.run.continue_from_event()

    def _handle_treasure_click(self, pos):
        for i, relic in enumerate(self.run.treasure_relics):
            if getattr(relic, '_screen_rect', None) and relic._screen_rect.collidepoint(pos):
                self.run.pick_treasure_relic(i)
                return

    def _handle_game_over_click(self, pos):
        if hasattr(self.ui, '_menu_rect') and self.ui._menu_rect.collidepoint(pos):
            self.run.screen = RunState.SCREEN_MENU

    def _draw(self):
        screen = self.run.screen
        if screen == RunState.SCREEN_MENU:
            self.ui.draw_menu(self.menu_buttons, stats=self.save.stats_text)
        elif screen == RunState.SCREEN_MAP:
            self.ui.draw_map(self.run.game_map, self.run.player, pygame.mouse.get_pos())
        elif screen == RunState.SCREEN_COMBAT:
            self._draw_combat()
        elif screen == RunState.SCREEN_REWARD:
            gold = self.run.combat.gold_reward if self.run.combat else 0
            self.ui.draw_reward_screen(self.run.reward_cards, gold)
            self.effects.draw(self.screen)
        elif screen == RunState.SCREEN_SHOP:
            self.ui.draw_shop(self.run.player, self.run.shop_cards, self.run.shop_relics, self.run.player.deck.get_all_cards())
        elif screen == RunState.SCREEN_REST:
            self.ui.draw_rest_screen(self.run.player)
        elif screen == RunState.SCREEN_EVENT:
            self.ui.draw_event_screen(self.run.event_message)
        elif screen == RunState.SCREEN_TREASURE:
            self.ui.draw_treasure_screen(self.run.treasure_relics)
        elif screen == RunState.SCREEN_CARD_EDITOR:
            mouse = pygame.mouse.get_pos()
            if self.editor.mode == CardEditorState.MODE_LIST:
                self.ui.draw_card_editor_list(self.editor, mouse)
            else:
                self.ui.draw_card_editor_form(self.editor, self.editor_inputs, mouse)
        elif screen == RunState.SCREEN_GAME_OVER:
            floor, _ = self.run.game_map.get_floor_progress() if self.run.game_map else (0, 15)
            self.ui.draw_game_over(False, [f"{loc.GAME_OVER_FLOOR}: {floor}", f"{loc.GAME_OVER_KILLS}: {self.run.kills}"])
            self.effects.draw(self.screen)
        elif screen == RunState.SCREEN_VICTORY:
            self.ui.draw_game_over(True, [f"{loc.GAME_OVER_KILLS}: {self.run.kills}", loc.GAME_OVER_BOSS])
            self.effects.draw(self.screen)

        banner_fonts = {"xl": self.ui.font_xl, "md": self.ui.font_md}
        self.banners.draw(self.screen, banner_fonts)
        self.fade.draw(self.screen)

    def _draw_combat(self):
        combat = self.run.combat
        if not combat:
            return
        shake_x, shake_y = self.effects.get_shake_offset()
        combat_surf = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        saved = self.ui.screen
        self.ui.screen = combat_surf

        self.ui.draw_gradient_bg()
        self.ui.clear_card_tooltip()
        mouse = pygame.mouse.get_pos()
        self.ui.draw_relics_bar(combat.player.relics, mouse_pos=mouse)

        turn_panel = pygame.Rect(12, 62, 220, 58)
        self.ui.draw_panel(turn_panel, alpha=200)
        self.ui.draw_text(f"{loc.COMBAT_TURN} {combat.turn}", turn_panel.x + 14, turn_panel.y + 14,
                          settings.TEXT_GOLD, self.ui.font_lg, shadow=False)
        self.ui.draw_text(
            f"{loc.COMBAT_DRAW}: {len(combat.player.deck.draw_pile)}  ·  {loc.COMBAT_DISCARD}: {len(combat.player.deck.discard_pile)}",
            turn_panel.x + 14, turn_panel.y + 38, settings.TEXT_GRAY, self.ui.font_sm, shadow=False)

        living = combat.encounter.get_living_enemies()
        start_x = (settings.SCREEN_WIDTH - len(living) * 170) // 2
        targeting = combat.selected_card_index is not None
        for i, enemy in enumerate(living):
            ex = start_x + i * 170
            ey = 95
            enemy_hover = self.hover.get(f"combat_enemy_{i}")
            selected = combat.selected_enemy_index == i or (targeting and enemy_hover > 0.3)
            enemy._screen_rect = self.ui.draw_enemy(
                enemy, ex, ey, selected, i, targetable=targeting, hover=enemy_hover
            )

        if targeting:
            target_banner = pygame.Rect(settings.SCREEN_WIDTH // 2 - 180, 278, 360, 36)
            self.ui.draw_panel(target_banner, alpha=210)
            self.ui.draw_text(
                loc.COMBAT_SELECT_TARGET,
                target_banner.centerx, target_banner.centery,
                settings.TEXT_GOLD, self.ui.font_md, center=True,
            )

        hand = combat.player.hand
        hx, spacing = self.ui.compute_hand_layout(len(hand))
        hy = settings.SCREEN_HEIGHT - settings.CARD_HEIGHT - settings.HUD_STAT_H - 36
        hovered_tooltip = None
        for i, card in enumerate(hand.cards):
            cx = hx + i * (settings.CARD_WIDTH + spacing)
            card_hover = self.hover.get(f"combat_card_{i}")
            card._screen_rect = self.ui.draw_card(
                card, cx, hy,
                combat.selected_card_index == i,
                combat.can_play_card(i),
                card_hover,
            )
            if card_hover > 0.45:
                hovered_tooltip = (card, card._screen_rect, card_hover)

        if hovered_tooltip:
            card, rect, hov = hovered_tooltip
            self.ui.queue_card_tooltip(card, rect, hov, combat.player.energy)

        self.ui.screen = saved
        self.screen.blit(combat_surf, (shake_x, shake_y))

        log_x = settings.SCREEN_WIDTH - 358
        log_y = 62
        self.ui.draw_combat_log(combat.log, log_x, log_y, w=342, h=168)

        self.ui.draw_player_hud(combat.player)
        self._end_turn_rect = pygame.Rect(settings.SCREEN_WIDTH - 195, settings.SCREEN_HEIGHT - settings.HUD_STAT_H - 18, 180, 48)
        end_hover = self.hover.get("combat_end_turn")
        self.ui.draw_button(loc.COMBAT_END_TURN, self._end_turn_rect, end_hover, accent=True)
        self.ui.draw_card_tooltip()
        self.effects.draw(self.screen)

        if combat.combat_over:
            overlay = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            self.screen.blit(overlay, (0, 0))
            txt = loc.COMBAT_VICTORY if combat.victory else loc.COMBAT_DEFEAT
            col = settings.TEXT_GOLD if combat.victory else settings.TEXT_RED
            self.ui.draw_text(txt, settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2, col, self.ui.font_xl, center=True)


def main():
    Game().run_loop()


if __name__ == "__main__":
    main()
