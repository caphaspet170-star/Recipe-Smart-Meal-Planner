import unittest

from recipe_model import (
    Recipe,
    RecipeError,
    flatten_plan,
    from_dict,
    from_mealdb_raw,
    make_id,
    to_frontend_dict,
    to_planner_recipe,
    to_recipe,
    to_scaler_ingredients,
    to_shopping_recipe,
)

RAW_MEAL = {
    "idMeal": "52772",
    "strMeal": "Teriyaki Chicken Casserole",
    "strCategory": "Chicken",
    "strArea": "Japanese",
    "strInstructions": "Preheat oven. Mix. Bake.",
    "strMealThumb": "https://example.com/t.jpg",
    "strIngredient1": "soy sauce",
    "strMeasure1": "3/4 cup",
    "strIngredient2": "water",
    "strMeasure2": "",          # blank measure must be kept
    "strIngredient3": "brown sugar",
    "strMeasure3": None,        # null measure must not crash
    "strIngredient4": None,     # null ingredient slot is skipped
    "strMeasure4": None,
    "strIngredient5": "",
    "strMeasure5": " ",
}

CLIENT_DICT = {
    "name": "Meatballs",
    "id": "1",
    "category": "Beef",
    "thumbnail": "t.jpg",
    "instructions": "Roll and fry.",
    "ingredients": {"Beef": "500g", "Onion": "1", "Salt": "1/2 tsp"},
}


class TestFromMealDBRaw(unittest.TestCase):
    def test_maps_fields_including_area(self):
        r = from_mealdb_raw(RAW_MEAL)
        self.assertEqual(r.id, "52772")
        self.assertEqual(r.name, "Teriyaki Chicken Casserole")
        self.assertEqual(r.category, "Chicken")
        self.assertEqual(r.area, "Japanese")
        self.assertEqual(r.thumbnail, "https://example.com/t.jpg")

    def test_handles_null_and_blank_slots(self):
        r = from_mealdb_raw(RAW_MEAL)
        self.assertEqual(
            [(i.name, i.measure) for i in r.ingredients],
            [("soy sauce", "3/4 cup"), ("water", ""), ("brown sugar", "")],
        )

    def test_missing_name_raises(self):
        with self.assertRaises(RecipeError):
            from_mealdb_raw({"idMeal": "1", "strMeal": "  "})


class TestFromDict(unittest.TestCase):
    def test_client_dict_with_ingredient_dict(self):
        r = from_dict(CLIENT_DICT)
        self.assertEqual(r.name, "Meatballs")
        self.assertEqual([(i.name, i.measure) for i in r.ingredients],
                         [("Beef", "500g"), ("Onion", "1"), ("Salt", "1/2 tsp")])

    def test_branch_key_variants(self):
        r = from_dict({"name": "X", "country": "Nigeria", "image": "i.jpg",
                       "ingredients": {"Rice": "1 cup"}})
        self.assertEqual(r.area, "Nigeria")
        self.assertEqual(r.thumbnail, "i.jpg")

    def test_mock_data_shape(self):
        r = from_dict({"id": "2", "name": "Chicken Curry", "cuisine": "Indian",
                       "ingredients": [{"name": "chicken", "measure": "500g"}]})
        self.assertEqual(r.area, "Indian")
        self.assertEqual(r.ingredients[0].measure, "500g")

    def test_one_item_list_is_unwrapped(self):
        self.assertEqual(from_dict([CLIENT_DICT]).name, "Meatballs")

    def test_empty_list_raises(self):
        with self.assertRaises(RecipeError):
            from_dict([])

    def test_missing_name_raises(self):
        with self.assertRaises(RecipeError):
            from_dict({"ingredients": {"Rice": "1 cup"}})

    def test_not_a_dict_raises(self):
        with self.assertRaises(RecipeError):
            from_dict("Jollof Rice")

    def test_bare_string_ingredient_entries_are_rejected(self):
        with self.assertRaises(RecipeError):
            from_dict({"name": "X", "ingredients": ["Beef", "Onion"]})

    def test_tuple_ingredients(self):
        r = from_dict({"name": "X", "ingredients": [("Rice", "1 cup"), ("Salt",)]})
        self.assertEqual([(i.name, i.measure) for i in r.ingredients],
                         [("Rice", "1 cup"), ("Salt", "")])

    def test_id_fallback_is_stable(self):
        a, b = from_dict({"name": "Jollof Rice"}), from_dict({"name": "Jollof Rice"})
        self.assertEqual(a.id, "local-jollof-rice")
        self.assertEqual(a.id, b.id)

    def test_numeric_id_becomes_string(self):
        self.assertEqual(from_dict({"name": "X", "id": 52772}).id, "52772")

    def test_recipe_passthrough(self):
        r = from_dict(CLIENT_DICT)
        self.assertIs(to_recipe(r), r)

    def test_round_trip(self):
        r = from_mealdb_raw(RAW_MEAL)
        self.assertEqual(Recipe.from_dict(r.to_dict()), r)


class TestMakeId(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(make_id("  Ofada Rice & Stew! "), "local-ofada-rice-stew")

    def test_empty(self):
        self.assertEqual(make_id(""), "local-recipe")


class TestAdapters(unittest.TestCase):
    def setUp(self):
        self.r = from_dict(CLIENT_DICT)

    def test_planner_shape(self):
        p = to_planner_recipe(self.r)
        self.assertEqual(p["id"], "1")
        self.assertEqual(p["name"], "Meatballs")
        self.assertEqual(p["ingredients"], {"Beef": "500g", "Onion": "1", "Salt": "1/2 tsp"})

    def test_shopping_shape(self):
        s = to_shopping_recipe(self.r)
        self.assertEqual(s["name"], "Meatballs")
        self.assertEqual(s["ingredients"][0], {"name": "Beef", "measure": "500g"})

    def test_scaler_shape(self):
        self.assertEqual(to_scaler_ingredients(self.r),
                         {"Beef": "500g", "Onion": "1", "Salt": "1/2 tsp"})

    def test_frontend_shape_matches_mock_data_keys(self):
        f = to_frontend_dict(from_mealdb_raw(RAW_MEAL))
        self.assertEqual(
            set(f), {"id", "name", "category", "cuisine", "instructions", "thumbnail", "ingredients"}
        )
        self.assertEqual(f["cuisine"], "Japanese")

    def test_adapters_accept_plain_dicts(self):
        self.assertEqual(to_shopping_recipe(CLIENT_DICT)["name"], "Meatballs")


class TestFlattenPlan(unittest.TestCase):
    def setUp(self):
        self.jollof = {"id": "1", "name": "Jollof Rice", "ingredients": {"Rice": "2 cups"}}
        self.soup = {"id": "2", "name": "Egusi Soup", "ingredients": {"Egusi": "200g"}}

    def test_planner_shape(self):
        plan = {
            "Monday": {"Breakfast": [], "Lunch": [self.jollof], "Dinner": [self.soup]},
            "Tuesday": {"Breakfast": [], "Lunch": [], "Dinner": []},
        }
        flat = flatten_plan(plan)
        self.assertEqual(list(flat), ["Monday"])               # empty day dropped
        self.assertEqual([r["name"] for r in flat["Monday"]], ["Jollof Rice", "Egusi Soup"])

    def test_simple_shape(self):
        flat = flatten_plan({"Monday": [self.jollof]})
        self.assertEqual(flat["Monday"][0]["ingredients"], [{"name": "Rice", "measure": "2 cups"}])

    def test_same_recipe_twice_is_listed_twice(self):
        plan = {"Monday": {"Lunch": [self.jollof]}, "Friday": {"Lunch": [self.jollof]}}
        flat = flatten_plan(plan)
        self.assertEqual(sum(len(v) for v in flat.values()), 2)

    def test_does_not_modify_input(self):
        plan = {"Monday": {"Lunch": [self.jollof]}}
        flatten_plan(plan)
        self.assertEqual(plan, {"Monday": {"Lunch": [self.jollof]}})

    def test_bad_input(self):
        with self.assertRaises(RecipeError):
            flatten_plan([])
        with self.assertRaises(RecipeError):
            flatten_plan({"Monday": "Jollof Rice"})


if __name__ == "__main__":
    unittest.main()
