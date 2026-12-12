import streamlit as st
from mock_data import mock_ai_analysis, AIServiceError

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

    st.divider()
st.subheader("🤖 AI Cooking Assistant")

if st.button("✨ Simplify with AI"):
    if recipe["id"] not in st.session_state.ai_cache:
        try:
            with st.spinner("Asking the AI..."):
                st.session_state.ai_cache[recipe["id"]] = mock_ai_analysis(recipe)
        except AIServiceError:
            st.error("The AI assistant is unavailable right now. You can still follow the original recipe above.")

analysis = st.session_state.ai_cache.get(recipe["id"])
if analysis:
    st.markdown(f'**Difficulty:** {analysis["difficulty"]}')

    st.markdown("**Simple steps**")
    for number, step in enumerate(analysis["simple_steps"], start=1):
        st.write(f"{number}. {step}")

    st.markdown("**Cheaper or local substitutes**")
    for sub in analysis["substitutes"]:
        st.write(f'- {sub["original"]} → {sub["substitute"]} ({sub["reason"]})')