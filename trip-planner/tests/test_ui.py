"""Runs the Streamlit pages without a browser and with a fake LLM."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core import llm
from core.plan_text import count_timed_entries, has_check_first, parse_stops
from ui import components
from ui.roadmap import MONTHS

UI = Path(__file__).parent.parent / "ui"
V3_PLAN = "09:30 | Cafe | Slow start\n13:00 | Market | Food\nCheck first: opening hours"


@pytest.fixture
def calls(monkeypatch):
    made = []

    def fake(system, prompt):
        made.append((system, prompt))
        return llm.LLMResult(V3_PLAN, 20, 42, 1500)

    monkeypatch.setattr(components, "generate", fake)
    return made


def open_page(name: str) -> AppTest:
    page = AppTest.from_file(str(UI / name), default_timeout=30).run()
    assert not page.exception
    return page


def test_parse_stops():
    stops, note = parse_stops(V3_PLAN)
    assert [(s.time, s.place) for s in stops] == [("09:30", "Cafe"), ("13:00", "Market")]
    assert note == "opening hours"
    assert parse_stops("09:30 AM - Coffee\nThen a walk") is None
    assert parse_stops("") is None


def test_shape_checks():
    assert count_timed_entries("Intro\n09:30 AM - Coffee\n\n1:00 PM - Lunch at 13:00") == 2
    assert has_check_first(V3_PLAN) and not has_check_first("09:30 AM - Coffee")


def test_roadmap_has_every_build_week_in_order():
    build_weeks = [n for n in range(1, 27) if n not in (13, 26)]
    assert [w.number for weeks in MONTHS.values() for w in weeks] == build_weeks


def test_app_opens_without_calling_the_llm(calls):
    page = open_page("streamlit_app.py")
    assert page.title[0].value == "Trip :blue[Planner]"
    assert calls == []


def test_planner_makes_one_call_and_keeps_the_plan(calls):
    page = open_page("planner.py")
    page.text_input[0].input("Lisbon")
    page.button[0].click().run()
    assert not page.exception
    assert page.subheader[0].value == "Your day in Lisbon"
    assert [m.value for m in page.metric] == ["20", "42", "1.5 s"]
    page.run()
    assert page.subheader[0].value == "Your day in Lisbon"
    assert len(calls) == 1


def test_planner_needs_a_city(calls):
    page = open_page("planner.py")
    page.button[0].click().run()
    assert page.warning and calls == []


def test_llm_error_is_shown(monkeypatch):
    def fail(system, prompt):
        raise llm.LLMError(429, "The LLM quota is used up.")

    monkeypatch.setattr(components, "generate", fail)
    page = open_page("planner.py")
    page.text_input[0].input("Lisbon")
    page.button[0].click().run()
    assert page.error[0].value == "The LLM quota is used up." and not page.exception


def test_week01_replay_is_free(calls):
    page = open_page("weeks/week01.py")
    for city in ("Lisbon", "Tokyo", "Jaipur"):
        page.selectbox[0].select(city).run()
        assert not page.exception
        assert [tab.label for tab in page.tabs][-1] == "Compare" and len(page.tabs) == 4
    assert calls == []


def test_week01_live_uses_three_requests(calls):
    page = open_page("weeks/week01.py")
    page.radio[0].set_value("Live").run()
    assert calls == []
    page.text_input[0].input("Porto")
    page.button[0].click().run()
    assert not page.exception
    assert len(calls) == 3 and page.subheader[0].value == "Porto"


def test_week02_replay_is_free(calls):
    page = open_page("weeks/week02.py")
    assert [tab.label for tab in page.tabs] == [
        "Results",
        "Request by request",
        "Models",
        "Prompts",
    ]
    for request_id in range(1, 11):
        page.selectbox[0].set_value(request_id).run()
        assert not page.exception
    assert calls == []


def test_week02_shows_what_v1_made_up(calls):
    page = open_page("weeks/week02.py")
    page.selectbox[0].set_value(5).run()
    table = page.table[1].value
    currency = table[table["Field"] == "budget currency"].iloc[0]
    assert "made up" in currency["v1 · Fields"]
    assert currency["v2 · No guessing"] == "✓ not given"


def test_week02_compares_three_models(calls):
    table = open_page("weeks/week02.py").table[2].value.set_index("Result")
    assert list(table.loc["Correct"]) == ["84 → 96", "37 → 88", "81 → 75"]
    assert list(table.loc["Format errors"]) == ["0 → 0", "64 → 0", "40 → 38"]
