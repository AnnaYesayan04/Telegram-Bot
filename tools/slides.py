from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from pptx import Presentation


@dataclass
class SlideChunk:
    page: int
    text: str
    label: str = "page"

    @property
    def reference(self) -> str:
        return f"{self.label} {self.page}"


@dataclass
class SlideDeck:
    path: Path
    chunks: list[SlideChunk]

    @property
    def text(self) -> str:
        return "\n\n".join(f"[{chunk.reference}] {chunk.text}" for chunk in self.chunks)


def _clean_text(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_pdf(path: str | Path) -> SlideDeck:
    pdf_path = Path(path)
    reader = PdfReader(str(pdf_path))
    chunks: list[SlideChunk] = []
    for index, page in enumerate(reader.pages, start=1):
        text = _clean_text(page.extract_text() or "")
        if text:
            chunks.append(SlideChunk(page=index, text=text))
    if not chunks:
        raise ValueError("No extractable text found in the PDF. Try a text-based PDF instead of scanned images.")
    return SlideDeck(path=pdf_path, chunks=chunks)


def parse_pptx(path: str | Path) -> SlideDeck:
    pptx_path = Path(path)
    presentation = Presentation(str(pptx_path))
    chunks: list[SlideChunk] = []
    for index, slide in enumerate(presentation.slides, start=1):
        text = _clean_text("\n".join(_iter_shape_text(slide.shapes)))
        if text:
            chunks.append(SlideChunk(page=index, text=text, label="slide"))
    if not chunks:
        raise ValueError("No extractable text found in the PPTX. Image-only slides are not supported.")
    return SlideDeck(path=pptx_path, chunks=chunks)


def parse_deck(path: str | Path) -> SlideDeck:
    deck_path = Path(path)
    suffix = deck_path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(deck_path)
    if suffix == ".pptx":
        return parse_pptx(deck_path)
    raise ValueError("Unsupported file type. Please upload a PDF or PPTX slide deck.")


def _iter_shape_text(shapes) -> list[str]:
    texts: list[str] = []
    for shape in shapes:
        if getattr(shape, "has_text_frame", False):
            text = shape.text.strip()
            if text:
                texts.append(text)
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    texts.append(" | ".join(cells))
        if hasattr(shape, "shapes"):
            texts.extend(_iter_shape_text(shape.shapes))
    return texts


def summarize_deck(deck: SlideDeck, max_pages: int = 12) -> str:
    pages = deck.chunks[:max_pages]
    bullet_lines = []
    for chunk in pages:
        first_lines = [line.strip() for line in chunk.text.splitlines() if line.strip()]
        excerpt = " ".join(first_lines)[:450]
        bullet_lines.append(f"- {chunk.reference}: {excerpt}")
    if len(deck.chunks) > max_pages:
        bullet_lines.append(f"- {len(deck.chunks) - max_pages} more pages omitted from summary.")
    return "\n".join(bullet_lines)


def retrieve(deck: SlideDeck, query: str, top_k: int = 6) -> list[SlideChunk]:
    query_terms = {term.lower() for term in re.findall(r"[A-Za-z0-9_]+", query) if len(term) > 2}
    if not query_terms:
        return deck.chunks[:top_k]

    scored: list[tuple[int, SlideChunk]] = []
    for chunk in deck.chunks:
        words = re.findall(r"[A-Za-z0-9_]+", chunk.text.lower())
        score = sum(1 for word in words if word in query_terms)
        if score:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:top_k]] or deck.chunks[:top_k]


def format_chunks(chunks: list[SlideChunk], max_chars: int = 6000) -> str:
    rendered: list[str] = []
    used = 0
    for chunk in chunks:
        block = f"[{chunk.reference}]\n{chunk.text}\n"
        if used + len(block) > max_chars:
            break
        rendered.append(block)
        used += len(block)
    return "\n".join(rendered).strip()
