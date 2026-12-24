"""One paper, as parsed from the arXiv Atom feed."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Paper:
    arxiv_id: str                 # without the version suffix
    version: int
    title: str
    abstract: str
    published: datetime
    updated: datetime
    categories: list[str]
    authors: list[str]
    url: str

    # filled in by relevance scoring
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)
    arabic_relevant: bool = False

    @property
    def text(self) -> str:
        return f"{self.title} {' '.join(self.categories)} {self.abstract}".lower()

    @property
    def age_hours(self) -> float:
        return (datetime.now(timezone.utc) - self.published).total_seconds() / 3600

    def to_json(self) -> dict[str, Any]:
        return {
            "arxiv_id": self.arxiv_id,
            "version": self.version,
            "title": self.title,
            "abstract": self.abstract,
            "published": self.published.isoformat(),
            "categories": self.categories,
            "authors": self.authors,
            "url": self.url,
            "score": round(self.score, 1),
            "reasons": self.reasons,
            "arabic_relevant": self.arabic_relevant,
        }


METRIC_PATTERNS = [
    # "+2.3 BLEU", "improves by 4.1 points", "84.1% mIoU", "WER of 12.3"
    re.compile(r"[+-]?\d+(?:\.\d+)?\s*(?:%|percent|points?)?\s*(?:BLEU|METEOR|ROUGE|WER|CER|mIoU|IoU|mAP|AP|F1|accuracy|precision|recall|perplexity)", re.I),
    re.compile(r"(?:BLEU|WER|CER|mIoU|mAP|F1|accuracy)\s*(?:of|score|reaches|improves to)?\s*\d+(?:\.\d+)?", re.I),
    re.compile(r"\d+(?:\.\d+)?\s*(?:k|K|M|B)\s*(?:parameters|tokens|samples|examples)", re.I),
]


def extract_metrics(abstract: str, limit: int = 2) -> list[str]:
    """Pull quotable numbers out of the abstract. Extractive, never invented."""
    found: list[str] = []
    for pattern in METRIC_PATTERNS:
        for match in pattern.finditer(abstract):
            snippet = " ".join(match.group(0).split())
            if snippet.lower() not in [f.lower() for f in found]:
                found.append(snippet)
            if len(found) >= limit:
                return found
    return found


def first_sentence(abstract: str, max_chars: int = 320) -> str:
    """The paper's own opening claim, cut at a sentence boundary."""
    text = " ".join(abstract.split())
    match = re.match(r"(.+?[.!?])\s", text)
    sentence = match.group(1) if match else text
    if len(sentence) > max_chars:
        sentence = sentence[:max_chars].rsplit(" ", 1)[0] + "..."
    return sentence
