# arxiv-arabic-digest

A daily digest, in Arabic, of the new arXiv papers that matter if you work on Arabic NLP or computer vision and you are trying to keep up. It runs itself on a schedule, remembers what it has already shown you, and writes one readable page a day.

- **Source:** the arXiv API, no key, no scraping, standard library only.
- **Filter:** Arabic and Egyptian relevance first, then the mainstream of cs.CL, cs.CV and cs.LG.
- **State:** a JSON file of arXiv ids already reported, so a daily run is a daily delta.
- **Output:** Arabic Markdown and a right-to-left HTML page.
- **Schedule:** GitHub Actions, daily at 05:00 UTC, committing the digest and the state back to the repo.

## The digest it produced today

This is the actual output of `python -m digest run` on 24 December 2026, with the first two entries kept verbatim and the rest trimmed. 257 papers were fetched from arXiv, 233 passed the relevance filter, 12 made the digest.

<div dir="rtl">

عدد الأوراق في هذا الملخص: **12**. قرأنا 257 ورقة من arXiv، مرّت 233 منها من فلتر الصلة، و257 منها لم تظهر في أي ملخص سابق، وهذه أقواها.

> **كيف كُتب هذا الملخص:** النص العربي كله من قوالب ثابتة ومعجم مصطلحات مكتوب باليد، والملخصات مقتبسة بالإنجليزية كما كتبها المؤلفون. لا يوجد نموذج لغوي ولا ترجمة آلية في هذه العملية. التفاصيل في ملف README.

</div>

<div dir="rtl">

### 1. Text-Only Self-Training for Arabic Dialect Speech Synthesis: Where an ASR Verifier Helps and Where It Cannot

**لماذا هنا:** تخص العربية، وتقع في الكلام والصوت.
**كلمات عربية رصدت في الورقة:** arabic، dialect، dialects، egyptian.

**مقتطف من الملخص، بالإنجليزية كما كتبه المؤلفون:**

> Open text-to-speech (TTS) models now accept Arabic dialect tags, but their output is still often hard to understand.

**المؤلفون:** Zeyad Asayed وآخرون  
**التصنيفات:** cs.CL, cs.AI  
**الرابط:** [https://arxiv.org/abs/2612.38800](https://arxiv.org/abs/2612.38800)



### 2. ArEssays: Towards Robust Arabic Handwritten Text Understanding in Educational Settings

**لماذا هنا:** تخص العربية، وتقع في الرؤية الحاسوبية.
**كلمات عربية رصدت في الورقة:** arabic، egypt.

**مقتطف من الملخص، بالإنجليزية كما كتبه المؤلفون:**

> Automated understanding of handwritten Arabic student essays remains challenging due to script complexity and high variability in children's writing.

**المؤلفون:** Hamdy Mubarak وآخرون  
**التصنيفات:** cs.CL, cs.CV  
**الرابط:** [https://arxiv.org/abs/2611.32211](https://arxiv.org/abs/2611.32211)

</div>

The whole run is committed in [`digests/2026-12-24.md`](digests/2026-12-24.md) and the RTL page is [`digests/2026-12-24.html`](digests/2026-12-24.html).

## How the Arabic is actually produced

This matters more than the rest of the README, so it goes here rather than at the bottom.

**There is no language model and no machine translation in this project.** No paid API, no local model, nothing that could paraphrase. What produces the Arabic is:

1. **Keyword rules** (`digest/relevance.py`) detect the topic from the English title and abstract: speech, vision, OCR, NLP, translation, LLMs, diffusion, retrieval, medical, reinforcement learning.
2. **A hand-written glossary** (`digest/arabic.py`, `GLOSSARY`) maps each detected topic to its Arabic phrase.
3. **Fixed sentence templates** drop that phrase into a sentence: "تقع في الكلام والصوت" (it sits in speech and audio), "تخص العربية" (it concerns Arabic).
4. **The abstract is quoted, not summarised.** The paper's own opening sentence is reproduced in English under a label that says so: "مقتطف من الملخص، بالإنجليزية كما كتبه المؤلفون" (an excerpt from the abstract, in English as the authors wrote it).
5. **Numbers are extracted, not generated.** A regex pulls metric-looking strings out of the abstract ("12.3% WER", "84.1 mIoU", "7B parameters") and prints them unchanged. If nothing matches, the line is left out rather than filled with something plausible.

So: the Arabic is scaffolding around the authors' own English. That is a real limitation and the digest says it in its own header on every run. A reader who wants the Arabic prose to be translation has to add a translation step, and that step would need a model, a key, or an offline MT engine, none of which this project has.

Titles stay in English on purpose: machine-translating a technical title with a glossary is how you get a title nobody can search for.

## What it reads

Five queries against the arXiv API, in this order, deduplicated by arXiv id:

| Query | What it is for | Returned today | Added after dedupe |
|---|---|---|---|
| `cat:cs.CL AND all:"Arabic"` | Arabic NLP, the reason the digest exists | 80 | 80 |
| `cat:cs.CV AND (all:"Arabic" OR all:"Egyptian")` | Arabic and Egyptian vision work | 40 | 34 |
| `cat:cs.CL` | mainstream NLP | 60 | 59 |
| `cat:cs.CV` | mainstream vision | 60 | 56 |
| `cat:cs.LG` | mainstream ML | 40 | 28 |

arXiv asks for one request every three seconds, so the fetcher waits three seconds between queries and retries with backoff. A query that fails is reported in the digest's source table and does not stop the run. Papers cross-listed in two categories collapse into one entry.

## Ranking

Each paper gets a transparent score and carries the list of rules that fired, which the digest prints under "لماذا هنا":

| Signal | Points |
|---|---|
| An Arabic term anywhere (arabic, dialect, arabizi, MSA, Quran, code-switching, ...) | +45 |
| Arabic in the title, not just the body | +10 |
| An Egypt term (Egypt, Cairo, Nile) | +12 |
| A recognised topic | up to +18 |
| Novelty wording ("we propose", "state-of-the-art") | up to +6 |
| Published in the last 48 hours | +6 |

A paper with no Arabic and no recognised topic scores zero and is dropped. The digest takes at most six Arabic-relevant papers and fills the rest of twelve slots with the best of the mainstream.

## State, and why a second run is empty

`data/state.json` holds every arXiv id already reported, with the date it was first seen. A run marks everything it fetched, so the next run reports only what is new. Run it twice in one day and the second run prints:

```
257 unique papers from this run
  0 not seen before (state holds 257)
  nothing new since the last run; today's digest is unchanged
```

That last line is a deliberate guard: a quiet day must not overwrite the day's digest with an empty one.

## Run it

```bash
git clone https://github.com/AhmedMarzouk-AI/arxiv-arabic-digest.git
cd arxiv-arabic-digest
python -m digest run            # today's digest, only papers not seen before
python -m digest probe          # check the five queries without writing anything
python -m digest stats          # what the state file holds
python -m pytest -q             # 17 tests, no network
```

No `pip install` is needed for the digest itself; the arXiv client is `urllib` and `xml.etree`. pytest is only for the tests.

Useful flags on `run`: `--max-papers 20`, `--arabic-quota 10`, `--ignore-state` (re-report everything, for a demo), `--dry-run` (write the digest but not the state), `--out dir`, `--state path`.

## Schedule

`.github/workflows/digest.yml` runs at 05:00 UTC (07:00 in Cairo) and on demand, builds the digest, commits `digests/` and `data/state.json` back to the repository, and keeps the Markdown as a build artifact for 30 days. Nothing else is needed: no secret, no key, no billing.

Plain cron works the same way:

```cron
0 5 * * * cd /path/to/arxiv-arabic-digest && python -m digest run >> digest.log 2>&1
```

## What this cannot do

- **It cannot translate.** The Arabic is templates and a glossary; the abstracts are English. Saying anything else would be a lie, and the digest itself says this in its header.
- **Its Arabic keyword list is hand-written, so it misses papers that describe Arabic without the word.** A paper about "semitic morphology" without "Arabic" in it will not score as Arabic-relevant.
- **It ranks, it does not understand.** A paper that mentions Arabic once in a related-work sentence scores the same as one that is about Arabic. The excerpt in each entry is there so a human can tell the difference in two seconds.
- **No full text.** Titles and abstracts only, so nothing here knows what the paper's results section actually says.
- **arXiv's category list is not his field list.** cs.LG in particular is enormous and noisy; the twelve-slot cap does the real work there.

## Layout

```
digest/
  fetch.py      five arXiv queries, polite delay, retries, Atom parsing
  models.py     the Paper type, metric extraction, first-sentence cut
  relevance.py  Arabic/Egypt/topic scoring, quota-based selection
  arabic.py     the glossary, the sentence templates, Markdown and RTL HTML
  state.py      the seen-ids file
  cli.py        run / probe / stats
digests/        one Markdown and one HTML page per day, committed
data/state.json every id already reported
tests/          17 offline tests, including a recorded Atom feed
```

Data: arXiv API. Code and Arabic glossary: mine. MIT licensed.
