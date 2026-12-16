import streamlit as st
from mealdb import MealDBClient
from storage import FavouritesStore, StorageError
from meal_planner import DAYS, MEAL_TYPES, add_recipe
from state import init_state

init_state()
recipe = st.session_state.selected_recipe

st.title("📖 Recipe")

# If the user opens this page without choosing a meal
if recipe is None:
    st.info("No recipe selected yet. Search for a meal first.")
    if st.button("Go to Search"):
        st.switch_page("pages/1_Search.py")
    st.stop()

st.header(recipe["name"])
details = [d for d in (recipe["category"], recipe["cuisine"]) if d]
if details:
    st.caption(" • ".join(details))

if recipe["thumbnail"]:
    st.image(recipe["thumbnail"], width=300)

st.subheader("Ingredients")
for item in recipe["ingredients"]:
    st.write(f'- {item["measure"]} {item["name"]}')

st.subheader("Instructions")
# TheMealDB uses \r\n line breaks, so show each paragraph on its own
for line in recipe["instructions"].splitlines():
    if line.strip():
        st.write(line.strip())

# Favourites are saved to data/favourites.json so they survive a refresh
try:
    favourites = FavouritesStore()
    if favourites.is_favourite(recipe["id"]):
        st.success("Saved in your favourites ⭐")
    elif st.button("⭐ Add to favourites"):
        favourites.add(recipe)
        st.rerun()
except StorageError as e:
    st.error(f"Could not use favourites. {e}")

st.divider()
st.subheader("📅 Add to meal plan")
col1, col2, col3 = st.columns([2, 2, 1])
day = col1.selectbox("Day", DAYS)
meal_type = col2.selectbox("Meal", MEAL_TYPES)
col3.write("")  # pushes the button down to line up with the boxes
if col3.button("Add"):
    try:
        add_recipe(st.session_state.meal_plan, day, meal_type, recipe)
        st.success(f"Added {recipe['name']} to {day} {meal_type.lower()}.")
    except ValueError as e:
        st.error(str(e))

st.divider()
st.subheader("🤖 AI Cooking Assistant")

if st.button("✨ Simplify with AI"):
    if recipe["id"] not in st.session_state.ai_cache:
        # send the ingredients too, so Gemini can suggest substitutes
        ingredient_lines = [f'{i["measure"]} {i["name"]}' for i in recipe["ingredients"]]
        text = "Ingredients:\n" + "\n".join(ingredient_lines) + "\n\n" + recipe["instructions"]
        try:
            with st.spinner("Asking the AI..."):
                st.session_state.ai_cache[recipe["id"]] = MealDBClient().gemini_rewrite(text)
        except Exception as e:
            # no API key, no internet, rate limit or a bad reply from Gemini
            st.error("The AI assistant is unavailable right now. You can still follow the original recipe above.")
            st.caption(f"Details: {e}")

analysis = st.session_state.ai_cache.get(recipe["id"])
if analysis:
    st.markdown(f'**Difficulty:** {analysis.get("difficulty", "Unknown")}')

    st.markdown("**Simple steps**")
    for number, step in enumerate(analysis.get("simple_steps", []), start=1):
        st.write(f"{number}. {step}")

    substitutes = analysis.get("substitutes", [])
    if substitutes:
        st.markdown("**Cheaper or local substitutes**")
        for sub in substitutes:
            st.write(f"- {sub}")
