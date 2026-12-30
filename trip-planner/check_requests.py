"""Week 2: run the trip spec prompts on the 10 messy requests and score them.

    uv run check_requests.py              both prompts on all 10 messages (20 LLM calls)
    uv run check_requests.py v2           one prompt (10 LLM calls)
    uv run check_requests.py --report     score the saved replies, no LLM calls

To try another model, set LLM_MODEL and give its replies their own file with
--results, or they replace the ones in ui/results/week02.json.

Replies are saved after each call and never asked for twice, so if the quota
runs out, run it again later. Changing a prompt, a request or LLM_MODEL makes
the saved reply out of date, and only those are asked for again.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from core.config import get_settings
from core.llm import LLMError, generate
from core.prompts import TRIP_SPEC_PROMPTS, trip_request_prompt
from core.spec_score import CORRECT, MARKS, score
from core.spec_text import parse_spec

ROOT = Path(__file__).parent
REQUESTS = ROOT / "agents" / "trip_spec_parser" / "requests.json"
RESULTS = ROOT / "ui" / "results" / "week02.json"


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def run(versions: list[str], cases: list[dict], results: Path | None = None) -> None:
    results = results or RESULTS
    model = get_settings().llm_model
    saved = {(r["version"], r["id"]): r for r in load(results)}
    for version in versions:
        for case in cases:
            key = (version, case["id"])
            asked = {
                "model": model,
                "system": TRIP_SPEC_PROMPTS[version],
                "request": case["request"],
            }
            if key in saved and asked.items() <= saved[key].items():
                continue
            try:
                result = generate(asked["system"], trip_request_prompt(case["request"]))
            except LLMError as exc:
                sys.exit(f"Stopped at {version}, request {case['id']}: {exc.message}")
            saved[key] = {
                "version": version,
                "id": case["id"],
                **asked,
                "text": result.text,
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "ms": result.ms,
            }
            rows = [saved[k] for k in sorted(saved)]
            results.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", "utf-8")
            print(f"{version}, request {case['id']}: saved")


def report(versions: list[str], cases: list[dict], results: Path | None = None) -> None:
    saved = load(results or RESULTS)
    by_id = {case["id"]: case for case in cases}
    totals = []
    for version in versions:
        rows = [r for r in saved if r["version"] == version and r["id"] in by_id]
        if not rows:
            continue
        counts, problems = Counter(), 0
        print(f"\n{version}")
        for row in rows:
            case, spec = by_id[row["id"]], parse_spec(row["text"])
            marks = score(spec.values, case)
            counts.update(marks.values())
            problems += len(spec.problems)
            print(f"  {row['id']}. {case['request']}")
            for field, mark in marks.items():
                if mark != CORRECT:
                    expected, got = case["expected"][field], spec.values[field]
                    print(f"     {mark}: {field}, expected {expected}, got {got}")
            for problem in spec.problems:
                print(f"     format: {problem}")
        tokens = sum(r["input_tokens"] + r["output_tokens"] for r in rows) / len(rows)
        cells = [f"{counts[mark]:>8}" for mark in MARKS]
        totals.append(f"{version:<8}{len(rows):>8}{''.join(cells)}{problems:>8}{tokens:>8.0f}")
    if not totals:
        sys.exit("Nothing saved yet. Run it without --report first.")
    print(f"\n{'prompt':<8}{'requests':>8}{''.join(f'{m:>8}' for m in MARKS)}  format  tokens")
    print("\n".join(totals))
    print("Fields are counted out of 10 per request. Tokens are the average per request.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the trip spec prompts.")
    parser.add_argument("versions", nargs="*", help="for example v1 (default: all)")
    parser.add_argument("--report", action="store_true", help="only score the saved replies")
    parser.add_argument("--results", type=Path, help="replies file (default: week02.json)")
    args = parser.parse_args()
    versions = args.versions or list(TRIP_SPEC_PROMPTS)
    if unknown := set(versions) - set(TRIP_SPEC_PROMPTS):
        parser.error(f"no such prompt: {', '.join(sorted(unknown))}")
    cases = load(REQUESTS)
    if not args.report:
        run(versions, cases, args.results)
    report(versions, cases, args.results)


if __name__ == "__main__":
    main()
