import streamlit as st

st.set_page_config(page_title="Smart Meal Planner", page_icon="🍽️", layout="wide")

# Shared data that every page can read and change
defaults = {
    "selected_recipe": None,  # the recipe being viewed
    "meal_plan": {},          # e.g. {"Monday": [recipe, ...]}
    "servings": 4,            # number of people
    "favourites": [],         # saved recipes
    "ai_cache": {},           # AI results saved per recipe id
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

st.title("🍽️ Smart Meal Planner")
st.write("Search recipes, plan your week and get a shopping list.")