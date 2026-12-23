"""The only file that knows how we talk to the LLM.

It uses the OpenAI SDK's chat completions, so any provider with a compatible
endpoint works: LLM_BASE_URL, LLM_API_KEY and LLM_MODEL choose which one.
Everything else calls generate() and handles LLMError.
"""

import logging
import time
from dataclasses import dataclass
from functools import lru_cache

import openai

from core.config import get_settings

logger = logging.getLogger("trip_planner.llm")


@dataclass(frozen=True)
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int  # includes thinking tokens, which are billed as output
    ms: int


class LLMError(Exception):
    """A failed LLM call, with the HTTP status our own API should return."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@lru_cache
def _client() -> openai.OpenAI:
    settings = get_settings()
    return openai.OpenAI(
        api_key=settings.llm_api_key.get_secret_value(),
        base_url=settings.llm_base_url,
        timeout=settings.llm_timeout_seconds,
        # The SDK retries twice by default. With a small daily quota, one
        # request from us should be one request to the provider.
        max_retries=0,
    )


def generate(system: str, prompt: str) -> LLMResult:
    """Send one prompt and return the text, token counts and time taken."""
    model = get_settings().llm_model
    start = time.perf_counter()
    try:
        response = _client().chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        )
    except openai.APIError as exc:
        error = _to_llm_error(exc)
        logger.warning(
            "llm_call model=%s status=error http=%d ms=%d cause=%s",
            model,
            error.status_code,
            _ms_since(start),
            _describe(exc),
        )
        raise error from exc

    ms = _ms_since(start)
    usage = response.usage
    input_tokens = (usage and usage.prompt_tokens) or 0
    completion_tokens = (usage and usage.completion_tokens) or 0
    total_tokens = (usage and usage.total_tokens) or 0
    # Thinking is billed as output, but a provider may leave it out of
    # completion_tokens and count it only in the total.
    output_tokens = max(completion_tokens, total_tokens - input_tokens)
    text = response.choices[0].message.content if response.choices else None

    logger.info(
        "llm_call model=%s status=%s input_tokens=%d output_tokens=%d ms=%d",
        model,
        "ok" if text else "empty",
        input_tokens,
        output_tokens,
        ms,
    )
    if not text:  # for example, blocked by a safety filter
        raise LLMError(502, "The LLM returned no text. Try rewording the request.")
    return LLMResult(text, input_tokens, output_tokens, ms)


def _to_llm_error(exc: openai.APIError) -> LLMError:
    # A timeout is also a connection error, so check for it first.
    if isinstance(exc, openai.APITimeoutError):
        return LLMError(504, "The LLM took too long to answer. Try again.")
    if isinstance(exc, openai.APIConnectionError):
        return LLMError(502, "Could not reach the LLM provider. Check LLM_BASE_URL.")
    if not isinstance(exc, openai.APIStatusError):
        return LLMError(502, "The LLM provider sent an unreadable answer.")
    code = exc.status_code
    if code == 429:
        return LLMError(429, "The LLM quota is used up. Wait a while and try again.")
    if code == 504:
        return LLMError(504, "The LLM took too long to answer. Try again.")
    if code == 404:
        return LLMError(502, "The LLM model was not found. Check LLM_MODEL and LLM_BASE_URL.")
    # Gemini answers a bad key with 400, not 401, so look at the message too.
    if code in (401, 403) or "api key" in exc.message.lower():
        return LLMError(502, "The LLM provider rejected the API key. Check LLM_API_KEY.")
    if code >= 500:
        return LLMError(502, "The LLM provider had an error. Try again.")
    return LLMError(502, "The LLM provider rejected the request.")


def _describe(exc: openai.APIError) -> str:
    if isinstance(exc, openai.APIStatusError):
        return exc.message
    return type(exc).__name__


def _ms_since(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)
