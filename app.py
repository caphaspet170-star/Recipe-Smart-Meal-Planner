

import streamlit as st

st.set_page_config(
    page_title="Recipe & Smart Meal Planner",
    page_icon="🍲",
    layout="wide"
)

st.title("🍲 Recipe & Smart Meal Planner")

st.write(
    "Plan your meals, organise your shopping "
    "and save your favourite recipes."
)

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a section",
    ["Meal Planner", "Shopping List", "Favourites"]
)

if page == "Meal Planner":
    st.header("📅 My Weekly Meal Plan")
    st.write("Organise your meals for the week.")

elif page == "Shopping List":
    st.header("🛒 My Shopping List")
    st.write("View ingredients from your planned meals.")

elif page == "Favourites":
    st.header("❤️ My Favourite Recipes")
    st.write("View your saved favourite recipes.")
