"""Tests for scoring and for check_requests.py, with a fake generate()."""

import json

import pytest

import check_requests
from core.config import get_settings
from core.llm import LLMError, LLMResult
from core.prompts import TRIP_SPEC_PROMPTS
from core.spec_score import CORRECT, MADE_UP, MISSED, WRONG, score
from core.spec_text import FIELDS, parse_spec

CASES = check_requests.load(check_requests.REQUESTS)
EMPTY = dict.fromkeys(FIELDS)


@pytest.mark.parametrize(
    ("field", "expected", "got", "mark"),
    [
        ("dates", None, None, CORRECT),
        ("dates", "this weekend", "This weekend.", CORRECT),
        ("destination", ["Yosemite", "Zion"], ["zion", "yosemite"], CORRECT),
        ("must_sees", ["Broadway show"], ["a Broadway show"], CORRECT),
        ("destination", ["New York City"], ["NYC"], CORRECT),
        ("days", 3, None, MISSED),
        ("destination", ["Yosemite", "Zion"], ["Zion"], MISSED),
        ("days", 7, 5, WRONG),
        ("budget_amount", 40000, "40k", WRONG),
        ("budget_currency", None, "INR", MADE_UP),
        ("interests", ["pizza"], ["pizza", "museums"], MADE_UP),
    ],
)
def test_marks(field, expected, got, mark):
    case = {"expected": EMPTY | {field: expected}, "same_as": {"NYC": "New York City"}}
    marks = score(EMPTY | {field: got}, case)
    assert marks.pop(field) == mark
    assert set(marks.values()) == {CORRECT}


def test_v2_example_follows_its_own_format_and_is_not_a_test_request():
    prompt = TRIP_SPEC_PROMPTS["v2"]
    assert parse_spec(prompt.split("Example reply:\n")[1]).problems == []
    assert not any(case["request"] in prompt for case in CASES)


@pytest.fixture
def calls(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    get_settings.cache_clear()
    monkeypatch.setattr(check_requests, "RESULTS", tmp_path / "week02.json")
    made = []

    def fake(system, prompt):
        made.append(prompt)
        return LLMResult("destination: Goa\nbudget_currency: INR", 100, 50, 10)

    monkeypatch.setattr(check_requests, "generate", fake)
    yield made
    get_settings.cache_clear()


def test_saved_replies_are_not_asked_for_again(calls, monkeypatch):
    check_requests.run(["v1"], CASES)
    assert len(calls) == 10
    check_requests.run(["v1"], CASES)
    assert len(calls) == 10
    monkeypatch.setitem(TRIP_SPEC_PROMPTS, "v1", "a changed prompt")
    check_requests.run(["v1"], CASES)
    assert len(calls) == 20
    assert len(check_requests.load(check_requests.RESULTS)) == 10


def test_a_failure_keeps_what_was_saved(calls, monkeypatch):
    working = check_requests.generate

    def fails_on_third(system, prompt):
        if len(calls) == 2:
            raise LLMError(429, "The LLM quota is used up.")
        return working(system, prompt)

    monkeypatch.setattr(check_requests, "generate", fails_on_third)
    with pytest.raises(SystemExit, match="v1, request 3"):
        check_requests.run(["v1"], CASES)
    assert [row["id"] for row in json.loads(check_requests.RESULTS.read_text())] == [1, 2]


def test_report_shows_mistakes_and_totals(calls, capsys):
    check_requests.run(["v1"], CASES)
    check_requests.report(["v1", "v2"], CASES)
    out = capsys.readouterr().out
    assert "made up: budget_currency, expected None, got INR" in out
    assert "format: missing field: days" in out
    assert out.count("\nv1 ") == 1 and "\nv2" not in out


def test_report_with_nothing_saved(calls):
    with pytest.raises(SystemExit, match="Nothing saved"):
        check_requests.report(["v1"], CASES)


def test_another_results_file_leaves_the_default_alone(calls, tmp_path, capsys):
    other = tmp_path / "other-model.json"
    check_requests.run(["v1"], CASES, other)
    check_requests.report(["v1"], CASES, other)
    assert len(check_requests.load(other)) == 10
    assert not check_requests.RESULTS.exists()
