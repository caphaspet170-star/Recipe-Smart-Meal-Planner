import requests
import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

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
    
    
    def gemini_rewrite(self,instruction):
        prompt = f"""Rewrite the cooking instructions for this recipe into simple, well-structured numbered steps,step-by-step directions.
        Keep all measurements, temperatures, and cooking times accurate. The cooking is made in nigeria so suggest locally available alternatives for ingredients that may be hard to find.
        you may suggest a cheaper alternative of ingredient is the ingredient is really expensive ,if not dont.

        Original Instructions:
        {instruction}
        """
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return response.text.strip()




    def name_search(self,name):
        if not name or not name.strip():
            raise ValueError('Please enter a meal name')

        name = name.replace(' ','')

        data = self.make_request('search.php', {'s': name})
        meals = data.get('meals')

        if not meals:
            raise ValueError(f"No meals found for '{name}'.")

        food = []
        meal = meals[0]
        ingredients = {}
        instruction = meal.get('strInstructions')
        #Instructions = self.gemini_rewrite(instruction)

        for i in range(1,21):
            ingredient = meal[f'strIngredient{i}'].strip()
            measure = meal[f'strMeasure{i}'].strip()

            if ingredient and measure:
                ingredients[ingredient] = measure
        
        if len(ingredients) > 0:
            food.append({
                'name': meal.get('strMeal'),
                'id':meal.get('idMeal'),
                'category':meal.get('strCategory'),
                'country': meal.get('strCountry'),
                'image':meal.get('strMealThumb'),
                'instructions': meal.get('strInstructions'),
                'ingredients' : ingredients})
        return food

    def search_by_ingredient(self, ingredient):
        if not ingredient or not ingredient.strip():
            raise ValueError('Please enter a main ingredient.')

        ingredient = ingredient.strip().replace(" ", "_")
        data = self._get_json('filter.php', {'i': ingredient})
        meals = data.get('meals')
        if not meals:
            raise ValueError(f"No meals found with ingredient '{ingredient.strip()}'.")

        results = []
        for meal in meals:
            results.append({
                "name": meal['strMeal'],
                'id' : meal['idMeal'],
                "Country": meal['strCountry'],
                
            })
        return results
    
    def search_by_category(self, category):
            if not category or not category.strip():
                raise ValueError('Please enter a category.')
    
            data = self._get_json('filter.php', {'c': category.strip()})
            meals = data.get('meals')
            if not meals:
                raise ValueError(f"No meals found in category '{category.strip()}'.")
    
            results = []
            for meal in meals:
                results.append({
                    "name": meal['strMeal'],
                    'id' : meal['idMeal'],
                    "Country": meal['strCountry'],
                })
            return results

    def id_search(self,id):
            if not id:
                raise ValueError('Please enter a meal name')
    
            data = self.make_request('lookup.php', {'i': id})
            meal = data.get('meals')
    
            if not meal:
                raise ValueError(f"No meals found for Mealid '{id}'.")
    
            food = []
            ingredients = {}
            meal = meal[0]
            
    
            for i in range(1,21):
                ingredient = meal[f'strIngredient{i}'].strip()
                measure = meal[f'strMeasure{i}'].strip()
    
                if ingredient and measure:
                    ingredients[ingredient] = measure
    
            if len(ingredients) > 0:
                food.append({
                    'name': meal.get('strMeal'),
                    #'id':meal.get('idMeal'),
                    'category':meal.get('strCategory'),
                    'country': meal.get('strCountry'),
                    'image':meal.get('strMealThumb'),
                    'instructions': meal.get('strInstructions'),
                    'ingredients' : ingredients})
            return food

test = MealDBClient()
print(test.name_search('meat ball'))