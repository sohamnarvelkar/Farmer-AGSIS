"""
AGSIS - Configurable LLM Provider & LangSmith Observability Utilities
Supports Google Gemini, OpenAI, Anthropic, or compatible local endpoints.
"""
import hashlib
import logging
import time
from functools import lru_cache
from typing import Optional, Type, TypeVar
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger("agsis.core.llm")

T = TypeVar("T", bound=BaseModel)

# Short-lived in-memory cache for structured LLM responses (avoids repeat latency on demo/retries)
_LLM_CACHE: dict = {}
_LLM_CACHE_TTL_SEC = 300


@lru_cache(maxsize=8)
def _cached_llm(provider: str, model: str, api_key: str, temperature: float):
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        kwargs = {
            "model": model,
            "google_api_key": api_key,
            "temperature": temperature,
            "max_retries": 0,
            "timeout": settings.LLM_TIMEOUT_SECONDS,
        }
        if "2.5" in (model or ""):
            kwargs["thinking_budget"] = 0
        try:
            return ChatGoogleGenerativeAI(**kwargs)
        except TypeError:
            kwargs.pop("thinking_budget", None)
            return ChatGoogleGenerativeAI(**kwargs)
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=temperature,
            max_retries=0,
            timeout=settings.LLM_TIMEOUT_SECONDS,
        )
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            api_key=api_key,
            temperature=temperature,
            max_retries=0,
            timeout=settings.LLM_TIMEOUT_SECONDS,
        )
    elif provider == "local":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(model=model, temperature=temperature)
    return None


def get_llm(temperature: float = 0.2):
    """
    Return a cached LangChain chat model instance.
    Returns None if LLM_API_KEY is not configured or provider package is unavailable.
    """
    if not settings.llm_available:
        return None

    provider = (settings.LLM_PROVIDER or "google").lower()
    try:
        llm = _cached_llm(provider, settings.LLM_MODEL, settings.LLM_API_KEY or "", temperature)
        if llm is None:
            logger.warning(f"Unsupported LLM_PROVIDER: {provider}")
        return llm
    except Exception as e:
        logger.warning(f"Failed to initialize LLM provider '{provider}': {e}")
        return None


def invoke_structured_llm(
    schema: Type[T],
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.1,
) -> Optional[T]:
    """
    Invoke the configured LLM with a Pydantic structured output schema.
    Returns the validated Pydantic instance, or None if unavailable/failed.
    """
    cache_key = hashlib.sha256(f"{schema.__name__}|{system_prompt}|{user_prompt}".encode("utf-8")).hexdigest()
    cached = _LLM_CACHE.get(cache_key)
    if cached and (time.monotonic() - cached[0]) < _LLM_CACHE_TTL_SEC:
        return cached[1]

    llm = get_llm(temperature=temperature)
    if llm is None:
        return None

    try:
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
        from langchain_core.messages import SystemMessage, HumanMessage
        structured = llm.with_structured_output(schema)
        msgs = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(structured.invoke, msgs)
            try:
                result = fut.result(timeout=settings.LLM_TIMEOUT_SECONDS)
            except FuturesTimeout:
                logger.warning(f"Structured LLM call timed out after {settings.LLM_TIMEOUT_SECONDS}s ({schema.__name__})")
                return None
        parsed: Optional[T] = None
        if isinstance(result, schema):
            parsed = result
        elif isinstance(result, dict):
            parsed = schema.model_validate(result)
        if parsed is not None:
            _LLM_CACHE[cache_key] = (time.monotonic(), parsed)
        return parsed
    except Exception as e:
        logger.warning(f"Structured LLM call failed ({schema.__name__}): {e}")
        return None


def is_langsmith_enabled() -> bool:
    """Return True if LangSmith tracing is enabled and configured."""
    return bool(settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY)


def get_langsmith_client():
    """Return a LangSmith Client if tracing is enabled, else None."""
    if not is_langsmith_enabled():
        return None
    try:
        from langsmith import Client
        return Client(
            api_key=settings.LANGSMITH_API_KEY,
            api_url=settings.LANGSMITH_ENDPOINT,
        )
    except Exception as e:
        logger.warning(f"LangSmith client unavailable: {e}")
        return None


def redact_profile_for_logging(profile: dict) -> dict:
    """Return a redacted copy of profile suitable for logs/traces."""
    if not isinstance(profile, dict):
        return {}
    sensitive_keys = {"aadhaar", "aadhaar_number", "bank_account", "pan", "phone", "mobile", "email", "full_name"}
    return {
        k: ("***REDACTED***" if k.lower() in sensitive_keys else v)
        for k, v in profile.items()
    }
