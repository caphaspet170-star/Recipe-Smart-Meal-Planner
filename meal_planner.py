
DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

MEAL_TYPES = [
    "Breakfast",
    "Lunch",
    "Dinner"
]


def create_meal_plan():
    """Create an empty weekly meal plan."""
    return {
        day: {
            meal_type: []
            for meal_type in MEAL_TYPES
        }
        for day in DAYS
    }
