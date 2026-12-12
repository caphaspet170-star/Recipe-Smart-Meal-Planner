import streamlit as st
from mock_data import search_meals

st.title("🔍 Search Meals")

mode = st.radio("Search by", ["Name", "Ingredient", "Category"], horizontal=True)

with st.form("search_form"):
    query = st.text_input(f"Enter a {mode.lower()}")
    submitted = st.form_submit_button("Search")

if submitted:
    if not query.strip():
        st.warning("Please type something to search.")
    else:
        st.session_state["results"] = search_meals(query, mode)

results = st.session_state.get("results")

if results is not None:
    if not results:
        st.info("No meals found. Try another search.")
    for recipe in results:
        col1, col2 = st.columns([4, 1])
        col1.subheader(recipe["name"])
        col1.caption(f'{recipe["category"]} • {recipe["cuisine"]}')
        if col2.button("View", key=f'view_{recipe["id"]}'):
            st.session_state.selected_recipe = recipe
            st.switch_page("pages/2_Recipe.py")