import streamlit as st
from recipe_model import to_frontend_dict
from storage import FavouritesStore, StorageError
from state import init_state

init_state()

st.title("⭐ Favourites")

try:
    store = FavouritesStore()
except StorageError as e:
    # e.g. data/favourites.json was edited by hand and is no longer valid
    st.error(f"Could not load your favourites. {e}")
    st.stop()

favourites = store.all()

if not favourites:
    st.info("You have no favourites yet. Open a recipe and click 'Add to favourites'.")
    if st.button("Go to Search"):
        st.switch_page("pages/1_Search.py")
    st.stop()

st.write(f"{len(favourites)} saved recipe(s).")

for recipe in favourites:
    col1, col2, col3, col4 = st.columns([1, 4, 1, 1])
    if recipe.thumbnail:
        col1.image(recipe.thumbnail, width=90)
    col2.subheader(recipe.name)
    details = [d for d in (recipe.category, recipe.area) if d]
    if details:
        col2.caption(" • ".join(details))

    if col3.button("View", key=f"view_{recipe.id}"):
        st.session_state.selected_recipe = to_frontend_dict(recipe)
        st.switch_page("pages/2_Recipe.py")

    if col4.button("Remove", key=f"remove_{recipe.id}"):
        try:
            store.remove(recipe.id)
            st.rerun()
        except StorageError as e:
            st.error(f"Could not remove it. {e}")
