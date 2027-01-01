"""The 24 builds of Season 1, over 26 weeks. Add a page in weeks/ when a build ships."""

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


# Weeks 13 and 26 are catch-up weeks with no build, so they are left out.
MONTHS: dict[str, list[Week]] = {
    "M1 · Trip Request to JSON": [
        Week(
            1,
            "First LLM call",
            "A first LLM call from a FastAPI backend, and three prompts compared",
        ),
        Week(2, "Prompt templates", "Prompt templates and a test file of 10 messy trip requests"),
        Week(3, "Trip spec as JSON", "One sentence to a validated trip spec, with a retry"),
        Week(4, "Release 1", "The 10 requests scored, with README and demo"),
    ],
    "M2 · Itinerary, Live Online": [
        Week(5, "Multi-day itinerary", "A trip spec to a multi-day itinerary as JSON"),
        Week(6, "Streamed results", "A web page with one text box and streamed results"),
        Week(7, "Compare models", "Quality, cost and speed compared on 20 test requests"),
        Week(
            8, "Release 2", "The app online for everyone, with a request limit and a daily cost cap"
        ),
    ],
    "M3 · Flight and Hotel Tools": [
        Week(9, "Flight search", "Tool calling with flight search, and a trace for every step"),
        Week(10, "Hotel search", "Hotels searched in parallel with flights, with retries"),
        Week(11, "MCP server", "Both searches behind one MCP server"),
        Week(12, "Release 3", "A budget tool in plain Python, and 20 tool-choice tests"),
    ],
    "M4 · City Guide RAG": [
        Week(
            14,
            "Index the guides",
            "Wikivoyage city guides split into chunks and stored in pgvector",
        ),
        Week(15, "Cited answers", "Answers with source links, or “I don't know”"),
        Week(16, "Retrieval tests", "Chunk size and search methods compared on 30 questions"),
        Week(17, "Release 4", "Itineraries that use the guide and check opening hours"),
    ],
    "M5 · Corporate Layer": [
        Week(18, "Coordinator", "One coordinator that calls all the tools"),
        Week(19, "Travel policy", "A policy check, with demo traveller and manager roles"),
        Week(20, "Approval and audit", "Manager approval and an audit log"),
        Week(21, "Release 5", "10 prompt injection attacks added to the tests, and fixes"),
    ],
    "M6 · Launch": [
        Week(22, "Replanning", "“It's raining” changes only the days affected"),
        Week(23, "Automatic tests", "The test sets run on every code change"),
        Week(24, "Monitoring", "Cost, speed and failures tracked, with alerts and caching"),
        Week(25, "Release 6", "Public launch, case study and demo video"),
    ],
}
