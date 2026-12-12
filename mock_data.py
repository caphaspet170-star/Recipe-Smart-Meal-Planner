MOCK_RECIPES = [
    {
        "id": "1",
        "name": "Jollof Rice",
        "category": "Side",
        "cuisine": "Nigerian",
        "instructions": "Fry onions and tomato paste. Add stock and rice. Cook on low heat until soft.",
        "thumbnail": "",
        "ingredients": [
            {"name": "rice", "measure": "2 cups"},
            {"name": "tomatoes", "measure": "4"},
            {"name": "onion", "measure": "1"},
        ],
    },
    {
        "id": "2",
        "name": "Chicken Curry",
        "category": "Chicken",
        "cuisine": "Indian",
        "instructions": "Brown the chicken. Add curry powder, onion and coconut milk. Simmer for 30 minutes.",
        "thumbnail": "",
        "ingredients": [
            {"name": "chicken", "measure": "500g"},
            {"name": "onion", "measure": "1"},
            {"name": "curry powder", "measure": "2 tbsp"},
        ],
    },
    {
        "id": "3",
        "name": "Fried Rice",
        "category": "Side",
        "cuisine": "Chinese",
        "instructions": "Stir-fry vegetables and chicken. Add cooked rice and soy sauce. Toss until hot.",
        "thumbnail": "",
        "ingredients": [
            {"name": "rice", "measure": "1 1/2 cups"},
            {"name": "chicken", "measure": "200g"},
            {"name": "soy sauce", "measure": "2 tbsp"},
        ],
    },
]


def search_meals(query, mode):
    """Fake search. Later this is replaced by MealDBClient."""
    q = query.strip().lower()
    results = []
    for recipe in MOCK_RECIPES:
        if mode == "Name" and q in recipe["name"].lower():
            results.append(recipe)
        elif mode == "Ingredient" and any(q in i["name"].lower() for i in recipe["ingredients"]):
            results.append(recipe)
        elif mode == "Category" and q == recipe["category"].lower():
            results.append(recipe)
    return results


import time


class AIServiceError(Exception):
    """Stand-in. The real one will come from the Gemini helper."""


def mock_ai_analysis(recipe):
    """Fake Gemini response in the agreed format."""
    time.sleep(1)  # pretend the AI takes a moment
    return {
        "simple_steps": [
            f"Gather and wash all the ingredients for {recipe['name']}.",
            "Chop everything and measure out your quantities.",
            "Cook following the original method, tasting as you go.",
            "Serve hot.",
        ],
        "difficulty": "Easy",
        "substitutes": [
            {
                "original": recipe["ingredients"][0]["name"],
                "substitute": "a cheaper local alternative",
                "reason": "Easier to find in local markets",
            }
        ],
    }