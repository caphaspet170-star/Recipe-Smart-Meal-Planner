import requests
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

class MealDBClient:
    def __init__(self):
        self.base_url = 'https://www.themealdb.com/api/json/v1/1'

    def make_request(self, endpoint, params):
        try:
            response = requests.get(f'{self.base_url}/{endpoint}', params=params, timeout=10)
            if response.status_code != 200:
                raise RuntimeError(f'API error {response.status_code}: {response.reason}')
            return response.json()
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f'Network error while contacting TheMealDB: {e}')
        except ValueError:
            raise RuntimeError('Invalid JSON response received from TheMealDB.')
    
    
    def gemini_rewrite(self, instruction):

        load_dotenv()
        client = genai.Client()

        prompt = f"""Rewrite the cooking instructions for this recipe into simple, well-structured numbered steps.
        Keep all measurements, temperatures, and cooking times accurate.
        The meal is made in Nigeria, so suggest locally available or cheaper alternatives only if an ingredient is expensive or hard to find locally.
        then rate the recipe/food making on a difficulty level of easy,medium or hard.

        Return ONLY a JSON object with these exact keys:
        {{
            "simple_steps": ["Step 1", "Step 2"],
            "difficulty": "Easy, Medium, or Hard",
            "substitutes": ["Original ingredient - Cheaper Nigerian alternative"]
        }}

        Original Instructions:
        {instruction}
        """
        response = client.models.generate_content(
            model='gemini-3.5-flash-lite',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
            ),
        )
        return json.loads(response.text)

    def name_search(self,name):
        if not name or not name.strip():
            raise ValueError('Please enter a meal name')
        
        name = name.strip()

        data = self.make_request('search.php', {'s': name})
        meals = data.get('meals')
        
        if not meals:
            raise ValueError(f"No meals found for '{name}'.")
            
        food = {}
        meal = meals[0]
        for m in meals:
            title = (m.get('strMeal') or '').lower()
            if title == name.lower():
                meal = m
                break
            if title.startswith(name.lower()):
                meal = m
        ingredients = {}
        instruction = meal.get('strInstructions')
        #Instructions = self.gemini_rewrite(instruction)
        
        for i in range(1,21):
            ingredient = (meal.get(f'strIngredient{i}') or '').strip()
            measure = (meal.get(f'strMeasure{i}') or '').strip()
            
            if ingredient and measure:
                ingredients[ingredient] = measure
                
        if len(ingredients) > 0:
            food = {
                'name': meal.get('strMeal'),
                'category':meal.get('strCategory'),
                'thumbnail':meal.get('strMealThumb'),
                'instructions': meal.get('strInstructions'),
                'ingredients' : ingredients}
        return food

    def search_by_ingredient(self, ingredient):
        if not ingredient or not ingredient.strip():
            raise ValueError('Please enter a main ingredient.')

        ingredient = ingredient.strip()
        data = self.make_request('filter.php', {'i': ingredient})
        meals = data.get('meals')
        if not meals:
            raise ValueError(f"No meals found with ingredient '{ingredient.strip()}'.")

        results = []
        for meal in meals[:10]:
            results.append({
                "name": meal['strMeal'],
                'id' : meal['idMeal'],
                "thumbnail": meal['strMealThumb']
            })
        return results
    
    def search_by_category(self, category):
        if not category or not category.strip():
            raise ValueError('Please enter a category.')

        data = self.make_request('filter.php', {'c': category.strip()})
        meals = data.get('meals')
        if not meals:
            raise ValueError(f"No meals found in category '{category.strip()}'.")

        results = []
        for meal in meals[:10]:
            results.append({
                "name": meal['strMeal'],
                'id' : meal['idMeal'],
                "thumbnail": meal['strMealThumb'],
            })
        return results

    def id_search(self,id:int):
        if not id or not str(id).strip():
            raise ValueError('Please enter a meal ID')
        
        data = self.make_request('lookup.php', {'i': id})
        meals = data.get('meals')
        
        if not meals:
            raise ValueError(f"No meals found for Mealid '{id}'.")
            
        food = {}
        ingredients = {}
        meal = meals[0]
        
        
        for i in range(1,21):
            ingredient = (meal.get(f'strIngredient{i}') or '').strip()
            measure = (meal.get(f'strMeasure{i}') or '').strip()
            
            if ingredient and measure:
                ingredients[ingredient] = measure
                
        if len(ingredients) > 0:
            food = {
                'name': meal.get('strMeal'),
                'id':meal.get('idMeal'),
                'category':meal.get('strCategory'),
                'thumbnail':meal.get('strMealThumb'),
                'instructions': meal.get('strInstructions'),
                'ingredients' : ingredients}
        return food