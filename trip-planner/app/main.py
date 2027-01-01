"""The Trip Planner API."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from core.config import get_settings
from core.llm import LLMError, generate
from core.prompts import ACTIVE_VERSION, DAY_PLANNER_PROMPTS, day_prompt

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
# These log every HTTP request, which would drown our one line per LLM call.
for noisy in ("httpx2", "openai"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_settings()  # a missing setting stops the server here, not on the first request
    yield


app = FastAPI(title="Trip Planner", version="0.1.0", lifespan=lifespan)

# Every character sent to the LLM is metered, so cap the input.
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class DayRequest(BaseModel):
    city: ShortText = Field(examples=["London"])
    interests: list[ShortText] = Field(
        default=[], max_length=10, examples=[["food", "slow mornings"]]
    )


class DayPlan(BaseModel):
    plan: str
    input_tokens: int
    output_tokens: int
    ms: int


# A plain def, not async: the LLM call blocks, so FastAPI runs it in a thread.
@app.post("/plan-day")
def plan_day(request: DayRequest) -> DayPlan:
    """Plan one day in a city."""
    try:
        result = generate(
            DAY_PLANNER_PROMPTS[ACTIVE_VERSION], day_prompt(request.city, request.interests)
        )
    except LLMError as exc:
        raise HTTPException(exc.status_code, exc.message) from exc
    return DayPlan(
        plan=result.text,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        ms=result.ms,
    )
