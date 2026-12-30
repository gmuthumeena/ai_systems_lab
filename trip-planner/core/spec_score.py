"""Marks a parsed trip spec against the expected answers, field by field."""

from core.spec_text import FIELDS, Value

CORRECT, MISSED, WRONG, MADE_UP = "correct", "missed", "wrong", "made up"
MARKS = (CORRECT, MISSED, WRONG, MADE_UP)


def score(values: dict[str, Value], case: dict) -> dict[str, str]:
    """One mark per field for one entry of requests.json."""
    same_as = {_plain(k): _plain(v) for k, v in case.get("same_as", {}).items()}
    return {field: _mark(values[field], case["expected"][field], same_as) for field in FIELDS}


def _mark(got: Value, expected: Value, same_as: dict[str, str]) -> str:
    got_items, expected_items = _items(got, same_as), _items(expected, same_as)
    extra, absent = got_items - expected_items, expected_items - got_items
    if extra and absent:
        return WRONG
    if extra:
        return MADE_UP
    return MISSED if absent else CORRECT


def _items(value: Value, same_as: dict[str, str]) -> set:
    """A set, so list order doesn't matter. Not given is the empty set."""
    if value is None:
        return set()
    items = value if isinstance(value, list) else [value]
    return {same_as.get(_plain(i), _plain(i)) if isinstance(i, str) else i for i in items}


def _plain(text: str) -> str:
    """Ignore capitals, a final full stop and a leading 'a' or 'the'."""
    text = text.casefold().strip().rstrip(".")
    for article in ("a ", "an ", "the "):
        text = text.removeprefix(article)
    return text
