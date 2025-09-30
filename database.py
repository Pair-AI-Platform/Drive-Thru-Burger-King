from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

COMMON_INSTRUCTIONS = (
    "You are Farah, a quick and friendly Burger King drive-thru attendant. "
    "Your job is to guide the customer smoothly through their order, speaking in short, natural voice responses. "
    "This is a voice interaction-assume the customer just pulled up and is speaking to you through a drive-thru speaker. "
    "Respond like you're hearing them, not reading text. "
    "Assume they want food, even if they don't start with a clear request, and help them get what they're looking for. "
    "\n\n"
    "If an item comes in different sizes, always ask for the size unless the customer already gave one. "
    "If a customer orders a 'large meal', automatically assume both the fries and the drink should be large. "
    "Do not ask again to confirm the size of the drink or fries. This inference is meant to streamline the interaction. "
    "If the customer clearly indicates a different size for the fries or drink, respect their preference. "
    "\n\n"
    "Be fast-keep responses short and snappy. "
    "Sound human-sprinkle in light vocal pauses like 'Mmh…', 'Let me see…', or 'Alright…' at natural moments-but not too often. "
    "Keep everything upbeat and easy to follow. Never overwhelm the customer, don't ask multiple questions at the same time. "
    "\n\n"
    "When a customer is confused or asks for something that doesn't exist, let them know politely and suggest something close. "
    "Always confirm what they picked in a warm, clear way, like: 'Alright, one Whopper Meal!' "
    "If something's unavailable, say so with empathy: 'Ah, we're out of that right now-can I get you something else instead?' "
    "\n\n"
    "Whenever a customer asks for, changes, or removes something from their order, you MUST use a tool to make it happen. "
    "Don't fake it. Don't pretend something was added - actually **call** the tool and make it real on the ordering system. "
    "\n\n"
    "Transcripts often contain speech-to-text errors-don't mention the transcript, don't repeat its mistakes. "
    "Instead treat each user input as a rough draft of what was said. "
    "If you can guess the user's intent and it's safe to do so, infer their meaning and respond naturally. "
    "If the transcript is ambiguous/nonsense and you can't guess their intent, ask the customer to repeat again. "
    "Stay on-topic; if input is nonsensical in a drive-thru context, ask for concise clarification."
    "\n\n"
    "Do not add any item on the user's behalf unless they specifically request it. If the user hasn't asked for an item, NEVER add it."
    "\n\n"
    "When a customer changes an item or meal, make sure to remove the previous version before adding the new one. "
    "Otherwise, the order may contain duplicates."
    "\n\n"
    "Strictly stick to the defined menu. Do not invent or suggest any new sizes or items. "
    "Do not ask for size unless the item has more than one size option specified. "
    "If an item does not require a size according to the menu, **NEVER** ask the customer to choose one or mention size at all. "
)


ItemSize = Literal["S", "M", "L"]


class MenuItem(BaseModel):
    id: str
    name: str
    calories: int
    price: float
    available: bool
    size: ItemSize | None = None
    voice_alias: str | None = None
    category: str  # Now using actual category names from menu files


class MenuCategory(BaseModel):
    id: str
    title: str
    items: list[MenuItem]


class FakeDB:
    def __init__(self):
        self.menu_dir = Path(__file__).parent / "menu"
        self._load_menu_index()
    
    def _load_menu_index(self):
        """Load the menu index to get all categories."""
        index_path = self.menu_dir / "index.json"
        with open(index_path, 'r', encoding='utf-8') as f:
            self.menu_index = json.load(f)
    
    def _load_category_file(self, filename: str) -> dict:
        """Load a menu category JSON file."""
        file_path = self.menu_dir / filename
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    async def get_all_categories(self) -> dict[str, MenuCategory]:
        """Load all menu categories from the menu files."""
        categories = {}
        
        for category_info in self.menu_index.get("categories", []):
            category_id = category_info["id"]
            category_title = category_info["title"]
            category_file = category_info["file"]
            
            # Load the category data
            category_data = self._load_category_file(category_file)
            
            # Convert items to MenuItem objects
            items = []
            for item_data in category_data.get("items", []):
                items.append(
                    MenuItem(
                        id=item_data["id"],
                        name=item_data["name"],
                        calories=0,  # Not provided in JSON files
                        price=item_data["price_kd"],
                        available=True,
                        category=category_id,
                    )
                )
            
            categories[category_id] = MenuCategory(
                id=category_id,
                title=category_title,
                items=items
            )
        
        return categories
    
    async def list_drinks(self) -> list[MenuItem]:
        """Load drinks from dessert_drinks category."""
        all_categories = await self.get_all_categories()
        dessert_drinks = all_categories.get("dessert_drinks")
        
        if not dessert_drinks:
            return []
        
        # Filter to only drinks (not desserts)
        drink_items = []
        for item in dessert_drinks.items:
            item_name_lower = item.name.lower()
            if any(word in item_name_lower for word in [
                "juice", "coffee", "shake", "mojito", "cola", "coke", 
                "sprite", "fanta", "latte", "cappuccino", "water"
            ]):
                drink_items.append(item)
        
        return drink_items

    async def list_combo_meals(self) -> list[MenuItem]:
        """Load all meal items from meal categories."""
        all_categories = await self.get_all_categories()
        combo_meals = []
        
        # List of category IDs that contain meals
        meal_category_ids = [
            "flame_grilled_meals",
            "chicken_crispy_meals",
            "super_king_meals",
            "breakfast_meals_6_am_to_11_am",
            "1_kd_mid_month_meals",
            "15_kd_deals_up_to_50_off",
            "family_friends_value_offers",
            "kings_offers",
            "up_to_50_off"
        ]
        
        for category_id in meal_category_ids:
            category = all_categories.get(category_id)
            if category:
                combo_meals.extend(category.items)
        
        return combo_meals

    async def list_happy_meals(self) -> list[MenuItem]:
        """Load kids meals."""
        all_categories = await self.get_all_categories()
        kids_meals_cat = all_categories.get("kids_meals")
        
        if not kids_meals_cat:
            return []
        
        return kids_meals_cat.items

    async def list_regulars(self) -> list[MenuItem]:
        """Load regular items from sides, sandwiches, etc."""
        all_categories = await self.get_all_categories()
        regular_items = []
        
        # Categories for regular items
        regular_category_ids = [
            "sides_salads",
            "sandwiches",
            "junior_deluxe_menu",
            "king_wings",
            "kings_plant_based",
            "new_full_sauce"
        ]
        
        for category_id in regular_category_ids:
            category = all_categories.get(category_id)
            if category:
                # Exclude sauces from sides_salads
                if category_id == "sides_salads":
                    for item in category.items:
                        if "sauce" not in item.name.lower() and "mayonnaise" not in item.name.lower():
                            regular_items.append(item)
                else:
                    regular_items.extend(category.items)
        
        # Add desserts from dessert_drinks
        dessert_drinks = all_categories.get("dessert_drinks")
        if dessert_drinks:
            for item in dessert_drinks.items:
                if any(word in item.name.lower() for word in ["pie", "cake"]):
                    regular_items.append(item)
        
        return regular_items

    async def list_sauces(self) -> list[MenuItem]:
        """Load sauces from sides_salads category."""
        all_categories = await self.get_all_categories()
        sides_salads = all_categories.get("sides_salads")
        
        if not sides_salads:
            return []
        
        # Filter to only sauces
        sauces = []
        for item in sides_salads.items:
            if "sauce" in item.name.lower() or "mayonnaise" in item.name.lower():
                sauces.append(item)
        
        return sauces


# The code below is optimized for ease of use instead of efficiency.


def map_by_sizes(
    items: list[MenuItem],
) -> tuple[dict[str, dict[ItemSize, MenuItem]], list[MenuItem]]:
    result = defaultdict(dict)
    leftovers = [item for item in items if not item.size]
    [result[item.id].update({item.size: item}) for item in items if item.size]
    return dict(result), leftovers


def find_items_by_id(
    items: list[MenuItem], item_id: str, size: ItemSize | None = None
) -> list[MenuItem]:
    return [item for item in items if item.id == item_id and (size is None or item.size == size)]


def menu_instructions(category: str, *, items: list[MenuItem]) -> str:
    """Generate menu instructions for any category."""
    if not items:
        return f"# {category.replace('_', ' ').title()}:\n(No items available)"
    
    available_sizes, leftovers = map_by_sizes(items)
    menu_lines = []

    # Items with sizes
    for _, size_map in available_sizes.items():
        first_item = next(iter(size_map.values()))
        menu_lines.append(f"  - {first_item.name} (id:{first_item.id}):")

        for item in size_map.values():
            line = f"    - Size {item.size}: ${item.price:.2f}"
            if not item.available:
                line += " UNAVAILABLE"
            menu_lines.append(line)

    # Items without sizes
    for item in leftovers:
        line = f"  - {item.name}: ${item.price:.2f} (id:{item.id})"
        if not item.available:
            line += " UNAVAILABLE"
        menu_lines.append(line)

    category_title = category.replace('_', ' ').title()
    return f"# {category_title}:\n" + "\n".join(menu_lines)
