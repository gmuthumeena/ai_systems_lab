"""The trip planner itself. It grows as each mini-project ships."""

from pathlib import Path

import streamlit as st

from core.prompts import ACTIVE_VERSION, DAY_PLANNER_PROMPTS, day_prompt
from ui.components import call_llm, show_metrics, show_plan

SUGGESTIONS = ["food", "slow mornings", "art", "history", "nature", "nightlife"]

heading, art = st.columns([3, 2], vertical_alignment="center")
with heading:
    st.title("Trip :blue[Planner]")
    st.caption("Plans one day in a city. Each plan uses one request of your LLM quota.")
art.image(Path(__file__).parent / "static" / "brain.png")

# In a form, nothing runs until the button is pressed.
with st.form("plan"):
    city = st.text_input("City", placeholder="Lisbon", max_chars=100).strip()
    interests = st.multiselect("Interests", SUGGESTIONS, accept_new_options=True, max_selections=10)
    submitted = st.form_submit_button("Plan my day", type="primary")

if submitted:
    st.session_state.pop("day_plan", None)
    if not city:
        st.warning("Enter a city first.")
    else:
        with st.spinner(f"Planning a day in {city}..."):
            prompt = day_prompt(city, [interest[:100] for interest in interests])
            result = call_llm(DAY_PLANNER_PROMPTS[ACTIVE_VERSION], prompt)
        if result:
            st.session_state["day_plan"] = (city, result)

# Kept in the session, so visiting another page doesn't lose the plan.
if "day_plan" in st.session_state:
    planned_city, result = st.session_state["day_plan"]
    st.subheader(f"Your day in {planned_city}")
    show_plan(result.text)
    show_metrics(result.input_tokens, result.output_tokens, result.ms)
    st.caption("Written by an LLM without live data. Check places and times before you go.")
