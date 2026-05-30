import copy
import settings
from classes.card import Card


class CardEditorState:
    """Состояние редактора карт."""

    MODE_LIST = "list"
    MODE_EDIT = "edit"

    def __init__(self):
        self.mode = self.MODE_LIST
        self.catalog_filter = "custom"  # custom | all
        self.cards: list[dict] = []
        self.selected_index: int | None = None
        self.editing_id: str | None = None
        self.message = ""
        self.message_timer = 0

        self.draft = self._empty_draft()
        self.refresh()

    def _empty_draft(self) -> dict:
        return {
            "id": None,
            "name": "",
            "description": "",
            "kind": settings.CARD_KIND_SPELL,
            "effect": settings.CARD_EFFECT_DAMAGE,
            "cost": 1,
            "damage": 5,
            "health": 3,
        }

    def refresh(self):
        from classes.card_catalog import load_custom_cards, load_all_cards
        if self.catalog_filter == "custom":
            self.cards = load_custom_cards()
        else:
            self.cards = [c for c in load_all_cards() if not c.get("custom")]

    def new_card(self):
        self.editing_id = None
        self.draft = self._empty_draft()
        self.mode = self.MODE_EDIT

    def edit_card(self, index: int):
        if 0 <= index < len(self.cards):
            c = self.cards[index]
            if not c.get("custom"):
                return
            self.editing_id = c["id"]
            self.draft = {
                "id": c["id"],
                "name": c.get("name", ""),
                "description": c.get("description", ""),
                "kind": c.get("kind", settings.CARD_KIND_SPELL),
                "effect": c.get("effect_key", self._type_to_effect(c.get("type", "attack"))),
                "cost": c.get("cost", 1),
                "damage": c.get("value", 5) if c.get("type") != "draw" else c.get("draw", 1),
                "health": c.get("health", 3),
            }
            self.mode = self.MODE_EDIT

    def _type_to_effect(self, card_type: str) -> str:
        mapping = {
            "attack": settings.CARD_EFFECT_DAMAGE,
            "block": settings.CARD_EFFECT_BLOCK,
            "buff": settings.CARD_EFFECT_BUFF,
            "debuff": settings.CARD_EFFECT_DEBUFF,
            "draw": settings.CARD_EFFECT_DRAW,
            "creature": settings.CARD_EFFECT_DAMAGE,
        }
        return mapping.get(card_type, settings.CARD_EFFECT_DAMAGE)

    def save_draft(self):
        from classes.card_catalog import add_custom_card, update_custom_card
        if not self.draft["name"].strip():
            self._show_message("Введите название карты!")
            return
        if self.editing_id:
            update_custom_card(self.editing_id, self.draft)
        else:
            result = add_custom_card(self.draft)
            self.editing_id = result["id"]
        self.refresh()
        self._show_message("Карта сохранена!")

    def delete_current(self):
        from classes.card_catalog import delete_custom_card
        if self.editing_id and delete_custom_card(self.editing_id):
            self._show_message("Карта удалена")
            self.mode = self.MODE_LIST
            self.editing_id = None
            self.refresh()
        elif self.selected_index is not None:
            c = self.cards[self.selected_index]
            if c.get("custom") and delete_custom_card(c["id"]):
                self._show_message("Карта удалена")
                self.selected_index = None
                self.refresh()

    def back_to_list(self):
        self.mode = self.MODE_LIST
        self.editing_id = None
        self.refresh()

    def get_preview_card(self) -> Card:
        from classes.card_catalog import editor_data_to_card_dict
        return Card(editor_data_to_card_dict(self.draft))

    def _show_message(self, msg: str):
        self.message = msg
        self.message_timer = 2000

    def update(self, dt: int):
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""
