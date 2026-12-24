from datetime import datetime, timezone

from digest.arabic import arabic_date, render_html, render_markdown, section_for
from digest.models import Paper, extract_metrics, first_sentence
from digest.relevance import evaluate

NOW = datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc)


def make(title="Arabic Speech Recognition for Dialects", cats=("cs.CL",)):
    return Paper(arxiv_id="2412.00001", version=1, title=title,
                 abstract=("We present a speech recognition system for Arabic dialects. "
                           "It reaches 12.3% WER, 4.1 points better than the baseline."),
                 published=NOW, updated=NOW, categories=list(cats), authors=["A B", "C D"],
                 url="https://arxiv.org/abs/2412.00001")


def report():
    return {"fetched": 10, "kept": 4, "new": 4, "generated_at": NOW.isoformat(),
            "queries": [{"query": "arabic-nlp", "status": "ok", "returned": 10,
                         "new_to_this_run": 10}]}


def test_markdown_is_right_to_left_and_says_how_it_was_written():
    paper = make()
    evaluate(paper)
    text = render_markdown([paper], report(), NOW)
    assert 'dir="rtl"' in text
    assert "لا يوجد نموذج لغوي" in text
    assert "أوراق تخص العربية" in text
    assert paper.url in text


def test_html_is_a_standalone_rtl_page():
    paper = make()
    evaluate(paper)
    page = render_html([paper], report(), NOW)
    assert page.startswith("<!doctype html>")
    assert 'dir="rtl"' in page
    assert 'lang="ar"' in page
    assert "12.3% WER" in page


def test_arabic_date_is_arabic():
    assert arabic_date(NOW) == "الخميس 24 ديسمبر 2026"


def test_sections_follow_the_categories():
    assert section_for(make()) == "nlp"
    assert section_for(make(cats=("cs.CV",))) == "vision"
    arabic = make()
    arabic.arabic_relevant = True
    assert section_for(arabic) == "arabic"


def test_metrics_are_quoted_from_the_abstract_not_invented():
    metrics = extract_metrics("It reaches 12.3% WER and 84.1 mIoU on the test split.")
    assert any("WER" in m for m in metrics)
    assert all(any(ch.isdigit() for ch in m) for m in metrics)


def test_first_sentence_stops_at_a_sentence_boundary():
    assert first_sentence("One claim. Another sentence here.") == "One claim."
