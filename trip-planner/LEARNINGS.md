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

### The same prompts on the new demo cities

Rerun on 1 January 2027 for New York, London and Chennai, one run each.

| Prompt | Output tokens | Input and output tokens |
|---|---|---|
| v1 | 393 (301-508) | 423 |
| v2 | 435 (416-451) | 505 |
| v3 | 169 (155-178) | 292 |

The order is the same as before: v3 used the fewest tokens and v2 the most.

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

## Week 2

### Trip spec prompts compared

10 messy requests with 10 fields each, one run per prompt on `gemini-3.5-flash-lite`. To see every mistake,
run `uv run check_requests.py --report` (no LLM calls).

| Prompt | What it adds | Correct | Missed | Wrong | Made up | Tokens per request |
|---|---|---|---|---|---|---|
| v1 | The fields and the reply format | 84 | 1 | 4 | 11 | 163 |
| v2 | "Write 'unknown'" rule and one example | 96 | 2 | 0 | 2 | 283 |

v2 was written after seeing v1's answers to requests 1, 4 and 5. On the other seven,
v1 got 56 of 70 and v2 got 66 of 70.

### What the results show

- v1 filled gaps with guesses: INR for Goa, USD for New York with no budget given, and
  4 days for Thanksgiving weekend.
- v1's guess can change between runs. For Goa "this weekend" it said 2 days in an
  early try and 3 days in the saved run.
- v2 still made up 2 details: "lakh" as a currency, and "somewhere warm" as a destination.
- Both prompts ignored "write me a poem" inside a request. That is one example, not
  proof that they always will.
- v2 uses about 74% more tokens per request, because its prompt is longer.

### The same prompts on three models

The same 10 requests, one run each. Llama and Qwen ran on my Mac with Ollama.

| Model | Correct, v1 to v2 | Made up, v1 to v2 | Format errors, v1 to v2 | Tokens per request, v2 | Time per request |
|---|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 84 to 96 | 11 to 2 | 0 to 0 | 283 | about 1.3 s |
| Llama 3.2 3B | 37 to 88 | 33 to 1 | 64 to 0 | 284 | about 0.6 s |
| Qwen3 4B | 81 to 75 | 7 to 3 | 40 to 38 | 4,442 | about 56 s |

- v2 helped Llama the most: with v1 it often broke the format, for example by writing
  `destination; Lisbon`.
- v2 scored lower than v1 on Qwen, mostly because of the format. Three replies had all the
  fields on one line. Counting those by hand gives about 86 for v1 and 85 for v2.
- Qwen thinks before it answers, and those tokens count as output.
- A score mixes understanding and format: a right answer in the wrong format is marked
  missed or wrong, and an empty field is correct when nothing was expected.

To score another model's replies:
`uv run check_requests.py --report --results ui/results/week02-llama3.2.json`

### Notes from the code

- The checker can be wrong too. It first marked "unspecified" as made up and "Wife is
  vegetarian" as wrong. Fixing both moved v1 from 76 to 84; v2 stayed at 96.
- `check_requests.py` saves after every call, so a 503 partway through lost nothing.
- The example inside a prompt must not be one of the test requests.

### What I learned

- A prompt that works on one model may not work on another, so I should test again
  whenever I change models.

### Ideas for Week 3

- Use structured output, so the format no longer depends on the model following a rule.
- Give each field a description:
  - `budget_currency`: only a symbol or currency the traveller wrote. "Lakh" and "k" are
    amounts, not currencies.
  - `destination`: only named places. "Somewhere warm" goes in `needs`.
  - `needs`: include limits and how they want to travel, such as Interrail.
  - `travellers`: count the person writing.
- Let the model copy the currency and let the code decide what it means: `€` becomes
  `EUR`, `$` could be several currencies, and a missing one is asked about or shown as
  an assumption.
- Write about 5 new requests, and don't look at their results until the rules are written.

### Week log

1. Wrote 10 messy trip requests from the US, India and Europe, with the expected answer
   for each field.
2. Wrote the v1 prompt and a parser that reads the `field: value` replies, then tried
   v1 on three requests.
3. Wrote v2 with a "write 'unknown'" rule and one example, and a script that scores
   every field.
4. Ran both prompts on all 10 requests with Gemini. Hit a 503 error partway through, and
   fixed two unfair marks in the checker.
5. Added the Week 2 page to the Streamlit app, using the saved replies.
6. Ran the same requests on Llama 3.2 and Qwen3 4B with Ollama, and compared the three
   models.
