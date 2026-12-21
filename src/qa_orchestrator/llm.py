"""LLM factory (Gemini via GEMINI_API_KEY)."""
import asyncio
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import GoogleAPIError

from .config import settings


def get_llm(max_output_tokens: int | None = None) -> ChatGoogleGenerativeAI:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not set (.env or $env:GEMINI_API_KEY).")
    kwargs: dict[str, Any] = {}
    if max_output_tokens:
        kwargs["max_output_tokens"] = max_output_tokens
    return ChatGoogleGenerativeAI(
        model=settings.model,
        google_api_key=settings.gemini_api_key,
        temperature=0,
        **kwargs,
    )


def text_of(msg: Any) -> str:
    """Normalize response content (string or block list) to text."""
    c = getattr(msg, "content", msg)
    if isinstance(c, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in c)
    return str(c)


async def ainvoke_with_retry(
    llm: ChatGoogleGenerativeAI,
    messages: list[tuple[str, str]],
    *,
    attempts: int = 8,
) -> Any:
    """Retry transient Gemini server errors with exponential backoff."""
    retryable_codes = {429, 500, 502, 503, 504}
    for attempt in range(attempts):
        try:
            return await llm.ainvoke(messages)
        except GoogleAPIError as exc:
            if exc.code not in retryable_codes or attempt == attempts - 1:
                raise
            await asyncio.sleep(2 ** attempt)
