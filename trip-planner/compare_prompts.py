"""Day 5: run every system prompt on every city and save the plans side by side.

    uv run compare_prompts.py                 3 prompts x 3 cities = 9 requests
    uv run compare_prompts.py London          3 requests

Results are added to prompt-results.md after each call, so hitting the quota
halfway loses nothing. Run the remaining cities later.
"""

import sys
from pathlib import Path

from core.llm import LLMError, generate
from core.prompts import DAY_PLANNER_PROMPTS, day_prompt

RESULTS = Path("prompt-results.md")
INTERESTS = ["food", "slow mornings"]


def main() -> None:
    cities = sys.argv[1:] or ["New York", "London", "Chennai"]
    for city in cities:
        for version, system in DAY_PLANNER_PROMPTS.items():
            try:
                result = generate(system, day_prompt(city, INTERESTS))
            except LLMError as exc:
                sys.exit(f"Stopped at {city} {version}: {exc.message}")
            stats = f"{result.input_tokens} in, {result.output_tokens} out, {result.ms} ms"
            with RESULTS.open("a", encoding="utf-8") as file:
                file.write(f"## {city}, {version}\n\n{stats}\n\n{result.text}\n\n")
            print(f"{city} {version}: {stats}")
    print(f"Plans saved to {RESULTS}. Write what you notice in LEARNINGS.md.")


if __name__ == "__main__":
    main()
