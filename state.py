import streamlit as st
from meal_planner import create_meal_plan


def init_state():
    """Set the shared session data. Every page calls this first, so a page
    still works if the user refreshes the browser while on it."""
    defaults = {
        "selected_recipe": None,          # the recipe being viewed
        "meal_plan": create_meal_plan(),  # {"Monday": {"Breakfast": [recipe, ...], ...}, ...}
        "servings": 4,                    # number of people
        "ai_cache": {},                   # AI results saved per recipe id
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
