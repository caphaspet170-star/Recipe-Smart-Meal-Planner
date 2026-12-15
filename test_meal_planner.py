
import unittest

from meal_planner import (
    create_meal_plan,
    add_recipe,
    remove_recipe,
    view_daily_meals,
    view_weekly_plan
)


class TestMealPlanner(unittest.TestCase):

    def setUp(self):
        self.plan = create_meal_plan()
        self.recipe = {
            "id": "52772",
            "name": "Jollof Rice",
            "ingredients": {
                "Rice": "2 cups",
                "Tomato": "3"
            }
        }

    def test_create_meal_plan(self):
        self.assertEqual(len(self.plan), 7)
        self.assertIn("Monday", self.plan)
        self.assertIn("Sunday", self.plan)

    def test_add_recipe(self):
        add_recipe(self.plan, "Monday", "Lunch", self.recipe)

        self.assertEqual(
            self.plan["Monday"]["Lunch"][0]["name"],
            "Jollof Rice"
        )

    def test_remove_recipe(self):
        add_recipe(self.plan, "Monday", "Lunch", self.recipe)

        result = remove_recipe(
            self.plan, "Monday", "Lunch", "52772"
        )

        self.assertTrue(result)
        self.assertEqual(self.plan["Monday"]["Lunch"], [])

    def test_remove_nonexistent_recipe(self):
        result = remove_recipe(
            self.plan, "Monday", "Lunch", "99999"
        )

        self.assertFalse(result)

    def test_view_daily_meals(self):
        add_recipe(self.plan, "Monday", "Lunch", self.recipe)

        daily_meals = view_daily_meals(self.plan, "Monday")

        self.assertEqual(len(daily_meals["Lunch"]), 1)

    def test_view_weekly_plan(self):
        add_recipe(self.plan, "Monday", "Lunch", self.recipe)

        weekly_plan = view_weekly_plan(self.plan)

        self.assertEqual(len(weekly_plan), 7)

    def test_invalid_day(self):
        with self.assertRaises(ValueError):
            add_recipe(self.plan, "Funday", "Lunch", self.recipe)

    def test_invalid_meal_type(self):
        with self.assertRaises(ValueError):
            add_recipe(self.plan, "Monday", "Supper", self.recipe)


if __name__ == "__main__":
    unittest.main()
