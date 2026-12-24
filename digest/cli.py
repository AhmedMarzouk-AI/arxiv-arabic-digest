"""Command line: `python -m digest run` builds today's Arabic digest."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .arabic import render_html, render_markdown
from .fetch import QUERIES, fetch_all
from .models import Paper
from .relevance import rank, select
from .state import State

DEFAULT_STATE = "data/state.json"
DEFAULT_OUT = "digests"


def cmd_run(args: argparse.Namespace) -> int:
    started = datetime.now(timezone.utc)
    print(f"arxiv-arabic-digest {__version__} - {len(QUERIES)} queries against the arXiv API")
    papers, queries = fetch_all(verbose=True)
    print(f"  {len(papers)} unique papers from this run")

    state = State(args.state)
    new_papers = [p for p in papers if state.is_new(p)] if not args.ignore_state else papers
    print(f"  {len(new_papers)} not seen before (state holds {len(state)})")

    kept = rank(new_papers)                       # score > 0: passed the relevance filter
    chosen = select(new_papers, limit=args.max_papers, arabic_quota=args.arabic_quota)
    print(f"  {len(kept)} passed the relevance filter, {len(chosen)} selected for the digest")

    report = {
        "fetched": len(papers),
        "kept": len(kept),
        "new": len(new_papers),
        "queries": queries,
        "generated_at": started.isoformat(timespec="seconds"),
    }

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = started.date().isoformat()
    md_path = out / f"{stem}.md"
    html_path = out / f"{stem}.html"

    # A quiet day must not blank the day's digest. If nothing is new and today's
    # file already has papers in it, leave it alone and say so.
    if not chosen and md_path.exists() and md_path.stat().st_size > 0:
        if not args.dry_run:
            state.mark(papers, started)
            state.save()
        print("  nothing new since the last run; today's digest is unchanged")
        return 0

    md_path.write_text(render_markdown(chosen, report, started), encoding="utf-8")
    html_path.write_text(render_html(chosen, report, started), encoding="utf-8")
    (out / "latest.json").write_text(json.dumps(
        {"report": report, "papers": [p.to_json() for p in chosen]}, indent=2, ensure_ascii=False),
        encoding="utf-8")

    if not args.dry_run:
        state.mark(papers, started)
        state.save()

    print(f"  wrote {md_path} and {html_path}")
    if chosen:
        print(f"  top paper: {chosen[0].arxiv_id} (score {chosen[0].score:.0f}) {chosen[0].title[:70]}")
    if args.strict and not any(q["status"] == "ok" for q in queries):
        print("every arXiv query failed", file=sys.stderr)
        return 2
    return 0


def cmd_probe(args: argparse.Namespace) -> int:
    papers, queries = fetch_all(verbose=False)
    for row in queries:
        print(f"{row['query']:<14} {row['status']:<7} returned {row['returned']:>3} "
              f"({row['elapsed_ms']} ms) {row['note']}")
    print(f"unique papers: {len(papers)}")
    return 0 if any(q["status"] == "ok" for q in queries) else 2


def cmd_stats(args: argparse.Namespace) -> int:
    state = State(args.state)
    print(f"papers remembered: {len(state)}")
    print(f"last run: {state.last_run}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="digest", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="fetch, filter and write today's Arabic digest")
    run.add_argument("--out", default=DEFAULT_OUT)
    run.add_argument("--state", default=DEFAULT_STATE)
    run.add_argument("--max-papers", type=int, default=12)
    run.add_argument("--arabic-quota", type=int, default=6)
    run.add_argument("--ignore-state", action="store_true",
                     help="include papers already reported (for a demo run)")
    run.add_argument("--dry-run", action="store_true", help="write the digest but not the state")
    run.add_argument("--strict", action="store_true", help="exit 2 when every query fails")
    run.set_defaults(func=cmd_run)

    probe = sub.add_parser("probe", help="check each arXiv query")
    probe.set_defaults(func=cmd_probe)

    stats = sub.add_parser("stats", help="show what the state file holds")
    stats.add_argument("--state", default=DEFAULT_STATE)
    stats.set_defaults(func=cmd_stats)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
