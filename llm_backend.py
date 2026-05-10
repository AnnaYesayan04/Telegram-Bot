from __future__ import annotations

import os
from functools import lru_cache
from typing import Iterable

from config import env_float, env_int


class LLMUnavailable(RuntimeError):
    pass


def _format_prompt(messages: Iterable[dict[str, str]]) -> str:
    parts: list[str] = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "").strip()
        if not content:
            continue
        if role == "system":
            parts.append(f"System: {content}")
        elif role == "assistant":
            parts.append(f"Assistant: {content}")
        else:
            parts.append(f"User: {content}")
    parts.append("Assistant:")
    return "\n\n".join(parts)


@lru_cache(maxsize=1)
def _load_model():
    model_path = os.getenv("LLM_MODEL_PATH", "").strip()
    if not model_path:
        raise LLMUnavailable("LLM_MODEL_PATH is not set.")
    if not os.path.exists(model_path):
        raise LLMUnavailable(f"Local GGUF model not found: {model_path}")

    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise LLMUnavailable(
            "llama-cpp-python is not installed. Run: pip install -r requirements.txt"
        ) from exc

    return Llama(
        model_path=model_path,
        n_ctx=env_int("LLM_CONTEXT_LENGTH", 4096),
        n_threads=env_int("LLM_THREADS", max(1, os.cpu_count() or 2)),
        n_gpu_layers=0,
        verbose=False,
    )


def generate(
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> str:
    llm = _load_model()
    prompt = _format_prompt(messages)
    output = llm(
        prompt,
        max_tokens=max_tokens or env_int("LLM_MAX_TOKENS", 900),
        temperature=temperature if temperature is not None else env_float("LLM_TEMPERATURE", 0.25),
        stop=["\nUser:", "\nSystem:"],
    )
    return output["choices"][0]["text"].strip()


def fallback_generate(messages: list[dict[str, str]]) -> str:
    prompt = messages[-1]["content"] if messages else ""
    return (
        "Local LLM is unavailable, so this deterministic fallback was used.\n\n"
        "Summary: review the extracted slide topics, turn them into learning objectives, "
        "allocate time for explanation, examples, practice, and recap, then verify all "
        "claims against slide references and web sources.\n\n"
        f"Prompt excerpt:\n{prompt[:1200]}"
    )
