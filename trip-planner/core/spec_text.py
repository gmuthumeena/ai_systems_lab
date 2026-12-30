"""Reads the 'field: value' lines the LLM writes for a trip request.

Checks their shape, not whether the values are right.
"""

import re
from dataclasses import dataclass

LIST_FIELDS = ("destination", "interests", "must_sees", "needs")
NUMBER_FIELDS = ("days", "budget_amount", "travellers")
FIELDS = (
    "destination",
    "starting_from",
    "dates",
    "days",
    "budget_amount",
    "budget_currency",
    "travellers",
    "interests",
    "must_sees",
    "needs",
)

# Different ways a model says "the traveller didn't mention it".
NOT_GIVEN = {"", "-", "unknown", "none", "null", "n/a", "not given", "not specified", "unspecified"}
NUMBER = re.compile(r"\d[\d,]*(\.\d+)?")

Value = str | int | float | list[str] | None


@dataclass(frozen=True)
class ParsedSpec:
    values: dict[str, Value]  # always has every field; None means not given
    problems: list[str]  # where the reply broke the agreed format


def parse_spec(text: str) -> ParsedSpec:
    values: dict[str, Value] = {}
    problems = []
    for line in filter(None, map(str.strip, text.splitlines())):
        name, colon, raw = line.partition(":")
        field = name.strip().lower()
        if not colon or field not in FIELDS:
            problems.append(f"unexpected line: {line}")
        elif field in values:
            problems.append(f"repeated field: {field}")
        else:
            values[field] = _read(field, raw.strip())
            if field in NUMBER_FIELDS and isinstance(values[field], str):
                problems.append(f"not a number: {line}")
    problems += [f"missing field: {field}" for field in FIELDS if field not in values]
    return ParsedSpec({field: values.get(field) for field in FIELDS}, problems)


def _read(field: str, raw: str) -> Value:
    if field in LIST_FIELDS:
        return [item for part in raw.split(";") if _given(item := part.strip())] or None
    if not _given(raw):
        return None
    if field in NUMBER_FIELDS and NUMBER.fullmatch(raw):
        number = float(raw.replace(",", ""))
        return int(number) if number.is_integer() else number
    return raw


def _given(value: str) -> bool:
    return value.lower().rstrip(".") not in NOT_GIVEN
