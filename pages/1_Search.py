import streamlit as st
from mealdb import MealDBClient
from recipe_model import to_frontend_dict
from state import init_state

init_state()
client = MealDBClient()

st.title("🔍 Search Meals")

mode = st.radio("Search by", ["Name", "Ingredient", "Category"], horizontal=True)

with st.form("search_form"):
    query = st.text_input(f"Enter a {mode.lower()}")
    submitted = st.form_submit_button("Search")

if submitted:
    st.session_state["results"] = None
    try:
        with st.spinner("Searching..."):
            if mode == "Name":
                meal = client.name_search(query)
                if not meal:
                    raise ValueError(f"No full recipe found for '{query}'.")
                # name search already gives the full recipe
                st.session_state["results"] = [to_frontend_dict(meal)]
            elif mode == "Ingredient":
                st.session_state["results"] = client.search_by_ingredient(query)
            else:
                st.session_state["results"] = client.search_by_category(query)
    except ValueError as e:
        # empty search box or nothing found
        st.warning(str(e))
    except RuntimeError as e:
        # no internet or TheMealDB is down
        st.error(f"Could not reach the recipe service. {e}")

results = st.session_state.get("results")

if results:
    st.write(f"{len(results)} meal(s) found")
    for meal in results:
        col1, col2, col3 = st.columns([1, 4, 1])
        if meal.get("thumbnail"):
            col1.image(meal["thumbnail"], width=90)
        col2.subheader(meal["name"])
        if meal.get("category"):
            col2.caption(meal["category"])

        if col3.button("View", key=f'view_{meal["id"]}'):
            try:
                if "ingredients" in meal:
                    recipe = meal
                else:
                    # ingredient and category results only have id, name and picture
                    recipe = to_frontend_dict(client.id_search(meal["id"]))
            except (ValueError, RuntimeError) as e:
                st.error(f"Could not open this recipe. {e}")
            else:
                st.session_state.selected_recipe = recipe
                st.switch_page("pages/2_Recipe.py")
