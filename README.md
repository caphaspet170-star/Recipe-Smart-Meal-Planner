# Recipe & Smart Meal Planner

A Streamlit app for finding recipes, planning a week of meals and turning that plan into one shopping list.

Recipes come from [TheMealDB](https://www.themealdb.com/api.php). Google's Gemini AI rewrites the cooking instructions as simple steps, rates how difficult the recipe is and suggests cheaper or locally available substitutes for its ingredients.

## Features

- **Search** for meals by name, main ingredient or category.
- **View a recipe** with its picture, ingredients, measures, category and instructions.
- **Simplify with AI**: one button sends the recipe to Gemini and shows simple steps, a difficulty level (Easy, Medium or Hard) and ingredient substitutes. The result is cached, so viewing the same recipe again doesn't make another API call.
- **Meal plan**: add recipes to breakfast, lunch or dinner on any day of the week, remove them, and save or load named plans.
- **Shopping list**: combines the ingredients of every planned meal into one list and scales the quantities to the number of people. You can download it as JSON or CSV, or save it to the `data` folder.
- **Favourites**: save recipes you like. They're kept in a file, so they're still there after you restart the app.

## Setup

You need Python 3.10 or later.

1. Clone the repository and move into it:

   ```
   git clone https://github.com/caphaspet170-star/Recipe-Smart-Meal-Planner.git
   cd Recipe-Smart-Meal-Planner
   ```

2. Create and activate a virtual environment:

   ```
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS / Linux
   ```

3. Install the packages:

   ```
   pip install -r requirements.txt
   ```

4. Optional: add a Gemini API key. This is only needed for the "Simplify with AI" button; the rest of the app works without it. Get a free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey), then create a file named `.env` in the project folder containing:

   ```
   GEMINI_API_KEY=your_key_here
   ```

   `.env` is listed in `.gitignore`, so the key is never pushed to GitHub. TheMealDB needs no key, because the app uses its free test key.

5. Run the app:

   ```
   streamlit run app.py
   ```

   It opens in your browser at http://localhost:8501.

## How to use it

1. Go to **Search** and look for a meal, for example "Arrabiata" by name, "chicken" by ingredient or "Seafood" by category.
2. Click **View** to open the recipe. From there you can add it to your favourites, add it to a day in your meal plan or click **Simplify with AI**.
3. Open **Meal Plan** to see your week. Save it under a name so you can load it again later.
4. Open **Shopping List**, enter the number of people and download the list.

## Project structure

| File | What it does |
|---|---|
| `app.py` | Home page and page setup |
| `state.py` | Shared session data used by every page |
| `pages/1_Search.py` | Search by name, ingredient or category |
| `pages/2_Recipe.py` | Recipe details, favourites, add to plan, AI assistant |
| `pages/3_Meal_Plan.py` | Weekly plan, save and load |
| `pages/4_Shopping_List.py` | Combined, scaled shopping list and downloads |
| `pages/5_Favourites.py` | Saved recipes |
| `mealdb.py` | `MealDBClient`: requests to TheMealDB and Gemini |
| `recipe_model.py` | `Recipe` class and conversions between data formats |
| `meal_planner.py` | Creating and editing the weekly plan |
| `shopping_List.py` | `ShoppingListGenerator`: parsing measures, combining, scaling, saving |
| `storage.py` | Saving and loading meal plans and favourites as JSON |
| `tests/`, `test_meal_planner.py` | Unit tests |

Saved plans, favourites and shopping lists go in a `data` folder, which is created automatically and not pushed to GitHub.

## Python concepts used

- **OOP:** `MealDBClient`, `Recipe`, `Ingredient`, `ShoppingListGenerator` and `FavouritesStore` classes.
- **File handling:** meal plans and favourites are saved as JSON, and shopping lists as JSON or CSV.
- **Exception handling:** unknown meals, empty searches, failed API requests, AI errors, invalid numbers of people and corrupt save files all show a message instead of crashing the app. The project defines its own exceptions, such as `ShoppingListError`, `StorageError` and `RecipeError`.
- **Regular expressions:** extracting quantities and units from measures like `2 tbsp`, `500g` and `1 1/2 cups`, cleaning ingredient names, validating the number of people and validating plan names.

## Notes and limitations

- TheMealDB doesn't say how many people a recipe serves, so the app assumes 4 and scales from that.
- Measures without a number, such as "pinch" or "to taste", are listed but not scaled.
- The same ingredient in different units, such as grams and cups, is kept on separate lines, because they can't simply be added together.
- Ingredient and category searches show the first 10 matches.
- The Gemini free tier allows only a limited number of requests per minute. If the AI button fails, wait a moment and try again.

## Running the tests

```
python -m unittest discover -s . -p "test_*.py"
python -m unittest discover -s tests -t .
```
