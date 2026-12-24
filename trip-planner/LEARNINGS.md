# Learnings

## Week 1

### System prompts compared

Run `uv run compare_prompts.py`, read `prompt-results.md`, then fill this in.

| Prompt | What it adds | What changed in the plans | Output tokens |
|---|---|---|---|
| v1 | Role and one instruction | 6 stops in all three cities. Full day, but long prose. | 361 (273-427) |
| v2 | Rules on stops, distance and pace | Listed travel time, but the longest answers. Lisbon ended at lunch and Jaipur at 5 PM. | 399 (319-501) |
| v3 | Fixed format, no made-up prices or hours | 5 stops, exact format and a "Check first:" line in all three. Shortest answers. | 191 (182-199) |

Token figures are the average (and range) of one run each for Lisbon, Tokyo and Jaipur.

Winner (set it as `ACTIVE_VERSION` in `core/prompts.py`): v3

### What surprised me

- The longest prompt (v3, 122 input tokens) used the fewest tokens in total: about
  313 per request, against 391 for v1 and 469 for v2.
- Adding rules did not make every answer better: v2 stopped before the evening in
  two of three cities.
- A fixed format does not check facts or distances. Every plan still needs verifying.

### Notes from the code

- Gemini answers a bad API key with HTTP 400, not 401.
- Providers may count thinking tokens only in `total_tokens`, so `core/llm.py`
  takes `output_tokens` from the total.
- The OpenAI SDK's timeout is in seconds, and it retries twice unless you set
  `max_retries=0`.

### What I learned

- **Picking a stable version:** model names change often and some are previews, so
  choose one marked stable and keep it in `LLM_MODEL`, not in the code.
- **Token processing:** input tokens are what I send (system and user prompt),
  output tokens are what the model writes, and thinking tokens are billed as output.
  A longer prompt can still cost less overall if it gets a shorter answer.
- **OpenAI vs Google API:** Google's own SDK is the native way to call Gemini. The
  OpenAI SDK also works through Google's compatible endpoint, which makes changing
  provider mostly a settings change, though some native features may not be available.

### Week log

1. Set up the project: FastAPI, settings from `.env` and `uv`.
2. Made my first LLM call and looked at token counts and time taken.
3. Built `POST /plan-day` with input limits and tests against a fake LLM server.
4. Compared Google's API with the OpenAI SDK, and switched to the OpenAI SDK. Hit
   503 and 504 errors along the way.
5. Compared three prompts on three cities, chose v3 and published Build #01.
