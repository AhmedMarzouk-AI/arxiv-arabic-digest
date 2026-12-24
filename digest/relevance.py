"""Which of today's papers belong in an Arabic-reading CV/NLP person's digest.

Two separate questions, scored separately and then added:

  * does it touch Arabic (or Egypt) - the reason this digest exists;
  * does it sit in the mainstream of computer vision, NLP or ML - the reason
    to keep reading after graduation.

The scores are transparent on purpose: every paper carries the list of rules
that fired, and the digest prints them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Paper

ARABIC_TERMS = [
    "arabic", "arab", "arabizi", "arabiyya", "modern standard arabic", "msa",
    "dialect", "dialects", "gulf arabic", "egyptian arabic", "levantine",
    "maghrebi", "code-switch", "code switching", "quran", "qur'an", "islamic",
    "semitic", "right-to-left", "rtl script",
]
EGYPT_TERMS = ["egypt", "egyptian", "cairo", "nile"]

TOPIC_TERMS = {
    "الكلام والصوت": ["speech", "asr", "tts", "audio", "voice", "phoneme"],
    "الرؤية الحاسوبية": ["vision", "image", "detection", "segmentation", "video",
                        "3d", "point cloud", "depth", "camera"],
    "التعرف على النصوص": ["ocr", "handwriting", "document", "scene text", "hocr"],
    "معالجة اللغة الطبيعية": ["language model", "nlp", "text classification", "summariz",
                             "question answering", "parsing", "tokeniz"],
    "الترجمة الآلية": ["translation", "mt ", "bilingual", "multilingual"],
    "النماذج اللغوية الكبيرة": ["llm", "large language model", "instruction", "prompt",
                                "reasoning", "agent"],
    "التوليد بالانتشار": ["diffusion", "generative", "gan", "synthesis"],
    "الاسترجاع": ["retrieval", "rag", "search", "embedding"],
    "التطبيقات الطبية": ["medical", "clinical", "health", "radiology"],
    "التعلم المعزز": ["reinforcement learning", "rlhf", "policy optimization"],
}

NOVELTY_TERMS = ["we propose", "we introduce", "we present", "state-of-the-art",
                 "outperforms", "first", "novel", "benchmark"]


@dataclass
class Verdict:
    score: float
    arabic_relevant: bool
    topics: list[str]
    reasons: list[str]


def _hits(text: str, terms: list[str]) -> list[str]:
    found = []
    for term in terms:
        pattern = r"(?<![a-z0-9])" + re.escape(term.strip()) + r"(?![a-z0-9])"
        if re.search(pattern, text):
            found.append(term.strip())
    return found


def evaluate(paper: Paper, now_hours: float | None = None) -> Verdict:
    text = paper.text
    title_text = paper.title.lower()

    arabic = _hits(text, ARABIC_TERMS)
    egypt = _hits(text, EGYPT_TERMS)
    topics = [label for label, terms in TOPIC_TERMS.items() if _hits(text, terms)]
    novelty = _hits(text, NOVELTY_TERMS)

    score = 0.0
    reasons: list[str] = []

    if arabic:
        score += 45
        reasons.append("عربية: " + ", ".join(arabic[:3]))
    if egypt:
        score += 12
        reasons.append("مصر: " + ", ".join(egypt[:2]))
    if arabic and _hits(title_text, ARABIC_TERMS):
        score += 10                          # Arabic in the title, not just the body
        reasons.append("العربية في العنوان")
    if topics:
        score += min(18, 6 * len(topics))
        reasons.append("موضوع: " + ", ".join(topics[:2]))
    if novelty:
        score += min(6, 2 * len(novelty))
        reasons.append("ادعاء جديد: " + ", ".join(novelty[:2]))

    age = now_hours if now_hours is not None else paper.age_hours
    if age <= 48:
        score += 6
        reasons.append("حديثة (أقل من 48 ساعة)")
    elif age <= 168:
        score += 3

    # A paper with no Arabic and no recognisable topic is not worth a slot.
    if not arabic and not topics:
        score = 0.0

    verdict = Verdict(score=score, arabic_relevant=bool(arabic), topics=topics, reasons=reasons)
    # The verdict is written back onto the paper so the renderer, the state file
    # and the JSON all read the same numbers without recomputing them.
    paper.score = verdict.score
    paper.reasons = verdict.reasons
    paper.arabic_relevant = verdict.arabic_relevant
    return verdict


def rank(papers: list[Paper]) -> list[Paper]:
    for paper in papers:
        evaluate(paper)
    kept = [p for p in papers if p.score > 0]
    return sorted(kept, key=lambda p: (-p.score, -p.published.timestamp()))


def select(papers: list[Paper], limit: int = 12, arabic_quota: int = 6) -> list[Paper]:
    """Cap the digest: Arabic-relevant papers first, then the best of the rest."""
    ranked = rank(papers)
    arabic = [p for p in ranked if p.arabic_relevant][:arabic_quota]
    others = [p for p in ranked if not p.arabic_relevant][: max(0, limit - len(arabic))]
    chosen = arabic + others
    chosen.sort(key=lambda p: (-p.score, -p.published.timestamp()))
    return chosen[:limit]
