"""Week 2: two prompts read the same 10 messy requests, scored field by field."""

import json
from collections import Counter
from pathlib import Path

import streamlit as st

from core.spec_score import CORRECT, MADE_UP, MARKS, score
from core.spec_text import FIELDS, Value, parse_spec
from ui.components import show_metrics

ROOT = Path(__file__).parent.parent.parent
CASES = ROOT / "agents" / "trip_spec_parser" / "requests.json"
RESULTS = ROOT / "ui" / "results" / "week02.json"
STEPS = {
    "v1": ("Fields", "Lists the fields and the reply format. No rule about missing details."),
    "v2": ("No guessing", "Adds a rule to write 'unknown' instead of guessing, and one example."),
}


def show(value: Value) -> str:
    if value is None:
        return "not given"
    text = "; ".join(value) if isinstance(value, list) else str(value)
    return text.replace("$", r"\$")  # two $ signs would be drawn as maths


def cell(value: Value, mark: str) -> str:
    return f"✓ {show(value)}" if mark == CORRECT else f"✗ {show(value)} **({mark})**"


cases = {case["id"]: case for case in json.loads(CASES.read_text(encoding="utf-8"))}
runs = {(r["version"], r["id"]): r for r in json.loads(RESULTS.read_text(encoding="utf-8"))}
specs = {key: parse_spec(run["text"]).values for key, run in runs.items()}
marks = {key: score(spec, cases[key[1]]) for key, spec in specs.items()}
names = {version: f"{version} · {step[0]}" for version, step in STEPS.items()}

st.title("Week 2 · :blue[Prompt templates]")
st.caption("10 messy trip requests, two prompts. Which one sticks to what the traveller said?")

results_tab, request_tab, prompts_tab = st.tabs(["Results", "Request by request", "Prompts"])

with results_tab:
    totals = {
        v: Counter(m for k, ms in marks.items() if k[0] == v for m in ms.values()) for v in STEPS
    }
    tokens = {
        v: [r["input_tokens"] + r["output_tokens"] for k, r in runs.items() if k[0] == v]
        for v in STEPS
    }
    # One column per prompt, so the table fits on a phone.
    st.table(
        {"Result": [*(mark.capitalize() for mark in MARKS), "Tokens"]}
        | {
            names[v]: [*(totals[v][mark] for mark in MARKS), round(sum(tokens[v]) / len(tokens[v]))]
            for v in STEPS
        }
    )
    st.caption(
        f"{len(cases)} requests with {len(FIELDS)} fields each. Tokens are the average per "
        "request. One run per request, "
        "so this is an observation, not a benchmark. v2 was written after seeing v1's "
        "answers to requests 1, 4 and 5."
    )
    st.markdown("**Fields made up**")
    st.bar_chart(
        {"Prompt": list(names.values()), "Made up": [totals[v][MADE_UP] for v in STEPS]},
        x="Prompt",
        y="Made up",
        color="#2fe6f0",
        horizontal=True,
        height=180,
    )
    st.info(
        f"**What the test showed:** v1 made up {totals['v1'][MADE_UP]} details, such as a currency "
        f"or a number of days nobody gave. v2 made up {totals['v2'][MADE_UP]}, but its longer "
        "prompt uses more tokens."
    )

with request_tab:
    chosen = st.selectbox(
        "Request",
        list(cases),
        index=4,  # Goa: v1 guesses and v2 doesn't
        format_func=lambda i: f"{i}. {cases[i]['request']}",
    )
    case = cases[chosen]
    st.markdown(f"> {show(case['request'])}")
    st.caption(f"{case['region']} · Tests: {case['tests']}")
    st.table(
        [
            {"Field": field.replace("_", " "), "Expected": show(case["expected"][field])}
            | {names[v]: cell(specs[v, chosen][field], marks[v, chosen][field]) for v in STEPS}
            for field in FIELDS
        ]
    )
    for version in STEPS:
        with st.expander(f"{names[version]}: the LLM's reply"):
            run = runs[version, chosen]
            st.code(run["text"], language=None, wrap_lines=True)
            show_metrics(run["input_tokens"], run["output_tokens"], run["ms"])

with prompts_tab:
    for version, (_, change) in STEPS.items():
        st.markdown(f"**{names[version]}:** {change}")
        st.code(runs[version, 1]["system"], language=None, wrap_lines=True)
    st.caption("The system prompt stays the same. Only the traveller's message changes each time.")
