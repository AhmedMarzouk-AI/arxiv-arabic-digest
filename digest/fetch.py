"""Fetch new papers from the arXiv API.

arXiv asks for one request every three seconds and returns Atom XML. There is
no key and no cost, and the whole client is the standard library.
"""

from __future__ import annotations

import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from .models import Paper

API = "https://export.arxiv.org/api/query"
ATOM = {"a": "http://www.w3.org/2005/Atom"}
OPENSEARCH = "{http://a9.com/-/spec/opensearch/1.1/}totalResults"
USER_AGENT = "arxiv-arabic-digest/1.0 (personal research digest; contact via GitHub)"

# (label, query, how many to ask for). The Arabic queries come first because
# they are the ones this digest exists for.
QUERIES = [
    ("arabic-nlp", 'cat:cs.CL AND all:"Arabic"', 80),
    ("arabic-vision", 'cat:cs.CV AND (all:"Arabic" OR all:"Egyptian")', 40),
    ("nlp", "cat:cs.CL", 60),
    ("vision", "cat:cs.CV", 60),
    ("ml", "cat:cs.LG", 40),
]

POLITE_DELAY_S = 3.0


def _get(url: str, timeout: int = 45, attempts: int = 3) -> str:
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read().decode("utf-8", errors="replace")
        except Exception as exc:                     # noqa: BLE001 - retried, then reported
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"arXiv request failed after {attempts} attempts: {last}")


def build_url(query: str, max_results: int, sort: str = "submittedDate") -> str:
    params = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": sort,
        "sortOrder": "descending",
    }
    return f"{API}?{urllib.parse.urlencode(params)}"


def parse_feed(xml_text: str) -> list[Paper]:
    """Atom XML to Papers. Malformed entries are skipped, not fatal."""
    root = ET.fromstring(xml_text)
    papers: list[Paper] = []
    for entry in root.findall("a:entry", ATOM):
        try:
            raw_id = (entry.findtext("a:id", default="", namespaces=ATOM) or "").strip()
            if "/abs/" not in raw_id:
                continue
            ident = raw_id.split("/abs/")[-1]
            version = 1
            if "v" in ident:
                base, _, suffix = ident.rpartition("v")
                if suffix.isdigit():
                    ident, version = base, int(suffix)
            title = " ".join((entry.findtext("a:title", default="", namespaces=ATOM) or "").split())
            abstract = " ".join((entry.findtext("a:summary", default="", namespaces=ATOM) or "").split())
            if not title or not abstract:
                continue
            papers.append(Paper(
                arxiv_id=ident,
                version=version,
                title=title,
                abstract=abstract,
                published=_parse_dt(entry.findtext("a:published", default="", namespaces=ATOM)),
                updated=_parse_dt(entry.findtext("a:updated", default="", namespaces=ATOM)),
                categories=[c.get("term", "") for c in entry.findall("a:category", ATOM)],
                authors=[a.findtext("a:name", default="", namespaces=ATOM)
                         for a in entry.findall("a:author", ATOM)],
                url=f"https://arxiv.org/abs/{ident}",
            ))
        except Exception:                            # noqa: BLE001 - one bad entry, not the run
            continue
    return papers


def _parse_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def fetch_all(queries=QUERIES, delay: float = POLITE_DELAY_S, verbose: bool = True) -> tuple[list[Paper], list[dict]]:
    """Run every query, deduplicate by arXiv id, and report what each one did."""
    collected: dict[str, Paper] = {}
    report: list[dict] = []
    for index, (label, query, count) in enumerate(queries):
        if index:
            time.sleep(delay)                        # arXiv's stated rate limit
        url = build_url(query, count)
        started = time.time()
        try:
            xml_text = _get(url)
            papers = parse_feed(xml_text)
            status = "ok"
            note = ""
        except Exception as exc:                     # noqa: BLE001 - a dead query is not a dead run
            papers, status, note = [], "failed", str(exc)[:160]
        added = 0
        for paper in papers:
            if paper.arxiv_id not in collected:
                collected[paper.arxiv_id] = paper
                added += 1
        report.append({
            "query": label, "status": status, "returned": len(papers),
            "new_to_this_run": added, "note": note,
            "elapsed_ms": int((time.time() - started) * 1000),
        })
        if verbose:
            print(f"  {label:<14} {status:<6} returned {len(papers):>3}, added {added:>3}  {note}")
    return list(collected.values()), report
