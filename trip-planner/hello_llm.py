"""Day 2: the smallest possible LLM call. Uses one request of your quota."""

import sys

from core.llm import LLMError, generate

try:
    result = generate(
        "You are a travel planner.",
        "Plan one day in Lisbon for two people who love food and slow mornings.",
    )
except LLMError as exc:
    sys.exit(f"Error: {exc.message}")

print(result.text)
print(f"\ninput tokens: {result.input_tokens}, output tokens: {result.output_tokens}")
print(f"time: {result.ms} ms")
