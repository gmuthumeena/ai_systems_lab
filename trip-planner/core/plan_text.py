"""Reads the plain-text plans the LLM writes. Checks their shape, not their facts."""

import re
from dataclasses import dataclass

TIMED_LINE = re.compile(r"^\W*\d{1,2}:\d{2}\b", re.MULTILINE)
STOP_LINE = re.compile(r"^\s*(\d{1,2}:\d{2})\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$")
CHECK_FIRST = "check first:"


@dataclass(frozen=True)
class Stop:
    time: str
    place: str
    why: str


def count_timed_entries(text: str) -> int:
    """Lines that start with a time. v2 also gives travel its own line."""
    return len(TIMED_LINE.findall(text))


def has_check_first(text: str) -> bool:
    return any(line.strip().lower().startswith(CHECK_FIRST) for line in text.splitlines())


def parse_stops(text: str) -> tuple[list[Stop], str] | None:
    """The stops and the 'Check first' note, or None if any line is off format."""
    stops, note = [], ""
    for line in filter(str.strip, text.splitlines()):
        if match := STOP_LINE.match(line):
            stops.append(Stop(*match.groups()))
        elif line.strip().lower().startswith(CHECK_FIRST):
            note = line.strip()[len(CHECK_FIRST) :].strip()
        else:
            return None
    return (stops, note) if stops else None
