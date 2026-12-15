import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import storage
from recipe_model import from_dict
from storage import (
    FavouritesStore,
    StorageError,
    list_plans,
    load_meal_plan,
    plan_path,
    save_meal_plan,
)

JOLLOF = {"id": "1", "name": "Jollof Rice", "ingredients": {"Rice": "2 cups"}}
SOUP = {"id": "2", "name": "Egusi Soup", "ingredients": {"Egusi": "200g"}}


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)


class TestMealPlanStorage(TempDirCase):
    def plan(self):
        return {
            "Monday": {"Breakfast": [], "Lunch": [JOLLOF], "Dinner": [SOUP]},
            "Tuesday": {"Breakfast": [], "Lunch": [], "Dinner": []},
        }

    def test_round_trip(self):
        path = self.dir / "p.json"
        save_meal_plan(self.plan(), path)
        self.assertEqual(load_meal_plan(path), self.plan())

    def test_missing_file_returns_default(self):
        self.assertEqual(load_meal_plan(self.dir / "nope.json", default={}), {})
        self.assertIsNone(load_meal_plan(self.dir / "nope.json"))

    def test_creates_folder_and_leaves_no_temp_files(self):
        path = self.dir / "sub" / "dir" / "p.json"
        save_meal_plan(self.plan(), path)
        self.assertTrue(path.exists())
        self.assertEqual([p.name for p in path.parent.iterdir()], ["p.json"])

    def test_recipe_objects_are_saved_as_dicts(self):
        path = self.dir / "p.json"
        plan = {"Monday": {"Lunch": [from_dict(JOLLOF)]}}
        save_meal_plan(plan, path)
        saved = load_meal_plan(path)
        self.assertEqual(saved["Monday"]["Lunch"][0]["name"], "Jollof Rice")
        self.assertEqual(saved["Monday"]["Lunch"][0]["ingredients"],
                         [{"name": "Rice", "measure": "2 cups"}])

    def test_simple_day_list_shape_is_supported(self):
        path = self.dir / "p.json"
        save_meal_plan({"Monday": [JOLLOF]}, path)
        self.assertEqual(load_meal_plan(path), {"Monday": [JOLLOF]})

    def test_invalid_plans_are_rejected_before_writing(self):
        path = self.dir / "p.json"
        for bad in ([], {"Monday": {"Lunch": "Jollof"}}, {"Monday": {"Lunch": [{"id": "1"}]}},
                    {"Monday": [None]}):
            with self.assertRaises(StorageError):
                save_meal_plan(bad, path)
        self.assertFalse(path.exists())

    def test_unserialisable_data_raises_and_keeps_old_file(self):
        path = self.dir / "p.json"
        save_meal_plan(self.plan(), path)
        bad = {"Monday": {"Lunch": [{"name": "X", "extra": object()}]}}
        with self.assertRaises(StorageError):
            save_meal_plan(bad, path)
        self.assertEqual(load_meal_plan(path), self.plan())
        self.assertEqual([p.name for p in self.dir.iterdir()], ["p.json"])

    def test_corrupt_file_raises_and_is_not_overwritten(self):
        path = self.dir / "p.json"
        path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(StorageError):
            load_meal_plan(path)
        self.assertEqual(path.read_text(encoding="utf-8"), "{not json")

    def test_wrong_file_type_raises(self):
        path = self.dir / "p.json"
        path.write_text(json.dumps({"version": 1, "type": "favourites", "recipes": []}),
                        encoding="utf-8")
        with self.assertRaises(StorageError):
            load_meal_plan(path)

    def test_newer_format_version_raises(self):
        path = self.dir / "p.json"
        path.write_text(json.dumps({"version": 99, "type": "meal_plan", "plan": {}}),
                        encoding="utf-8")
        with self.assertRaises(StorageError):
            load_meal_plan(path)


class TestPlanNames(TempDirCase):
    def test_valid_names(self):
        self.assertEqual(plan_path("week 1", self.dir), self.dir / "plan_week 1.json")
        self.assertEqual(plan_path("my-plan_2", self.dir), self.dir / "plan_my-plan_2.json")

    def test_unsafe_names_are_rejected(self):
        for bad in ["", "../x", "a/b", "a\\b", "..", ".hidden", " lead", "x" * 65, "na\x00me", None]:
            with self.assertRaises(StorageError, msg=repr(bad)):
                plan_path(bad, self.dir)

    def test_list_plans(self):
        self.assertEqual(list_plans(self.dir / "missing"), [])
        for name in ["week 2", "week 1"]:
            save_meal_plan({"Monday": [JOLLOF]}, plan_path(name, self.dir))
        (self.dir / "favourites.json").write_text("{}", encoding="utf-8")
        (self.dir / "plan_.bad.json").write_text("{}", encoding="utf-8")
        self.assertEqual(list_plans(self.dir), ["week 1", "week 2"])


class TestFavourites(TempDirCase):
    def store(self):
        return FavouritesStore(self.dir / "favs.json")

    def test_add_and_list(self):
        s = self.store()
        self.assertTrue(s.add(JOLLOF))
        self.assertEqual([r.name for r in s.all()], ["Jollof Rice"])
        self.assertTrue(s.is_favourite("1"))
        self.assertTrue(s.is_favourite(1))

    def test_no_duplicates(self):
        s = self.store()
        self.assertTrue(s.add(JOLLOF))
        self.assertFalse(s.add(JOLLOF))
        self.assertEqual(len(s.all()), 1)

    def test_persists_across_instances(self):
        self.store().add(JOLLOF)
        again = self.store()
        self.assertEqual(again.ids(), ["1"])
        self.assertEqual(again.all()[0].ingredients[0].measure, "2 cups")

    def test_remove(self):
        s = self.store()
        s.add(JOLLOF)
        s.add(SOUP)
        self.assertTrue(s.remove("1"))
        self.assertFalse(s.remove("1"))
        self.assertEqual(self.store().ids(), ["2"])

    def test_empty_store_when_no_file(self):
        self.assertEqual(self.store().all(), [])
        self.assertFalse((self.dir / "favs.json").exists())

    def test_failed_save_rolls_back_add_and_remove(self):
        s = self.store()
        s.add(JOLLOF)
        with mock.patch.object(storage, "_write_json", side_effect=StorageError("disk full")):
            with self.assertRaises(StorageError):
                s.add(SOUP)
            self.assertEqual(s.ids(), ["1"])
            with self.assertRaises(StorageError):
                s.remove("1")
            self.assertEqual(s.ids(), ["1"])

    def test_corrupt_file_raises(self):
        (self.dir / "favs.json").write_text("nope", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store()

    def test_invalid_saved_recipe_raises(self):
        (self.dir / "favs.json").write_text(
            json.dumps({"version": 1, "type": "favourites", "recipes": [{"id": "1"}]}),
            encoding="utf-8",
        )
        with self.assertRaises(StorageError):
            self.store()

    def test_missing_recipe_list_raises(self):
        (self.dir / "favs.json").write_text(
            json.dumps({"version": 1, "type": "favourites"}), encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store()


if __name__ == "__main__":
    unittest.main()
