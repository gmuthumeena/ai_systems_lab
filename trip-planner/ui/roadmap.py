"""The 24 weekly builds of Season 1. Add a page in weeks/ when a build ships."""

from dataclasses import dataclass
from pathlib import Path

WEEKS_DIR = Path(__file__).parent / "weeks"


@dataclass(frozen=True)
class Week:
    number: int
    title: str
    build: str

    @property
    def page(self) -> Path:
        return WEEKS_DIR / f"week{self.number:02d}.py"

    @property
    def shipped(self) -> bool:
        return self.page.exists()


# Month name -> (short title, what gets built) for each of its four weeks.
_PLAN = {
    "M1 · Trip Spec Parser": [
        ("First LLM call", "A first LLM call from a FastAPI backend, and three prompts compared"),
        ("Prompt templates", "Prompt templates and a test file of 10 messy trip requests"),
        ("Trip spec as JSON", "One sentence to a validated trip spec with structured output"),
        ("Release v1", "Trip Spec Parser v1 with README, tests and demo"),
    ],
    "M2 · Itinerary Planning Agent": [
        ("Multi-day itinerary", "A trip spec to a multi-day itinerary as JSON"),
        ("Streamed results", "One text box, with the plan streamed as it is written"),
        ("Cost tracking", "Tokens, cost and time for every plan"),
        ("Release v1", "Itinerary Planning Agent v1 with README, tests and demo"),
    ],
    "M3 · Flight and Hotel Agents": [
        ("Flight search", "Tool calling with Duffel flight search in test mode"),
        (
            "Rank the options",
            "Flights ranked by price and duration, stays by distance to the sights",
        ),
        ("Agents in parallel", "Both agents running at the same time, with retries"),
        ("Release v1", "Flight and Hotel Research Agents v1, open source"),
    ],
    "M4 · City Guide Q&A": [
        ("Index the guides", "Wikivoyage city guides chunked and indexed with pgvector"),
        ("Cited answers", "Answers about a city with links to their sources"),
        ("Retrieval tests", "Chunk size and top-k compared"),
        ("Release v1", "City Guide Q&A v1 with README, tests and demo"),
    ],
    "M5 · Coordinator and Budget": [
        ("Coordinator", "Specialists as tools, one shared trip context, and traces"),
        ("Budget agent", "Totals, scenarios, overrun alerts and the conflict rule"),
        ("Replanning", "Replans for weather and opening hours, and a booking approval gate"),
        ("Group mode", "Each traveller adds preferences through the share link"),
    ],
    "M6 · Eval Kit and launch": [
        ("Eval Kit", "Test sets of trip requests, rule checks and an LLM judge"),
        ("Eval Kit v1", "A pass rate, cost and speed report for any LLM app"),
        ("One app", "The six mini-projects wired together, with a map, in Docker"),
        ("Launch", "Monitoring, a cost cap and the public launch"),
    ],
}

MONTHS: dict[str, list[Week]] = {
    month: [Week(m * 4 + i, *entry) for i, entry in enumerate(entries, 1)]
    for m, (month, entries) in enumerate(_PLAN.items())
}
