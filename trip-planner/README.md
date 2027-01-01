# Trip Planner

Season 1 of AI Systems Lab: one app that turns a sentence into a trip plan, and
grows into a corporate travel tool. Built in public, with 24 builds over 26 weeks.

**Week 1:** a FastAPI endpoint that asks an LLM to plan one day in a city,
and logs the tokens and time of every call.

**Week 2 (now):** two prompts that pull the details out of a messy trip request,
scored on 10 test requests.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a free Gemini API key from
[Google AI Studio](https://aistudio.google.com).

```sh
uv sync
cp .env.example .env      # then paste your key into .env
uv run hello_llm.py       # one plan, printed in the terminal
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000/docs and try `POST /plan-day`:

```json
{"city": "London", "interests": ["food", "slow mornings"]}
```

The response has `plan`, `input_tokens`, `output_tokens` and `ms`.

## The Streamlit app

```sh
uv run streamlit run ui/streamlit_app.py
```

- **Trip Planner:** plan a day in a city. Each plan uses one LLM request.
- **Weekly builds:** all 24 builds of Season 1. Week 1 replays saved runs of the
  three prompts for free, or runs them live with three requests. Week 2 replays
  both trip spec prompts on the 10 test requests, and compares three models.

When a week ships, add `ui/weeks/weekNN.py` and it is marked as shipped.

## Choose the model

The app uses the OpenAI SDK, so these three settings in `.env` pick the provider:

| Provider | `LLM_BASE_URL` | `LLM_API_KEY` | `LLM_MODEL` |
|---|---|---|---|
| Gemini (default) | `https://generativelanguage.googleapis.com/v1beta/openai/` | Gemini key | a Gemini model |
| Claude | `https://api.anthropic.com/v1/` | Anthropic key | a Claude model |

Claude's compatibility endpoint is meant mainly for testing and comparing models.

The free tier has a small daily request limit, and Google may use free-tier
prompts to improve its products. Don't send anything private.

## When something fails

| You see | Meaning |
|---|---|
| Server won't start, "Field required" | `.env` is missing, or lacks that setting |
| 502 "rejected the API key" | Check `LLM_API_KEY` matches the provider |
| 502 "model was not found" | Check `LLM_MODEL` and `LLM_BASE_URL` |
| 429 | The free quota is used up for now |
| 504 | The LLM took longer than `LLM_TIMEOUT_SECONDS` |

## Code

```
core/llm.py          the only file that calls the LLM
core/config.py       settings from .env
core/prompts.py      prompts for the day planner and the trip spec parser
core/plan_text.py    reads the stops out of a plan
core/spec_text.py    reads the fields out of a trip spec reply
core/spec_score.py   marks each field against the expected answer
app/main.py          the API
ui/                  the Streamlit app: planner, roadmap and weekly pages
hello_llm.py         smallest possible call
compare_prompts.py   runs the 3 prompts on 3 cities (9 requests)
check_requests.py    scores the trip spec prompts on 10 messy requests (20 requests)
agents/              one folder per mini-project, starting with trip_spec_parser
```

## Tests

```sh
uv run pytest        # uses a fake LLM server: no key, no quota
uv run ruff check .
```
