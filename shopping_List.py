"""
shopping_list_generator.py
Part of: Recipe & Smart Meal Planner

Combines the ingredients of all planned recipes into ONE shopping list,
scales quantities for the number of people, and saves/loads the list
as JSON or CSV.

Python concepts used: file handling (JSON/CSV), exception handling,
regular expressions, OOP.
"""

import csv
import json
import re
from collections import defaultdict


# --------------------------------------------------------------------------
# Custom exception
# --------------------------------------------------------------------------
class ShoppingListError(Exception):
    """Raised for any problem while building, saving or loading a list."""


# --------------------------------------------------------------------------
# Regular expressions + unit tables
# --------------------------------------------------------------------------
UNICODE_FRACTIONS = {
    "½": " 1/2", "¼": " 1/4", "¾": " 3/4",
    "⅓": " 1/3", "⅔": " 2/3", "⅛": " 1/8",
}

# matches: "1 1/2", "1/2", "2", "2.5"
_NUMBER = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
MEASURE_RE = re.compile(
    rf"^\s*(?P<qty>{_NUMBER})\s*(?P<unit>[a-zA-Z]+)?\.?\s*(?P<rest>.*)$"
)

# normalise different spellings to one unit so they can be merged
UNIT_ALIASES = {
    "tbsp": "tbsp", "tbs": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "cup": "cup", "cups": "cup",
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilo": "kg", "kilos": "kg",
    "ml": "ml", "l": "l", "litre": "l", "liter": "l", "litres": "l",
    "oz": "oz", "lb": "lb", "lbs": "lb",
    "clove": "clove", "cloves": "clove",
    "slice": "slice", "slices": "slice",
}

# convert to the smaller unit so "1kg" + "500g" merge into 1500 g
UNIT_CONVERSION = {"kg": ("g", 1000), "l": ("ml", 1000)}


# --------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------
def clean_name(name):
    """'  Chicken  Breast, ' -> 'chicken breast'"""
    name = re.sub(r"[^a-zA-Z\s\-']", "", str(name or ""))
    return re.sub(r"\s+", " ", name).strip().lower()


def _to_float(text):
    """'1 1/2' -> 1.5, '1/4' -> 0.25, '2' -> 2.0"""
    total = 0.0
    for part in text.split():
        if "/" in part:
            num, den = part.split("/")
            total += int(num) / int(den)
        else:
            total += float(part)
    return total


def parse_measure(measure):
    """
    Extract (quantity, unit) from a TheMealDB measure string.

    '2 tbsp'   -> (2.0, 'tbsp')
    '500g'     -> (500.0, 'g')
    '1 1/2 cups' -> (1.5, 'cup')
    '1kg'      -> (1000.0, 'g')        (converted)
    'Pinch'    -> (None, 'pinch')      (no number found)
    ''         -> (None, '')
    """
    measure = str(measure or "").strip()
    for symbol, replacement in UNICODE_FRACTIONS.items():
        measure = measure.replace(symbol, replacement)

    match = MEASURE_RE.match(measure)
    if not match:
        return None, measure.lower()          # e.g. "to taste", "pinch"

    quantity = _to_float(match.group("qty"))
    unit = (match.group("unit") or "").lower()
    unit = UNIT_ALIASES.get(unit, unit)

    # 'unit' may be a word like "large" (e.g. "2 large eggs") - keep it
    if unit in UNIT_CONVERSION:
        unit, factor = UNIT_CONVERSION[unit]
        quantity *= factor
    return quantity, unit


def _extract_ingredients(recipe):
    """
    Return a list of (name, measure) from a recipe. Works with:
      * your Recipe class  -> recipe.ingredients (list of dicts or tuples)
      * a raw TheMealDB dict (strIngredient1..20 / strMeasure1..20)
    """
    if isinstance(recipe, dict) and "strIngredient1" in recipe:
        pairs = []
        for i in range(1, 21):
            name = (recipe.get(f"strIngredient{i}") or "").strip()
            if name:
                pairs.append((name, recipe.get(f"strMeasure{i}") or ""))
        return pairs

    raw = recipe.get("ingredients") if isinstance(recipe, dict) \
        else getattr(recipe, "ingredients", None)
    if not raw:
        raise ShoppingListError("Recipe has no ingredients.")

    pairs = []
    for item in raw:
        if isinstance(item, dict):
            pairs.append((item.get("name", ""), item.get("measure", "")))
        else:                                  # tuple / list
            pairs.append((item[0], item[1] if len(item) > 1 else ""))
    return pairs


def _recipe_title(recipe):
    if isinstance(recipe, dict):
        return recipe.get("name") or recipe.get("strMeal") or "Unknown recipe"
    return getattr(recipe, "name", "Unknown recipe")


# --------------------------------------------------------------------------
# Main class
# --------------------------------------------------------------------------
class ShoppingListGenerator:
    """
    Usage:
        gen = ShoppingListGenerator(people=4)
        gen.add_recipe(recipe_obj, base_servings=2)   # scaled 2 -> 4 people
        gen.add_recipe(other_recipe)                  # not scaled
        print(gen.to_text())
        gen.save_json("shopping_list.json")
    """

    def __init__(self, people=1):
        self.people = self._validate_servings(people)
        # key: (ingredient name, unit) -> total quantity (None = unmeasured)
        self._items = {}
        self._sources = defaultdict(set)       # ingredient -> recipe names

    # ---------- validation ----------
    @staticmethod
    def _validate_servings(value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ShoppingListError(f"Invalid number of servings: {value!r}")
        if value <= 0:
            raise ShoppingListError("Servings must be greater than zero.")
        return int(value) if value.is_integer() else value

    # ---------- building the list ----------
    def add_recipe(self, recipe, base_servings=None):
        """
        Add one recipe. If base_servings (what the recipe is written for)
        is given, quantities are scaled by people / base_servings.
        """
        ingredients = _extract_ingredients(recipe)   # may raise
        factor = 1.0
        if base_servings is not None:
            factor = self.people / self._validate_servings(base_servings)

        title = _recipe_title(recipe)
        for name, measure in ingredients:
            name = clean_name(name)
            if not name:
                continue
            quantity, unit = parse_measure(measure)

            if quantity is None:               # "to taste", "pinch", ""
                key = (name, unit)
                self._items.setdefault(key, None)
            else:
                key = (name, unit)
                self._items[key] = (self._items.get(key) or 0) + quantity * factor
            self._sources[name].add(title)

    def generate(self, meal_plan, base_servings=None):
        """
        Build the list from a whole weekly plan.
        meal_plan: {"Monday": [recipe, recipe], "Tuesday": [recipe], ...}
                   (a plain list of recipes also works)
        Recipes that fail are skipped and reported in the returned list.
        """
        self.clear()
        recipes = (
            [r for day in meal_plan.values() for r in day]
            if isinstance(meal_plan, dict) else list(meal_plan)
        )
        if not recipes:
            raise ShoppingListError("The meal plan is empty.")

        problems = []
        for recipe in recipes:
            try:
                self.add_recipe(recipe, base_servings)
            except ShoppingListError as err:
                problems.append(f"{_recipe_title(recipe)}: {err}")

        if not self._items:
            raise ShoppingListError("No ingredients found in the meal plan.")
        return problems

    def clear(self):
        self._items.clear()
        self._sources.clear()

    # ---------- reading the list ----------
    def get_items(self):
        """List of dicts, sorted A-Z: {'name', 'quantity', 'unit', 'recipes'}"""
        items = []
        for (name, unit), qty in sorted(self._items.items()):
            items.append({
                "name": name,
                "quantity": None if qty is None else round(qty, 2),
                "unit": unit,
                "recipes": sorted(self._sources[name]),
            })
        return items

    def to_text(self):
        if not self._items:
            return "Shopping list is empty."
        lines = [f"Shopping list (for {self.people} people)", "-" * 36]
        for it in self.get_items():
            if it["quantity"] is None:
                amount = it["unit"] or "as needed"
            else:
                amount = f"{it['quantity']:g} {it['unit']}".strip()
            lines.append(f"[ ] {it['name'].title()} - {amount}")
        return "\n".join(lines)

    # ---------- file handling ----------
    def save_json(self, path="shopping_list.json"):
        data = {"people": self.people, "items": self.get_items()}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except OSError as err:
            raise ShoppingListError(f"Could not save to {path}: {err}")

    def load_json(self, path="shopping_list.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            raise ShoppingListError(f"File not found: {path}")
        except json.JSONDecodeError:
            raise ShoppingListError(f"{path} is not valid JSON.")
        except OSError as err:
            raise ShoppingListError(f"Could not read {path}: {err}")

        self.clear()
        self.people = self._validate_servings(data.get("people", 1))
        for it in data.get("items", []):
            key = (it["name"], it.get("unit", ""))
            self._items[key] = it.get("quantity")
            self._sources[it["name"]].update(it.get("recipes", []))

    def save_csv(self, path="shopping_list.csv"):
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ingredient", "quantity", "unit"])
                for it in self.get_items():
                    writer.writerow([it["name"], it["quantity"] or "", it["unit"]])
        except OSError as err:
            raise ShoppingListError(f"Could not save to {path}: {err}")


# --------------------------------------------------------------------------
# Quick self-test: python shopping_list_generator.py
# --------------------------------------------------------------------------
if __name__ == "__main__":
    pasta = {"name": "Pasta", "ingredients": [
        {"name": "Spaghetti", "measure": "500g"},
        {"name": "Garlic", "measure": "2 cloves"},
        {"name": "Olive Oil", "measure": "2 tbsp"},
        {"name": "Salt", "measure": "Pinch"},
    ]}
    stew = {"name": "Stew", "ingredients": [
        {"name": "spaghetti", "measure": "0.5kg"},
        {"name": "Olive oil", "measure": "1 1/2 tbsp"},
        {"name": "Milk", "measure": "1 1/2 cups"},
    ]}

    gen = ShoppingListGenerator(people=4)
    gen.generate({"Monday": [pasta], "Tuesday": [stew]}, base_servings=2)
    print(gen.to_text())
    gen.save_json("test_list.json")
    gen.save_csv("test_list.csv")

    try:
        ShoppingListGenerator(people=-3)
    except ShoppingListError as e:
        print("Caught:", e)