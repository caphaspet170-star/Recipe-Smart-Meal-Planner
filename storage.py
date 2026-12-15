"""
storage.py
Part of: Recipe & Smart Meal Planner

Save and load meal plans and favourites as JSON so they survive a page
refresh or an app restart (Streamlit's session_state alone does not).

    save_meal_plan(plan, plan_path("week 1"))
    plan = load_meal_plan(plan_path("week 1"), default={})

    favourites = FavouritesStore("data/favourites.json")
    favourites.add(recipe)            # no duplicates, saved immediately
    favourites.all()                  # list of Recipe

Files are written atomically (temp file, then rename), so a crash mid-save
cannot leave a half-written file. A corrupt file raises StorageError and is
never silently overwritten. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from recipe_model import Recipe, RecipeError, to_recipe

SCHEMA_VERSION = 1
DEFAULT_DATA_DIR = Path("data")

PathLike = Union[str, os.PathLike]
_PLAN_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,63}$")


class StorageError(Exception):
    """Raised when a file cannot be saved, read, or is not in the expected format."""


# --------------------------------------------------------------------------
# Low-level helpers
# --------------------------------------------------------------------------
def _write_json(path: PathLike, payload: Dict[str, Any]) -> None:
    path = Path(path)
    tmp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as tmp:
            tmp_name = tmp.name
            json.dump(payload, tmp, indent=2, ensure_ascii=False)
        os.replace(tmp_name, path)
    except (OSError, TypeError, ValueError) as err:
        if tmp_name and os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise StorageError(f"Could not save to {path}: {err}") from err


def _read_json(path: PathLike, kind: str) -> Optional[Dict[str, Any]]:
    """Return the parsed envelope, or None if the file does not exist."""
    path = Path(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as err:
        raise StorageError(f"{path} is not valid JSON: {err}") from err
    except OSError as err:
        raise StorageError(f"Could not read {path}: {err}") from err

    if not isinstance(data, dict) or data.get("type") != kind:
        raise StorageError(f"{path} is not a saved {kind} file.")
    version = data.get("version")
    if not isinstance(version, int) or version > SCHEMA_VERSION:
        raise StorageError(
            f"{path} was saved by a newer version of the app (format {version!r})."
        )
    return data


# --------------------------------------------------------------------------
# Meal plans
# --------------------------------------------------------------------------
def plan_path(name: str = "default", directory: PathLike = DEFAULT_DATA_DIR) -> Path:
    """
    Path for a named plan, e.g. plan_path("week 1") -> data/plan_week 1.json.
    Names are limited to letters, digits, spaces, '-' and '_' so a name from
    the UI can never point outside the data folder.
    """
    if not isinstance(name, str) or not _PLAN_NAME_RE.match(name):
        raise StorageError(
            "Plan name must be 1-64 characters: letters, digits, spaces, '-' or '_'."
        )
    return Path(directory) / f"plan_{name}.json"


def list_plans(directory: PathLike = DEFAULT_DATA_DIR) -> List[str]:
    """Names of saved plans in a folder, sorted A-Z."""
    folder = Path(directory)
    if not folder.is_dir():
        return []
    names = []
    for file in folder.glob("plan_*.json"):
        name = file.stem[len("plan_"):]
        if _PLAN_NAME_RE.match(name):
            names.append(name)
    return sorted(names)


def _validate_plan(plan: Any) -> None:
    """Planner shape {day: {meal: [recipe, ...]}} or {day: [recipe, ...]}; every recipe needs a name."""
    if not isinstance(plan, dict):
        raise StorageError("A meal plan must be a dict of days.")

    def check(recipes: Any, where: str) -> None:
        if not isinstance(recipes, list):
            raise StorageError(f"{where} must be a list of recipes.")
        for r in recipes:
            as_dict = r.to_dict() if isinstance(r, Recipe) else r
            if not isinstance(as_dict, dict) or not as_dict.get("name"):
                raise StorageError(f"{where} has a recipe without a name.")

    for day, meals in plan.items():
        if isinstance(meals, dict):
            for meal, recipes in meals.items():
                check(recipes, f"{day}/{meal}")
        else:
            check(meals, str(day))


def _plan_to_jsonable(plan: Dict[str, Any]) -> Dict[str, Any]:
    def conv(recipes: List[Any]) -> List[Any]:
        return [r.to_dict() if isinstance(r, Recipe) else r for r in recipes]

    out: Dict[str, Any] = {}
    for day, meals in plan.items():
        if isinstance(meals, dict):
            out[day] = {meal: conv(recipes) for meal, recipes in meals.items()}
        else:
            out[day] = conv(meals)
    return out


def save_meal_plan(plan: Dict[str, Any], path: PathLike) -> None:
    """Save a plan. Recipe objects are stored as dicts; the plan is not modified."""
    _validate_plan(plan)
    _write_json(
        path,
        {"version": SCHEMA_VERSION, "type": "meal_plan", "plan": _plan_to_jsonable(plan)},
    )


def load_meal_plan(path: PathLike, default: Any = None) -> Any:
    """Load a saved plan (recipes come back as dicts). A missing file returns `default`."""
    data = _read_json(path, "meal_plan")
    if data is None:
        return default
    plan = data.get("plan")
    _validate_plan(plan)
    return plan


# --------------------------------------------------------------------------
# Favourites
# --------------------------------------------------------------------------
class FavouritesStore:
    """A list of favourite recipes, unique by id, saved to a JSON file on every change."""

    def __init__(self, path: PathLike = DEFAULT_DATA_DIR / "favourites.json"):
        self.path = Path(path)
        self._recipes: List[Recipe] = []
        self._load()

    def _load(self) -> None:
        data = _read_json(self.path, "favourites")
        if data is None:
            return
        raw = data.get("recipes")
        if not isinstance(raw, list):
            raise StorageError(f"{self.path} has no recipe list.")
        try:
            self._recipes = [to_recipe(r) for r in raw]
        except RecipeError as err:
            raise StorageError(f"{self.path} contains an invalid recipe: {err}") from err

    def _save(self) -> None:
        _write_json(
            self.path,
            {
                "version": SCHEMA_VERSION,
                "type": "favourites",
                "recipes": [r.to_dict() for r in self._recipes],
            },
        )

    def all(self) -> List[Recipe]:
        return list(self._recipes)

    def ids(self) -> List[str]:
        return [r.id for r in self._recipes]

    def is_favourite(self, recipe_id: Any) -> bool:
        return str(recipe_id) in self.ids()

    def add(self, recipe: Any) -> bool:
        """Add a recipe. Returns False (and changes nothing) if its id is already saved."""
        r = to_recipe(recipe)
        if self.is_favourite(r.id):
            return False
        self._recipes.append(r)
        try:
            self._save()
        except StorageError:
            self._recipes.pop()          # keep memory and disk in step
            raise
        return True

    def remove(self, recipe_id: Any) -> bool:
        """Remove by id. Returns False if it was not saved."""
        rid = str(recipe_id)
        for index, r in enumerate(self._recipes):
            if r.id == rid:
                removed = self._recipes.pop(index)
                try:
                    self._save()
                except StorageError:
                    self._recipes.insert(index, removed)
                    raise
                return True
        return False
