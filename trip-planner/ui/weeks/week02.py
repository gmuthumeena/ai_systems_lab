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
RESULTS = ROOT / "ui" / "results"
MODELS = {  # the first one is used on every tab, the others only on Models
    "Gemini 3.5 Flash-Lite": "week02.json",
    "Llama 3.2 3B": "week02-llama3.2.json",
    "Qwen3 4B": "week02-qwen3-4b.json",
}
STEPS = {
    "v1": ("Fields", "Lists the fields and the reply format. No rule about missing details."),
    "v2": ("No guessing", "Adds a rule to write 'unknown' instead of guessing, and one example."),
}


def load_runs(name: str) -> dict[tuple[str, int], dict]:
    rows = json.loads((RESULTS / name).read_text(encoding="utf-8"))
    return {(row["version"], row["id"]): row for row in rows}


def summarise(runs: dict[tuple[str, int], dict], version: str) -> dict[str, float]:
    """Totals for one prompt: the marks, format errors, and average tokens and seconds."""
    rows = [run for (v, _), run in runs.items() if v == version]
    specs = [(parse_spec(row["text"]), cases[row["id"]]) for row in rows]
    counts = Counter(m for spec, case in specs for m in score(spec.values, case).values())
    return {mark: counts[mark] for mark in MARKS} | {
        "format errors": sum(len(spec.problems) for spec, _ in specs),
        "tokens": sum(row["input_tokens"] + row["output_tokens"] for row in rows) / len(rows),
        "seconds": sum(row["ms"] for row in rows) / len(rows) / 1000,
    }


def show(value: Value) -> str:
    if value is None:
        return "not given"
    text = "; ".join(value) if isinstance(value, list) else str(value)
    return text.replace("$", r"\$")  # two $ signs would be drawn as maths


def cell(value: Value, mark: str) -> str:
    return f"✓ {show(value)}" if mark == CORRECT else f"✗ {show(value)} **({mark})**"


cases = {case["id"]: case for case in json.loads(CASES.read_text(encoding="utf-8"))}
all_runs = {model: load_runs(name) for model, name in MODELS.items()}
runs = next(iter(all_runs.values()))
specs = {key: parse_spec(run["text"]).values for key, run in runs.items()}
marks = {key: score(spec, cases[key[1]]) for key, spec in specs.items()}
names = {version: f"{version} · {step[0]}" for version, step in STEPS.items()}

st.title("Week 2 · :blue[Prompt templates]")
st.caption("10 messy trip requests, two prompts. Which one sticks to what the traveller said?")

results_tab, request_tab, models_tab, prompts_tab = st.tabs(
    ["Results", "Request by request", "Models", "Prompts"]
)

with results_tab:
    totals = {v: summarise(runs, v) for v in STEPS}
    # One column per prompt, so the table fits on a phone.
    st.table(
        {"Result": [*(mark.capitalize() for mark in MARKS), "Tokens"]}
        | {
            names[v]: [*(totals[v][mark] for mark in MARKS), round(totals[v]["tokens"])]
            for v in STEPS
        },
        alt="Marks out of 100 fields, and tokens, for each prompt",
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
        alt=f"v1 made up {totals['v1'][MADE_UP]} fields, v2 made up {totals['v2'][MADE_UP]}",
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
        ],
        alt="Expected answer for each field, next to what each prompt gave",
    )
    for version in STEPS:
        with st.expander(f"{names[version]}: the LLM's reply"):
            run = runs[version, chosen]
            st.code(run["text"], language=None, wrap_lines=True)
            show_metrics(run["input_tokens"], run["output_tokens"], run["ms"])

with models_tab:
    st.markdown("The same 10 requests and prompts on three models. Each cell shows **v1 → v2**.")
    by_model = {model: [summarise(r, v) for v in STEPS] for model, r in all_runs.items()}
    measures = {**dict.fromkeys(MARKS, ",.0f"), "format errors": ",.0f"}
    measures |= {"tokens": ",.0f", "seconds": ".1f"}
    st.table(
        {"Result": [measure.capitalize() for measure in measures]}
        | {
            model: [f"{v1[m]:{spec}} → {v2[m]:{spec}}" for m, spec in measures.items()]
            for model, (v1, v2) in by_model.items()
        },
        alt="Marks, format errors, tokens and seconds for each model, v1 then v2",
    )
    st.caption(
        "Marks are out of 100 fields. Tokens and seconds are the average per request. "
        "Gemini ran in the cloud; Llama and Qwen ran on a Mac with Ollama. One run per "
        "request, so this is an observation, not a benchmark."
    )
    st.markdown("**Correct fields**")
    st.bar_chart(
        {"Model": [model.split()[0] for model in by_model]}  # long names are cut off
        | {names[v]: [s[i][CORRECT] for s in by_model.values()] for i, v in enumerate(STEPS)},
        x="Model",
        y=list(names.values()),
        x_label="",
        y_label="",
        color=["#1b6f86", "#2fe6f0"],
        horizontal=True,
        stack=False,
        height=340,
        alt="Correct fields, v1 to v2: "
        + ", ".join(f"{m} {v1[CORRECT]} to {v2[CORRECT]}" for m, (v1, v2) in by_model.items()),
    )
    st.info(
        "**What the test showed:** v2 helped Gemini and Llama, but Qwen scored lower with it, "
        "mostly because it put all the fields on one line in three replies. A prompt that works "
        "on one model may not work on another."
    )

with prompts_tab:
    for version, (_, change) in STEPS.items():
        st.markdown(f"**{names[version]}:** {change}")
        st.code(runs[version, 1]["system"], language=None, wrap_lines=True)
    st.caption("The system prompt stays the same. Only the traveller's message changes each time.")
