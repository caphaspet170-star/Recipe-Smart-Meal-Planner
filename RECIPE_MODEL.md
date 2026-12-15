# Shared recipe format and saving

Two new modules, `recipe_model.py` and `storage.py`. They add to the project
without changing any existing file: each module keeps its own input format and
you convert at the edges.

## The recipe format

| Field | Meaning |
|---|---|
| `id` | TheMealDB id as a string, or `local-<name>` if there isn't one |
| `name` | required |
| `category` | e.g. `Beef` |
| `area` | cuisine/region, e.g. `Nigerian` (TheMealDB field is `strArea`, not `strCountry`) |
| `thumbnail` | image URL, may be empty |
| `instructions` | original text, may be empty |
| `ingredients` | list of `Ingredient(name, measure)` |

## Converting between the shapes already in the project

| You have | Call | You get |
|---|---|---|
| `MealDBClient` result, raw TheMealDB JSON, mock recipe, saved JSON | `to_recipe(x)` | `Recipe` |
| a `Recipe` or any of the above | `to_planner_recipe(x)` | dict for `meal_planner.add_recipe()` |
| | `to_shopping_recipe(x)` | dict for `ShoppingListGenerator.add_recipe()` |
| | `to_scaler_ingredients(x)` | `{"Beef": "500g"}` for `QuantityScaler` |
| | `to_frontend_dict(x)` | same keys as `mock_data.py`, so Streamlit pages need no changes |
| planner's weekly plan | `flatten_plan(plan)` | `{day: [recipes]}` for `ShoppingListGenerator.generate()` |

```python
from recipe_model import to_recipe, to_planner_recipe, flatten_plan
from shopping_List import ShoppingListGenerator

recipe = to_recipe(client.id_search(52772))
meal_planner.add_recipe(plan, "Monday", "Lunch", to_planner_recipe(recipe))

gen = ShoppingListGenerator(people=4)
gen.generate(flatten_plan(plan), base_servings=2)
```

## Saving

```python
from storage import FavouritesStore, plan_path, save_meal_plan, load_meal_plan, list_plans

# plans (named, saved under data/)
save_meal_plan(st.session_state.meal_plan, plan_path("week 1"))
st.session_state.meal_plan = load_meal_plan(plan_path("week 1"), default={})
list_plans()                      # ["week 1", ...]

# favourites (saved on every change, no duplicates)
favs = FavouritesStore()          # data/favourites.json
favs.add(recipe)                  # False if already saved
favs.remove(recipe.id)
favs.all()                        # list of Recipe
```

`StorageError` is raised for unreadable, corrupt or invalid files. A corrupt
file is never overwritten, so show the message and let the user decide.

## Notes

- Add `data/` to `.gitignore` so saved plans aren't committed.
- Ingredients with a blank measure are kept (`MealDBClient` drops them).
- `to_planner_recipe` and `to_scaler_ingredients` use a `{name: measure}` dict,
  so an ingredient that appears twice in one recipe collapses to one entry.

## Run the tests

From the project root:

```bash
python -m unittest discover -s tests -t .
```

The integration tests skip themselves if `shopping_List.py` or
`meal_planner.py` aren't on your branch.
