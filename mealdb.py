import requests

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

        for i in range(1,21):
            ingredient = meal[f'strIngredient{i}'].strip()
            measure = meal[f'strMeasure{i}'].strip()

            if ingredient and measure:
                ingredients[ingredient] = measure

        if len(ingredients) > 0:
            food.append({
                'name': meal.get('strMeal'),
                'instructions': meal.get('strInstructions'),
                'ingredients' : ingredients})
        return food


test = MealDBClient()
print(test.name_search('meat balls'))