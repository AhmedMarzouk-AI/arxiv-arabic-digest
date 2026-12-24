"""The Arabic layer: a hand-written glossary and the sentence templates.

There is no machine translation and no language model anywhere in this file.
What it does is:

  1. detect a topic from the English abstract with keyword rules (relevance.py);
  2. look the topic up in GLOSSARY, which is written by hand, and drop the
     Arabic phrase into a fixed sentence template;
  3. quote the authors' own opening sentence in English, labelled as a quote;
  4. print any metric it could extract from the abstract, as-is.

So the Arabic in the digest is a template with a glossary slot, and the only
free text is the authors' English. README explains this in the same words.
"""

from __future__ import annotations

from datetime import datetime

from .models import Paper, extract_metrics, first_sentence

GLOSSARY = {
    "الكلام والصوت": "الكلام والصوت",
    "الرؤية الحاسوبية": "الرؤية الحاسوبية",
    "التعرف على النصوص": "التعرف على النصوص",
    "معالجة اللغة الطبيعية": "معالجة اللغة الطبيعية",
    "الترجمة الآلية": "الترجمة الآلية",
    "النماذج اللغوية الكبيرة": "النماذج اللغوية الكبيرة",
    "التوليد بالانتشار": "التوليد بالانتشار",
    "الاسترجاع": "الاسترجاع",
    "التطبيقات الطبية": "التطبيقات الطبية",
    "التعلم المعزز": "التعلم المعزز",
}

SECTION_TITLES = {
    "arabic": "أوراق تخص العربية",
    "vision": "الرؤية الحاسوبية",
    "nlp": "اللغة الطبيعية",
    "ml": "التعلم الآلي",
    "other": "مواضيع أخرى",
}

WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def arabic_date(when: datetime) -> str:
    return f"{WEEKDAYS_AR[when.weekday()]} {when.day} {MONTHS_AR[when.month - 1]} {when.year}"


def section_for(paper: Paper) -> str:
    if paper.arabic_relevant:
        return "arabic"
    cats = " ".join(paper.categories)
    if "cs.CV" in cats:
        return "vision"
    if "cs.CL" in cats:
        return "nlp"
    if "cs.LG" in cats:
        return "ml"
    return "other"


def topic_phrase(paper: Paper) -> str:
    """The Arabic half of the 'why this paper' line, built from the glossary."""
    topics = [r.split("موضوع: ")[-1] for r in paper.reasons if r.startswith("موضوع: ")]
    if not topics:
        return "موضوع عام في التعلم الآلي"
    first = topics[0].split(",")[0].strip()
    phrase = GLOSSARY.get(first, first)
    if paper.arabic_relevant:
        return f"تخص العربية، وتقع في {phrase}"
    return f"تقع في {phrase}"


def why_arabic(paper: Paper) -> str:
    bits = [r for r in paper.reasons if r.startswith("عربية") or r.startswith("مصر")]
    if not bits:
        return ""
    terms = []
    for bit in bits:
        terms.extend(t.strip() for t in bit.split(": ", 1)[1].split(",") if t.strip())
    return "، ".join(terms)


def entry_markdown(index: int, paper: Paper) -> list[str]:
    lines = [f'<div dir="rtl">', "",
             f"### {index}. {paper.title}", "",
             f"**لماذا هنا:** {topic_phrase(paper)}."]
    arabic = why_arabic(paper)
    if arabic:
        lines.append(f"**كلمات عربية رصدت في الورقة:** {arabic}.")
    lines += ["", "**مقتطف من الملخص، بالإنجليزية كما كتبه المؤلفون:**", "",
              f"> {first_sentence(paper.abstract)}", ""]
    metrics = extract_metrics(paper.abstract)
    if metrics:
        lines.append(f"**أرقام وردت في الملخص:** {' · '.join(metrics)}")
    authors = paper.authors[0] + (" وآخرون" if len(paper.authors) > 1 else "") if paper.authors else "غير معروف"
    lines += [f"**المؤلفون:** {authors}  ",
              f"**التصنيفات:** {', '.join(paper.categories[:4])}  ",
              f"**الرابط:** [{paper.url}]({paper.url})", "", "</div>", ""]
    return lines


def render_markdown(papers: list[Paper], report: dict, generated_at: datetime) -> str:
    lines = ['<div dir="rtl">', "",
             f"# ملخص أبحاث arXiv — {arabic_date(generated_at)}", "",
             f"عدد الأوراق في هذا الملخص: **{len(papers)}**. "
             f"قرأنا {report['fetched']} ورقة من arXiv، مرّت {report['kept']} منها من فلتر الصلة، "
             f"و{report['new']} منها لم تظهر في أي ملخص سابق، وهذه أقواها.", "",
             "> **كيف كُتب هذا الملخص:** النص العربي كله من قوالب ثابتة ومعجم مصطلحات مكتوب باليد، "
             "والملخصات مقتبسة بالإنجليزية كما كتبها المؤلفون. لا يوجد نموذج لغوي ولا ترجمة آلية في هذه العملية. "
             "التفاصيل في ملف README.", "",
             "</div>", ""]

    for key in ("arabic", "vision", "nlp", "ml", "other"):
        bucket = [p for p in papers if section_for(p) == key]
        if not bucket:
            continue
        lines += [f'<div dir="rtl">', "", f"## {SECTION_TITLES[key]} ({len(bucket)})", "", "</div>", ""]
        for i, paper in enumerate(bucket, start=1):
            lines += entry_markdown(i, paper)

    lines += ['<div dir="rtl">', "",
              "## حالة المصادر", "",
              "| الاستعلام | الحالة | عاد | جديد |",
              "|---|---|---|---|"]
    for row in report["queries"]:
        lines.append(f"| {row['query']} | {row['status']} | {row['returned']} | {row['new_to_this_run']} |")
    lines += ["", "</div>", ""]
    return "\n".join(lines)


def render_html(papers: list[Paper], report: dict, generated_at: datetime) -> str:
    import html as h

    blocks = []
    for key in ("arabic", "vision", "nlp", "ml", "other"):
        bucket = [p for p in papers if section_for(p) == key]
        if not bucket:
            continue
        blocks.append(f"<h2>{h.escape(SECTION_TITLES[key])} <span class=count>{len(bucket)}</span></h2>")
        for paper in bucket:
            metrics = extract_metrics(paper.abstract)
            metric_html = (f"<p class=metrics><b>أرقام وردت في الملخص:</b> "
                           f"{h.escape(' · '.join(metrics))}</p>") if metrics else ""
            blocks.append(f"""<article>
  <h3>{h.escape(paper.title)}</h3>
  <p class=why><b>لماذا هنا:</b> {h.escape(topic_phrase(paper))}.</p>
  <blockquote>{h.escape(first_sentence(paper.abstract))}</blockquote>
  {metric_html}
  <p class=meta>{h.escape(paper.authors[0] if paper.authors else 'غير معروف')}
     · {h.escape(', '.join(paper.categories[:4]))}
     · <a href="{h.escape(paper.url)}">arXiv</a></p>
</article>""")

    rows = "".join(f"<tr><td>{h.escape(r['query'])}</td><td>{r['status']}</td>"
                   f"<td>{r['returned']}</td><td>{r['new_to_this_run']}</td></tr>"
                   for r in report["queries"])

    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ملخص أبحاث arXiv — {h.escape(arabic_date(generated_at))}</title>
<style>
body {{ font:17px/1.75 "Segoe UI", Tahoma, "Noto Naskh Arabic", sans-serif; color:#1b1f24;
        background:#fff; margin:0; padding:32px 20px 64px; }}
main {{ max-width:820px; margin:0 auto; }}
h1 {{ font-size:26px; margin:0 0 8px; }}
.lede {{ color:#5b6470; margin:0 0 24px; }}
h2 {{ font-size:19px; margin:36px 0 14px; border-bottom:1px solid #e3e6ea; padding-bottom:8px; }}
.count {{ color:#5b6470; font-weight:400; }}
article {{ border:1px solid #e3e6ea; border-radius:10px; padding:16px 18px; margin:0 0 14px; }}
h3 {{ font-size:16px; margin:0 0 8px; direction:ltr; text-align:right; }}
.why {{ margin:0 0 8px; }}
blockquote {{ margin:0 0 10px; padding:10px 14px; background:#f6f8fa; border-right:3px solid #0b5fff;
              direction:ltr; text-align:left; font-size:15px; }}
.metrics {{ margin:0 0 8px; color:#0b5fff; }}
.meta {{ margin:0; color:#5b6470; font-size:13px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ padding:6px 8px; border-bottom:1px solid #e3e6ea; text-align:right; }}
footer {{ margin-top:32px; color:#5b6470; font-size:13px; }}
</style></head>
<body><main>
<h1>ملخص أبحاث arXiv — {h.escape(arabic_date(generated_at))}</h1>
<p class="lede">{len(papers)} ورقة في الملخص، من {report['fetched']} ورقة قرأناها؛
{report['kept']} مرّت من فلتر الصلة و{report['new']} منها جديدة.</p>
{''.join(blocks)}
<h2>حالة المصادر</h2>
<table><thead><tr><th>الاستعلام</th><th>الحالة</th><th>عاد</th><th>جديد</th></tr></thead>
<tbody>{rows}</tbody></table>
<footer>النص العربي من قوالب ثابتة ومعجم مكتوب باليد؛ الملخصات مقتبسة بالإنجليزية كما كتبها المؤلفون.
لا نموذج لغوي ولا ترجمة آلية.</footer>
</main></body></html>
"""
