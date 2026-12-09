"""Deterministic extractive summarizer; this is not a neural/AI model."""
from __future__ import annotations

import re
from collections import Counter

_WORD_RE = re.compile(r"[A-Za-z0-9]+|[\u0E00-\u0E7F]+")
_STOPWORDS = {
    "และ", "หรือ", "ที่", "ซึ่ง", "จาก", "เป็น", "ได้", "ให้", "ใน", "ของ",
    "กับ", "โดย", "เมื่อ", "แล้ว", "ว่า", "แต่", "นี้", "นั้น", "ยัง", "มี",
    "จะ", "ก็", "ไม่", "ไป", "มา", "การ", "ความ", "เพื่อ", "ต่อ", "อย่าง",
    "the", "and", "for", "that", "with", "this", "from", "are", "was",
    "were", "has", "have", "had", "not", "but", "you", "your", "into",
}


def split_sentences(text: str) -> list[str]:
    chunks = re.split(r"(?<=[.!?。！？])\s+|\n+", text or "")
    return [chunk.strip() for chunk in chunks if len(chunk.strip()) >= 20]


def _terms(sentence: str) -> list[str]:
    terms = [term.lower() for term in _WORD_RE.findall(sentence)]
    return [term for term in terms if term not in _STOPWORDS and len(term) > 1]


def summarize(text: str, *, max_sentences: int = 5, max_chars: int = 1200) -> str:
    """Select representative source sentences without inventing new claims."""
    sentences = split_sentences(text)
    if not sentences:
        return (text or "").strip()[:max_chars]
    if len(sentences) <= max_sentences:
        return "\n".join(sentences)[:max_chars]

    frequency = Counter(term for sentence in sentences for term in _terms(sentence))
    scores: list[tuple[float, int, str]] = []
    for index, sentence in enumerate(sentences):
        terms = _terms(sentence)
        if not terms:
            score = 0.0
        else:
            score = sum(frequency[term] for term in terms) / (len(terms) ** 0.65)
        # Small position bias favors introductory statements without dominating.
        score += max(0.0, 1.0 - index / max(1, len(sentences))) * 0.25
        scores.append((score, index, sentence))

    chosen = sorted(scores, key=lambda item: (-item[0], item[1]))[:max_sentences]
    chosen.sort(key=lambda item: item[1])
    output: list[str] = []
    used = 0
    for _, _, sentence in chosen:
        extra = len(sentence) + (1 if output else 0)
        if used + extra > max_chars:
            remaining = max_chars - used
            if remaining > 40:
                output.append(sentence[:remaining].rstrip())
            break
        output.append(sentence)
        used += extra
    return "\n".join(output)


def summarize_sections(
    sections: list[dict], *, max_sections: int = 24,
    max_chars: int = 9000, blocks_per_section: int = 2,
    max_block_chars: int = 500,
) -> str:
    """Build a transparent, source-only overview organized by page headings.

    This intentionally selects source paragraphs instead of inventing new prose.
    It is suitable for v0.1.x, which has no neural or generative model.
    """
    output: list[str] = []
    used = 0
    for section in sections[:max(1, min(max_sections, 100))]:
        title = str(section.get("title") or "Untitled section").strip()
        blocks = section.get("blocks", [])
        if not isinstance(blocks, list):
            continue
        candidates = [str(item).strip() for item in blocks if len(str(item).strip()) >= 40]
        if not candidates:
            continue
        chosen = candidates[:max(1, min(blocks_per_section, 4))]
        heading = f"[{title}]"
        chunk = [heading]
        for block in chosen:
            if len(block) > max_block_chars:
                block = block[:max_block_chars].rsplit(" ", 1)[0].rstrip() + " …"
            chunk.append(block)
        rendered = "\n".join(chunk)
        extra = len(rendered) + (2 if output else 0)
        if used + extra > max_chars:
            break
        output.append(rendered)
        used += extra
    return "\n\n".join(output)
