"""Tests for the trip spec prompt, parser and test file. No LLM calls."""

import json
from pathlib import Path

import pytest

from core.prompts import TRIP_SPEC_PROMPTS, trip_request_prompt
from core.spec_text import FIELDS, parse_spec

REQUESTS = json.loads(
    (Path(__file__).parent.parent / "agents/trip_spec_parser/requests.json").read_text("utf-8")
)


def as_reply(expected: dict) -> str:
    """The reply a perfect model would send."""

    def write(value):
        if value is None:
            return "unknown"
        return "; ".join(value) if isinstance(value, list) else str(value)

    return "\n".join(f"{field}: {write(value)}" for field, value in expected.items())


def reply_with(**changes: str) -> str:
    return "\n".join(f"{field}: {changes.get(field, 'unknown')}" for field in FIELDS)


@pytest.mark.parametrize("case", REQUESTS, ids=lambda case: f"request-{case['id']}")
def test_a_perfect_reply_matches_the_test_file(case):
    spec = parse_spec(as_reply(case["expected"]))
    assert spec.values == case["expected"]
    assert spec.problems == []


@pytest.mark.parametrize("prompt", TRIP_SPEC_PROMPTS.values(), ids=TRIP_SPEC_PROMPTS)
def test_prompt_names_every_field(prompt):
    assert all(field in prompt for field in FIELDS)


def test_request_is_kept_as_written_between_tags():
    request = "goa {this} weekend, budgt 40k"
    assert trip_request_prompt(request) == f"<request>\n{request}\n</request>"


@pytest.mark.parametrize(
    "word", ["", "unknown", "Unknown.", "N/A", "none", "Not specified", "unspecified"]
)
def test_not_given_becomes_none(word):
    spec = parse_spec(reply_with(destination=word, dates=word, days=word))
    assert set(spec.values.values()) == {None}
    assert spec.problems == []


@pytest.mark.parametrize(("raw", "number"), [("40000", 40000), ("1,50,000", 150000), ("2.5", 2.5)])
def test_numbers(raw, number):
    assert parse_spec(reply_with(budget_amount=raw)).values["budget_amount"] == number


def test_a_number_with_words_is_kept_and_reported():
    spec = parse_spec(reply_with(budget_amount="40k"))
    assert spec.values["budget_amount"] == "40k"
    assert spec.problems == ["not a number: budget_amount: 40k"]


def test_only_the_first_colon_splits():
    assert parse_spec(reply_with(dates="Fri 18:00")).values["dates"] == "Fri 18:00"


def test_format_breaks_are_reported():
    spec = parse_spec(f"Sure, here you go:\n{reply_with(days='3')}\ndays: 4\nmood: happy")
    assert spec.values["days"] == 3
    assert spec.problems == [
        "unexpected line: Sure, here you go:",
        "repeated field: days",
        "unexpected line: mood: happy",
    ]


def test_missing_fields_are_reported():
    spec = parse_spec("destination: Lisbon")
    assert spec.values["destination"] == ["Lisbon"]
    assert len(spec.problems) == len(FIELDS) - 1
    assert "missing field: days" in spec.problems
