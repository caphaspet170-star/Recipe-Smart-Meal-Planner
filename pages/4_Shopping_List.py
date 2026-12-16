import csv
import io
import json
import os
import re

import streamlit as st
from recipe_model import RecipeError, flatten_plan
from shopping_List import ShoppingListError, ShoppingListGenerator
from state import init_state

# TheMealDB doesn't say how many people a recipe serves, so we assume 4
BASE_SERVINGS = 4

init_state()

st.title("🛒 Shopping List")

# Turn the weekly plan into {day: [recipe, ...]} for the shopping list generator
try:
    flat_plan = flatten_plan(st.session_state.meal_plan)
except RecipeError as e:
    st.error(f"Your meal plan has a problem: {e}")
    st.stop()

if not flat_plan:
    st.info("Your meal plan is empty. Add some meals first and your shopping list will show here.")
    if st.button("Go to Meal Plan"):
        st.switch_page("pages/3_Meal_Plan.py")
    st.stop()

meal_count = sum(len(recipes) for recipes in flat_plan.values())
st.write(f"Combined ingredients for {meal_count} planned meal(s).")

people_text = st.text_input("Number of people", value=str(st.session_state.servings))

# whole number from 1 to 99, no zero, minus sign, decimals or letters
if not re.fullmatch(r"[1-9]\d?", people_text.strip()):
    st.warning("Please enter a whole number of people from 1 to 99, for example 2 or 6.")
    st.stop()

people = int(people_text.strip())
st.session_state.servings = people
st.caption(f"Recipes are assumed to serve {BASE_SERVINGS}, so quantities are scaled to {people} people.")

try:
    generator = ShoppingListGenerator(people=people)
    problems = generator.generate(flat_plan, base_servings=BASE_SERVINGS)
except ShoppingListError as e:
    st.error(str(e))
    st.stop()

for problem in problems:
    st.warning(f"Skipped: {problem}")

items = generator.get_items()

rows = []
for item in items:
    if item["quantity"] is None:
        # things like "pinch" or "to taste" are not scaled
        amount = item["unit"] or "as needed"
    else:
        amount = f'{item["quantity"]:g} {item["unit"]}'.strip()
    rows.append({
        "Ingredient": item["name"].title(),
        "Amount": amount,
        "Used in": ", ".join(item["recipes"]),
    })

st.dataframe(rows, width="stretch",hide_index=True)
st.caption(f"{len(rows)} item(s). The same ingredient in different units is listed on separate lines.")

st.divider()
st.subheader("💾 Save your list")

# JSON and CSV text, in the same format the generator saves to file
json_text = json.dumps({"people": people, "items": items}, indent=2, ensure_ascii=False)

csv_buffer = io.StringIO()
writer = csv.writer(csv_buffer)
writer.writerow(["ingredient", "quantity", "unit"])
for item in items:
    writer.writerow([item["name"], "" if item["quantity"] is None else item["quantity"], item["unit"]])

col1, col2, col3 = st.columns(3)
col1.download_button("Download JSON", json_text, file_name="shopping_list.json", mime="application/json")
col2.download_button("Download CSV", csv_buffer.getvalue(), file_name="shopping_list.csv", mime="text/csv")

if col3.button("Save to data folder"):
    try:
        os.makedirs("data", exist_ok=True)
        generator.save_json("data/shopping_list.json")
        generator.save_csv("data/shopping_list.csv")
        st.success("Saved to data/shopping_list.json and data/shopping_list.csv")
    except (OSError, ShoppingListError) as e:
        st.error(f"Could not save the list. {e}")
