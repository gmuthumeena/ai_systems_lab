# Learnings

## Week 1

### System prompts compared

Run `uv run compare_prompts.py`, read `prompt-results.md`, then fill this in.

| Prompt | What it adds | What changed in the plans | Output tokens |
|---|---|---|---|
| v1 | Role and one instruction | | |
| v2 | Rules on stops, distance and pace | | |
| v3 | Fixed format, no made-up prices or hours | | |

Winner (set it as `ACTIVE_VERSION` in `core/prompts.py`):

### What surprised me

-

### Notes from the code

- Gemini answers a bad API key with HTTP 400, not 401.
- Providers may count thinking tokens only in `total_tokens`, so `core/llm.py`
  takes `output_tokens` from the total.
- The OpenAI SDK's timeout is in seconds, and it retries twice unless you set
  `max_retries=0`.

### Week log

1.
2.
3.
4.
5.
