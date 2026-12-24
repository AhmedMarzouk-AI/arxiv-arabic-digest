from datetime import datetime, timezone

from digest.models import Paper
from digest.relevance import evaluate, rank, select


def paper(title, abstract, cats=("cs.CL",), hours_old=10):
    return Paper(
        arxiv_id=title[:12].replace(" ", "_"), version=1, title=title, abstract=abstract,
        published=datetime.now(timezone.utc).replace(microsecond=0),
        updated=datetime.now(timezone.utc), categories=list(cats), authors=["A"],
        url="https://arxiv.org/abs/x",
    )


def test_arabic_paper_outranks_a_generic_one():
    arabic = paper("Arabic Dialect Speech Synthesis",
                   "We build a text-to-speech system for Egyptian Arabic dialects.")
    generic = paper("A Transformer for Image Classification",
                    "We propose a vision model for image classification.")
    evaluate(arabic)
    evaluate(generic)
    assert arabic.score > generic.score
    assert arabic.arabic_relevant and not generic.arabic_relevant


def test_egypt_mention_adds_weight_and_is_named():
    with_egypt = paper("Cairo Traffic Dataset", "A vision dataset collected in Cairo, Egypt.")
    without = paper("Traffic Dataset", "A vision dataset collected in a European city.")
    evaluate(with_egypt)
    evaluate(without)
    assert with_egypt.score > without.score
    assert any("مصر" in reason for reason in with_egypt.reasons)


def test_a_paper_with_no_arabic_and_no_topic_scores_zero():
    verdict = evaluate(paper("Notes on Academic Hiring", "An essay about departmental budgets."))
    assert verdict.score == 0.0


def test_select_respects_the_arabic_quota_and_the_total_cap():
    arabic = [paper(f"Arabic paper {i}", "Arabic dialect handling.") for i in range(10)]
    others = [paper(f"Vision paper {i}", "Image segmentation with a new encoder.", ("cs.CV",))
              for i in range(10)]
    chosen = select(arabic + others, limit=8, arabic_quota=3)
    assert len(chosen) == 8
    assert sum(1 for p in chosen if p.arabic_relevant) == 3


def test_rank_drops_zero_score_papers():
    good = paper("Arabic OCR", "Handwritten Arabic text recognition.")
    bad = paper("Office hours", "A note about office hours.")
    assert [p.title for p in rank([good, bad])] == ["Arabic OCR"]
