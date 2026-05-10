from __future__ import annotations

import html
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


class _DuckDuckGoParser:
    LINK_RE = re.compile(r'<a[^>]*class="result__a"[^>]*href="(?P<href>.*?)"[^>]*>(?P<title>.*?)</a>', re.S)
    SNIPPET_RE = re.compile(r'<a[^>]*class="result__snippet"[^>]*>(?P<snippet>.*?)</a>', re.S)

    @staticmethod
    def clean(raw: str) -> str:
        text = re.sub(r"<.*?>", "", raw)
        return html.unescape(text).strip()

    @classmethod
    def parse(cls, body: str, limit: int) -> list[SearchResult]:
        results: list[SearchResult] = []
        snippets = [cls.clean(match.group("snippet")) for match in cls.SNIPPET_RE.finditer(body)]
        for index, link_match in enumerate(cls.LINK_RE.finditer(body)):
            href = html.unescape(link_match.group("href"))
            parsed = urllib.parse.urlparse(href)
            query = urllib.parse.parse_qs(parsed.query)
            url = query.get("uddg", [href])[0]
            if url.startswith("//"):
                url = "https:" + url
            snippet = snippets[index] if index < len(snippets) else "Useful external resource for the lecture topic."
            results.append(
                SearchResult(
                    title=cls.clean(link_match.group("title")),
                    url=url,
                    snippet=snippet,
                )
            )
            if len(results) >= limit:
                break
        return results


def search_web(query: str, limit: int = 5) -> list[SearchResult]:
    timeout = int(os.getenv("WEB_SEARCH_TIMEOUT", "8"))
    params = urllib.parse.urlencode({"q": query})
    request = urllib.request.Request(
        f"https://duckduckgo.com/html/?{params}",
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read().decode("utf-8", errors="replace")
    results = _DuckDuckGoParser.parse(body, limit=limit)
    return results or fallback_resources(limit=limit)


def fallback_resources(limit: int = 5) -> list[SearchResult]:
    resources = [
        SearchResult(
            title="Stanford CS224N: Natural Language Processing with Deep Learning",
            url="https://web.stanford.edu/class/cs224n/",
            snippet="Course materials and lectures for core NLP topics, useful for instructor background and examples.",
        ),
        SearchResult(
            title="Hugging Face NLP Course",
            url="https://huggingface.co/learn/nlp-course/chapter1/1",
            snippet="Practical NLP lessons with model examples, tokenization, transformers, and downstream tasks.",
        ),
        SearchResult(
            title="Speech and Language Processing",
            url="https://web.stanford.edu/~jurafsky/slp3/",
            snippet="Open textbook draft by Jurafsky and Martin covering language models, sequence labeling, and NLP foundations.",
        ),
        SearchResult(
            title="The Illustrated Transformer",
            url="https://jalammar.github.io/illustrated-transformer/",
            snippet="Visual explanation of transformer architecture that is useful for lecture examples and recaps.",
        ),
        SearchResult(
            title="PyTorch Sequence Models Tutorial",
            url="https://docs.pytorch.org/tutorials/beginner/nlp/sequence_models_tutorial.html",
            snippet="Hands-on sequence modeling tutorial with code, suitable for exercises or demonstrations.",
        ),
    ]
    return resources[:limit]


def format_results(results: list[SearchResult]) -> str:
    if not results:
        return "No web results available."
    return "\n".join(
        f"- {item.title}\n  URL: {item.url}\n  Why useful: {item.snippet[:240]}"
        for item in results
    )
