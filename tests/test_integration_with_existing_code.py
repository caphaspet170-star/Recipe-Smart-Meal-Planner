"""
Checks that the new modules plug into code that already exists on main,
without that code being changed. Skipped automatically if a module is absent.
"""

import unittest

from recipe_model import flatten_plan, to_shopping_recipe

try:
    from shopping_List import ShoppingListGenerator
except ImportError:          # shopping_List.py not on this branch
    ShoppingListGenerator = None


@unittest.skipIf(ShoppingListGenerator is None, "shopping_List.py not found")
class TestShoppingListIntegration(unittest.TestCase):
    CLIENT_RECIPE = {            # the shape MealDBClient returns
        "name": "Meatballs",
        "ingredients": {"Beef": "500g", "Onion": "1", "Salt": "1/2 tsp"},
    }

    def items(self, gen):
        return {(i["name"], i["unit"]): i["quantity"] for i in gen.get_items()}

    def test_client_recipe_scales_through_adapter(self):
        gen = ShoppingListGenerator(people=4)
        gen.add_recipe(to_shopping_recipe(self.CLIENT_RECIPE), base_servings=2)
        self.assertEqual(
            self.items(gen),
            {("beef", "g"): 1000.0, ("onion", ""): 2.0, ("salt", "tsp"): 1.0},
        )

    def test_weekly_plan_to_combined_shopping_list(self):
        jollof = {"id": "1", "name": "Jollof Rice",
                  "ingredients": {"rice": "2 cups", "tomatoes": "4"}}
        fried = {"id": "3", "name": "Fried Rice",
                 "ingredients": {"rice": "1 1/2 cups", "chicken": "200g"}}
        plan = {
            "Monday": {"Breakfast": [], "Lunch": [jollof], "Dinner": []},
            "Tuesday": {"Breakfast": [], "Lunch": [], "Dinner": [fried]},
            "Wednesday": {"Breakfast": [], "Lunch": [], "Dinner": []},
        }

        gen = ShoppingListGenerator(people=4)
        problems = gen.generate(flatten_plan(plan), base_servings=2)

        self.assertEqual(problems, [])
        self.assertEqual(
            self.items(gen),
            {("chicken", "g"): 400.0, ("rice", "cup"): 7.0, ("tomatoes", ""): 8.0},
        )
        rice = next(i for i in gen.get_items() if i["name"] == "rice")
        self.assertEqual(rice["recipes"], ["Fried Rice", "Jollof Rice"])


try:
    import meal_planner
except ImportError:          # meal_planner.py is on feature-meal-planner, not on main yet
    meal_planner = None


@unittest.skipIf(
    ShoppingListGenerator is None or meal_planner is None,
    "needs shopping_List.py and meal_planner.py (merge feature-meal-planner first)",
)
class TestPlannerIntegration(unittest.TestCase):
    def test_real_planner_plan_feeds_shopping_list(self):
        from recipe_model import from_mealdb_raw, to_planner_recipe

        raw = {"idMeal": "52772", "strMeal": "Teriyaki Chicken", "strIngredient1": "soy sauce",
               "strMeasure1": "3/4 cup", "strIngredient2": None, "strMeasure2": None}
        recipe = to_planner_recipe(from_mealdb_raw(raw))

        plan = meal_planner.create_meal_plan()
        meal_planner.add_recipe(plan, "Monday", "Lunch", recipe)

        gen = ShoppingListGenerator(people=2)
        gen.generate(flatten_plan(plan), base_servings=2)
        self.assertEqual(
            [(i["name"], i["quantity"], i["unit"]) for i in gen.get_items()],
            [("soy sauce", 0.75, "cup")],
        )

        self.assertTrue(meal_planner.remove_recipe(plan, "Monday", "Lunch", "52772"))


if __name__ == "__main__":
    unittest.main()
