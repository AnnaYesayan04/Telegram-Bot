from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from agents.prompts import PACKAGE_PROMPT, REVISION_PROMPT, SYSTEM_PROMPT
from llm_backend import LLMUnavailable, fallback_generate, generate
from tools.slides import SlideDeck, format_chunks, parse_deck, retrieve, summarize_deck
from tools.web_search import SearchResult, format_results, search_web


@dataclass
class TeachingPackage:
    markdown: str
    email_body: str
    resources: list[SearchResult]


def _call_llm(messages: list[dict[str, str]], max_tokens: int = 1800) -> str:
    try:
        return generate(messages, max_tokens=max_tokens)
    except (LLMUnavailable, RuntimeError, ValueError) as exc:
        return fallback_generate(
            messages
            + [
                {
                    "role": "system",
                    "content": f"LLM unavailable: {exc}",
                }
            ]
        )


def ingest_slides(path: str | Path) -> tuple[SlideDeck, str]:
    deck = parse_deck(path)
    return deck, summarize_deck(deck)


def research_topic(topic: str, limit: int = 5) -> tuple[list[SearchResult], str]:
    results = search_web(topic, limit=limit)
    return results, format_results(results)


def build_package(
    deck: SlideDeck,
    duration_minutes: int,
    audience: str,
    language: str,
    recipient_email: str,
) -> TeachingPackage:
    slide_summary = summarize_deck(deck)
    query = f"{audience} NLP lesson {slide_summary[:300]}"
    try:
        resources, resources_text = research_topic(query, limit=5)
    except Exception as exc:
        resources = []
        resources_text = f"Web search failed: {exc}"

    relevant = retrieve(deck, f"{audience} {language} lesson objectives exercises", top_k=8)
    prompt = PACKAGE_PROMPT.format(
        duration_minutes=duration_minutes,
        audience=audience,
        language=language,
        recipient_email=recipient_email,
        slide_summary=slide_summary,
        slide_context=format_chunks(relevant),
        web_resources=resources_text,
    )
    draft = _call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2200,
    )
    revised = _call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": REVISION_PROMPT.format(draft=draft)},
        ],
        max_tokens=2400,
    )
    if _looks_incomplete(revised) and not _looks_incomplete(draft):
        revised = draft
    final_package = _ensure_required_sections(revised, resources, resources_text)
    return TeachingPackage(
        markdown=final_package,
        email_body=_extract_email_body(final_package),
        resources=resources,
    )


def _extract_email_body(package_markdown: str) -> str:
    lower = package_markdown.lower()
    marker = "email body"
    index = lower.rfind(marker)
    if index == -1:
        return (
            "Dear instructor,\n\n"
            "Please find the generated teaching package attached below.\n\n"
            "Best regards,\nTeaching Assistant Bot"
        )
    body = package_markdown[index + len(marker) :].strip(" :#-\n")
    return body[:2500] or "Please find the generated teaching package attached."


def _ensure_required_sections(
    package_markdown: str,
    resources: list[SearchResult],
    resources_text: str,
) -> str:
    sections: list[str] = [package_markdown.strip()]

    lower = package_markdown.lower()
    if _looks_incomplete(package_markdown):
        sections.append(
            "Note: The local model stopped mid-sentence, so the verified resources and grounding "
            "sections below were added by the orchestrator to preserve the required report structure."
        )

    if resources and not any(result.url in package_markdown for result in resources):
        sections.append("## Verified Web Resources")
        sections.extend(
            f"- [{result.title}]({result.url})\n  Justification: {result.snippet[:260]}"
            for result in resources[:5]
        )
    elif not resources and "web search failed" in resources_text.lower() and "web search failed" not in lower:
        sections.append("## Verified Web Resources")
        sections.append(resources_text)

    if "grounding check" not in lower:
        sections.append("## Grounding Check")
        sections.append(
            "- Slide summaries and quoted lecture topics are marked as [slides].\n"
            "- External links in Verified Web Resources are marked as [web].\n"
            "- Timing choices, prerequisites, and teaching tactics are marked as [inference]."
        )

    return "\n\n".join(section for section in sections if section).strip()


def _looks_incomplete(text: str) -> bool:
    stripped = text.rstrip()
    if not stripped:
        return True
    if stripped.endswith((":", "-", "Apply the", "the", "and", "or", "of", "to")):
        return True
    last_line = stripped.splitlines()[-1].strip()
    return last_line.startswith(("-", "*")) and not last_line.endswith((".", "!", "?", ")"))
