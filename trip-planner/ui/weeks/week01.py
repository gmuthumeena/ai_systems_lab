"""Week 1: the same request with three system prompts."""

import json
from dataclasses import asdict
from pathlib import Path

import streamlit as st

from core.plan_text import count_timed_entries, has_check_first
from core.prompts import DAY_PLANNER_PROMPTS, day_prompt
from ui.components import call_llm, show_metrics, show_plan

RESULTS = Path(__file__).parent.parent / "results" / "week01.json"
INTERESTS = ["food", "slow mornings"]
STEPS = {
    "v1": ("Basic", "A role and one instruction."),
    "v2": ("Rules", "Adds rules about the number of stops, distance and pace."),
    "v3": ("Format", "Adds a fixed format, and bans prices and opening hours stated as facts."),
}

st.title("Week 1 · :blue[First LLM call]")
st.caption("Same city, same interests, three system prompts. What changes?")

saved = json.loads(RESULTS.read_text(encoding="utf-8"))
mode = st.radio("Mode", ["Replay", "Live"], horizontal=True, captions=["Saved runs", "3 requests"])

if mode == "Replay":
    city = st.selectbox("City", list(dict.fromkeys(run["city"] for run in saved)))
    runs = {run["version"]: run for run in saved if run["city"] == city}
else:
    with st.form("live"):
        city = st.text_input("City", max_chars=100).strip()
        submitted = st.form_submit_button("Run all three prompts", type="primary")
    if submitted:
        st.session_state.pop("week01_live", None)
        if not city:
            st.warning("Enter a city first.")
        else:
            live = {}
            with st.spinner("Running three prompts..."):
                for version, system in DAY_PLANNER_PROMPTS.items():
                    result = call_llm(system, day_prompt(city, INTERESTS))
                    if result is None:
                        break  # don't spend more quota after a failure
                    live[version] = asdict(result)
            st.session_state["week01_live"] = (city, live)
    city, runs = st.session_state.get("week01_live", ("", {}))

if runs:
    st.subheader(city)
    names = [f"{version} · {STEPS[version][0]}" for version in runs]
    *step_tabs, compare_tab = st.tabs([*names, "Compare"])

    for tab, (version, run) in zip(step_tabs, runs.items(), strict=True):
        with tab:
            st.markdown(f"**What changed:** {STEPS[version][1]}")
            with st.expander("System prompt"):
                st.code(DAY_PLANNER_PROMPTS[version], language=None, wrap_lines=True)
            show_metrics(run["input_tokens"], run["output_tokens"], run["ms"])
            show_plan(run["text"])

    with compare_tab:
        # One column per prompt, so the table fits on a phone.
        rows = ["Input tokens", "Output tokens", "Seconds", "Timed entries", "Check first"]
        st.table(
            {"Result": rows}
            | {
                name: [
                    str(run["input_tokens"]),
                    str(run["output_tokens"]),
                    f"{run['ms'] / 1000:.1f}",
                    str(count_timed_entries(run["text"])),
                    "Yes" if has_check_first(run["text"]) else "No",
                ]
                for name, run in zip(names, runs.values(), strict=True)
            },
            alt="Tokens, time and format of each prompt's answer",
        )
        st.caption(
            "Timed entries are lines that start with a time; v2 also lists travel. "
            "One run per prompt, so this is an observation, not a benchmark."
        )
        st.markdown("**Output tokens**")
        st.bar_chart(
            {"Prompt": names, "Output tokens": [run["output_tokens"] for run in runs.values()]},
            x="Prompt",
            y="Output tokens",
            color="#2fe6f0",
            horizontal=True,
            height=220,
            alt="Output tokens: "
            + ", ".join(
                f"{name} {run['output_tokens']}"
                for name, run in zip(names, runs.values(), strict=True)
            ),
        )

if mode == "Replay":
    st.info(
        "**What I learned:** averaged over the three cities, v3 used the fewest tokens in total "
        "despite having the longest prompt. Its fixed format gave the shortest answers, while "
        "v2's extra rules gave the longest."
    )
