"""Pieces shared by the pages."""

import streamlit as st
from pydantic import ValidationError

from core.llm import LLMError, LLMResult, generate
from core.plan_text import parse_stops


def call_llm(system: str, prompt: str) -> LLMResult | None:
    """One LLM call. Shows the problem and returns None if it fails."""
    try:
        return generate(system, prompt)
    except LLMError as exc:
        st.error(exc.message)
    except ValidationError as exc:
        names = ", ".join(str(error["loc"][0]).upper() for error in exc.errors())
        st.error(f"Check these settings in .env, then restart the app: {names}")
    return None


def show_metrics(input_tokens: int, output_tokens: int, ms: int) -> None:
    left, middle, right = st.columns(3)
    left.metric("Input tokens", input_tokens)
    middle.metric("Output tokens", output_tokens)
    right.metric("Time", f"{ms / 1000:.1f} s")


def show_plan(text: str) -> None:
    """A table of stops if the plan follows the v3 format, otherwise the text."""
    parsed = parse_stops(text)
    if parsed is None:
        # Two $ signs would be drawn as maths, and Markdown joins single lines.
        st.markdown(text.replace("$", r"\$").replace("\n", "  \n"))
        return
    stops, note = parsed
    st.table(
        [{"Time": s.time, "Place": s.place, "Why it fits": s.why} for s in stops],
        alt="The day plan: time, place and why each stop fits",
    )
    if note:
        st.warning(f"**Check first:** {note}".replace("$", r"\$"))
