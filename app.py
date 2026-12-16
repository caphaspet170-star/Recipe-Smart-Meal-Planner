import streamlit as st
from state import init_state

st.set_page_config(page_title="Smart Meal Planner", page_icon="🍽️", layout="wide")
init_state()

st.title("🍽️ Smart Meal Planner")
st.write("Search recipes, plan your week and get a shopping list.")
