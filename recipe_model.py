"""
recipe_model.py
Part of: Recipe & Smart Meal Planner

One shared recipe format, plus small converters ("adapters") between the
shapes the project already uses. Nothing here changes existing code: each
module keeps its own input format and you convert at the edges.

    MealDBClient output ──┐
    raw TheMealDB JSON  ──┤
    mock_data.py recipe ──┼──> to_recipe() ──> Recipe ──┬─> to_planner_recipe()
    saved JSON          ──┘                             ├─> to_shopping_recipe()
                                                        ├─> to_scaler_ingredients()
                                                        └─> to_frontend_dict()

    flatten_plan(weekly_plan) turns the planner's {day: {meal: [recipes]}}
    into the {day: [recipes]} that ShoppingListGenerator.generate() reads.

Standard library only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

MAX_MEALDB_INGREDIENTS = 20


class RecipeError(ValueError):
    """Raised when data cannot be turned into a valid Recipe."""


# --------------------------------------------------------------------------
# The shared format
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Ingredient:
    name: str
    measure: str = ""

    def to_dict(self) -> Dict[str, str]:
        return {"name": self.name, "measure": self.measure}


@dataclass
class Recipe:
    """
    id           TheMealDB id as a string, or "local-<slug>" if none was given
    name         required
    category     e.g. "Beef"
    area         cuisine / region, e.g. "Nigerian"  (TheMealDB field: strArea)
    thumbnail    image URL, may be ""
    instructions original text, may be ""
    ingredients  list of Ingredient(name, measure)
    """

    id: str
    name: str
    category: str = ""
    area: str = ""
    thumbnail: str = ""
    instructions: str = ""
    ingredients: List[Ingredient] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """JSON-friendly dict. Round-trips through Recipe.from_dict()."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "area": self.area,
            "thumbnail": self.thumbnail,
            "instructions": self.instructions,
            "ingredients": [i.to_dict() for i in self.ingredients],
        }

    @classmethod
    def from_dict(cls, data: Any) -> "Recipe":
        return from_dict(data)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def make_id(name: str) -> str:
    """Stable fallback id for recipes that have none: 'Jollof Rice' -> 'local-jollof-rice'."""
    slug = re.sub(r"[^a-z0-9]+", "-", _clean(name).lower()).strip("-")
    return f"local-{slug}" if slug else "local-recipe"


def _ingredients_from(raw: Any) -> List[Ingredient]:
    """
    Accepts every ingredient shape used in the project:
      {"Beef": "500g"}                           MealDBClient output
      [{"name": "Beef", "measure": "500g"}]      mock_data / shopping list
      [("Beef", "500g")]                         tuples or lists
    """
    if raw is None:
        return []

    if isinstance(raw, dict):
        pairs = list(raw.items())
    elif isinstance(raw, (list, tuple)):
        pairs = []
        for item in raw:
            if isinstance(item, Ingredient):
                pairs.append((item.name, item.measure))
            elif isinstance(item, dict):
                pairs.append((item.get("name") or item.get("ingredient"), item.get("measure", "")))
            elif isinstance(item, (list, tuple)) and item:
                pairs.append((item[0], item[1] if len(item) > 1 else ""))
            else:
                # A bare string here usually means a dict was iterated by mistake.
                raise RecipeError(f"Unsupported ingredient entry: {item!r}")
    else:
        raise RecipeError(f"Unsupported ingredients value: {type(raw).__name__}")

    result = []
    for name, measure in pairs:
        name = _clean(name)
        if name:
            result.append(Ingredient(name, _clean(measure)))
    return result


# --------------------------------------------------------------------------
# Building a Recipe from the shapes the project already produces
# --------------------------------------------------------------------------
def from_mealdb_raw(meal: Dict[str, Any]) -> Recipe:
    """
    Raw TheMealDB meal (strMeal, strIngredient1..20, strMeasure1..20).
    Ingredient and measure fields can be null, so every read is guarded.
    Unlike MealDBClient, ingredients with a blank measure are kept.
    """
    name = _clean(meal.get("strMeal"))
    if not name:
        raise RecipeError("Recipe has no name (strMeal missing).")

    ingredients = []
    for i in range(1, MAX_MEALDB_INGREDIENTS + 1):
        ing = _clean(meal.get(f"strIngredient{i}"))
        if ing:
            ingredients.append(Ingredient(ing, _clean(meal.get(f"strMeasure{i}"))))

    return Recipe(
        id=_clean(meal.get("idMeal")) or make_id(name),
        name=name,
        category=_clean(meal.get("strCategory")),
        area=_clean(meal.get("strArea")),
        thumbnail=_clean(meal.get("strMealThumb")),
        instructions=_clean(meal.get("strInstructions")),
        ingredients=ingredients,
    )


def from_dict(data: Any) -> Recipe:
    """
    Build a Recipe from a client dict, mock-data dict, saved JSON, or raw
    TheMealDB meal. Key variants seen across the branches are accepted:
    thumbnail/image, area/cuisine/country, id/idMeal.
    A one-item list (what name_search returns on some branches) is unwrapped.
    """
    if isinstance(data, Recipe):
        return data

    if isinstance(data, (list, tuple)):
        if not data:
            raise RecipeError("Empty result: no recipe to convert.")
        data = data[0]

    if not isinstance(data, dict):
        raise RecipeError(f"Cannot build a recipe from {type(data).__name__}.")

    if "strMeal" in data or "strIngredient1" in data:
        return from_mealdb_raw(data)

    name = _clean(data.get("name"))
    if not name:
        raise RecipeError("Recipe has no name.")

    return Recipe(
        id=_clean(data.get("id") or data.get("idMeal")) or make_id(name),
        name=name,
        category=_clean(data.get("category")),
        area=_clean(data.get("area") or data.get("cuisine") or data.get("country")),
        thumbnail=_clean(data.get("thumbnail") or data.get("image")),
        instructions=_clean(data.get("instructions")),
        ingredients=_ingredients_from(data.get("ingredients")),
    )


def to_recipe(obj: Any) -> Recipe:
    """Convert anything the project produces into a Recipe (alias of from_dict)."""
    return from_dict(obj)


# --------------------------------------------------------------------------
# Converting a Recipe back to what each existing module expects
# --------------------------------------------------------------------------
def to_planner_recipe(recipe: Any) -> Dict[str, Any]:
    """
    For meal_planner.add_recipe(): needs "name"; remove_recipe() matches "id".
    Ingredients are a {name: measure} dict, so repeated names collapse.
    """
    r = to_recipe(recipe)
    return {
        "id": r.id,
        "name": r.name,
        "category": r.category,
        "area": r.area,
        "thumbnail": r.thumbnail,
        "ingredients": {i.name: i.measure for i in r.ingredients},
    }


def to_shopping_recipe(recipe: Any) -> Dict[str, Any]:
    """For ShoppingListGenerator.add_recipe(): {"name", "ingredients": [{"name", "measure"}]}."""
    r = to_recipe(recipe)
    return {"name": r.name, "ingredients": [i.to_dict() for i in r.ingredients]}


def to_scaler_ingredients(recipe: Any) -> Dict[str, str]:
    """For QuantityScaler.scale_ingredients(): {"Beef": "500g"}."""
    return {i.name: i.measure for i in to_recipe(recipe).ingredients}


def to_frontend_dict(recipe: Any) -> Dict[str, Any]:
    """Same shape as the recipes in mock_data.py, so the Streamlit pages need no changes."""
    r = to_recipe(recipe)
    return {
        "id": r.id,
        "name": r.name,
        "category": r.category,
        "cuisine": r.area,
        "instructions": r.instructions,
        "thumbnail": r.thumbnail,
        "ingredients": [i.to_dict() for i in r.ingredients],
    }


# --------------------------------------------------------------------------
# Weekly plan -> shopping list input
# --------------------------------------------------------------------------
def flatten_plan(plan: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Planner shape  {"Monday": {"Lunch": [recipe, ...], "Dinner": [...]}, ...}
    (or the simpler {"Monday": [recipe, ...]}) becomes
    {"Monday": [shopping_recipe, ...]}, ready for
    ShoppingListGenerator.generate(). Days with no recipes are dropped.
    A recipe planned twice is listed twice, so it is shopped for twice.
    """
    if not isinstance(plan, dict):
        raise RecipeError("A meal plan must be a dict of days.")

    flat: Dict[str, List[Dict[str, Any]]] = {}
    for day, meals in plan.items():
        if isinstance(meals, dict):
            recipes = [r for slot in meals.values() for r in slot]
        elif isinstance(meals, (list, tuple)):
            recipes = list(meals)
        else:
            raise RecipeError(f"Unexpected plan entry for {day!r}.")

        converted = [to_shopping_recipe(r) for r in recipes]
        if converted:
            flat[day] = converted
    return flat
