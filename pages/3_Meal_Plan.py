import streamlit as st
from meal_planner import DAYS, MEAL_TYPES, create_meal_plan, remove_recipe
from storage import StorageError, list_plans, load_meal_plan, plan_path, save_meal_plan
from state import init_state

init_state()
plan = st.session_state.meal_plan

st.title("📅 Meal Plan")

total = sum(len(plan[day][meal]) for day in DAYS for meal in MEAL_TYPES)
if total == 0:
    st.info("Your plan is empty. Open a recipe and use 'Add to meal plan'.")
    if st.button("Go to Search"):
        st.switch_page("pages/1_Search.py")
else:
    st.write(f"{total} meal(s) planned this week.")

# One expander per day, with the meals listed under breakfast, lunch and dinner
for day in DAYS:
    day_count = sum(len(plan[day][meal]) for meal in MEAL_TYPES)
    with st.expander(f"{day} ({day_count})", expanded=day_count > 0):
        for meal in MEAL_TYPES:
            st.markdown(f"**{meal}**")
            recipes = plan[day][meal]
            if not recipes:
                st.caption("Nothing planned")
            for index, recipe in enumerate(recipes):
                col1, col2, col3 = st.columns([4, 1, 1])
                col1.write(recipe["name"])
                if col2.button("View", key=f"view_{day}_{meal}_{index}"):
                    st.session_state.selected_recipe = recipe
                    st.switch_page("pages/2_Recipe.py")
                if col3.button("Remove", key=f"remove_{day}_{meal}_{index}"):
                    remove_recipe(plan, day, meal, recipe["id"])
                    st.rerun()

st.divider()
st.subheader("💾 Save or load a plan")

col1, col2 = st.columns(2)

with col1:
    name = st.text_input("Plan name", value="week 1")
    if st.button("Save plan"):
        try:
            save_meal_plan(plan, plan_path(name))
            st.success(f"Saved as '{name}'.")
        except StorageError as e:
            st.error(str(e))

with col2:
    saved = list_plans()
    if not saved:
        st.caption("No saved plans yet.")
    else:
        chosen = st.selectbox("Saved plans", saved)
        if st.button("Load plan"):
            try:
                loaded = load_meal_plan(plan_path(chosen))
                # start from an empty week so every day and meal exists
                new_plan = create_meal_plan()
                for day in DAYS:
                    for meal in MEAL_TYPES:
                        new_plan[day][meal] = loaded.get(day, {}).get(meal, [])
                st.session_state.meal_plan = new_plan
                st.rerun()
            except StorageError as e:
                st.error(str(e))

if total > 0 and st.button("Clear the whole plan"):
    st.session_state.meal_plan = create_meal_plan()
    st.rerun()
