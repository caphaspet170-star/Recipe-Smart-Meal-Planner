
DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

MEAL_TYPES = [
    "Breakfast",
    "Lunch",
    "Dinner"
]


def create_meal_plan():
    """Create an empty weekly meal plan."""
    return {
        day: {
            meal_type: []
            for meal_type in MEAL_TYPES
        }
        for day in DAYS
    }

def add_recipe(meal_plan, day, meal_type, recipe):
    """Add a recipe to a selected day and meal category."""

    if day not in DAYS:
        raise ValueError("Invalid day selected.")

    if meal_type not in MEAL_TYPES:
        raise ValueError("Invalid meal category.")

    if not isinstance(recipe, dict) or not recipe.get("name"):
        raise ValueError("Invalid recipe. A recipe name is required.")

    meal_plan[day][meal_type].append(recipe)

    return meal_plan


def remove_recipe(meal_plan, day, meal_type, recipe_id):
    """Remove a recipe from a selected day and meal category."""

    if day not in DAYS:
        raise ValueError("Invalid day selected.")

    if meal_type not in MEAL_TYPES:
        raise ValueError("Invalid meal category.")

    if not recipe_id:
        raise ValueError("Please provide a recipe ID.")

    recipes = meal_plan[day][meal_type]

    for recipe in recipes:
        if str(recipe.get("id")) == str(recipe_id):
            recipes.remove(recipe)
            return True

    return False


def view_daily_meals(meal_plan, day):
    """Return all planned meals for a selected day."""

    if day not in DAYS:
        raise ValueError("Invalid day selected.")

    return meal_plan[day]


def view_weekly_plan(meal_plan):
    """Return the complete weekly meal plan."""
    return meal_plan
