import streamlit as st

recipe = st.session_state.selected_recipe

st.title("📖 Recipe")

# If the user opens this page without choosing a meal
if recipe is None:
    st.info("No recipe selected yet. Search for a meal first.")
    if st.button("Go to Search"):
        st.switch_page("pages/1_Search.py")
    st.stop()

st.header(recipe["name"])
st.caption(f'{recipe["category"]} • {recipe["cuisine"]}')

if recipe["thumbnail"]:
    st.image(recipe["thumbnail"], width=300)

st.subheader("Ingredients")
for item in recipe["ingredients"]:
    st.write(f'- {item["measure"]} {item["name"]}')

st.subheader("Instructions")
st.write(recipe["instructions"])

# Favourites button (no duplicates, checked by id)
favourite_ids = [f["id"] for f in st.session_state.favourites]
if recipe["id"] in favourite_ids:
    st.success("Saved in your favourites ⭐")
elif st.button("⭐ Add to favourites"):
    st.session_state.favourites.append(recipe)
    st.rerun()