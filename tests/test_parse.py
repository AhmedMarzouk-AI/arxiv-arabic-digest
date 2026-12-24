from pathlib import Path

from digest.fetch import build_url, parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "arxiv_cs_cl_arabic.xml"


def test_parses_the_recorded_feed():
    papers = parse_feed(FIXTURE.read_text(encoding="utf-8"))
    assert len(papers) == 3
    first = papers[0]
    assert first.arxiv_id and "v" not in first.arxiv_id
    assert first.version >= 1
    assert first.title and not first.title.endswith(".")
    assert first.url == f"https://arxiv.org/abs/{first.arxiv_id}"
    assert "cs.CL" in first.categories
    assert first.authors


def test_version_suffix_is_split_off_the_id():
    xml = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <id>http://arxiv.org/abs/2412.01234v3</id>
      <published>2026-12-20T00:00:00Z</published><updated>2026-12-21T00:00:00Z</updated>
      <title>A title</title><summary>An abstract.</summary>
      <author><name>A Person</name></author><category term="cs.CL"/>
    </entry></feed>"""
    paper = parse_feed(xml)[0]
    assert paper.arxiv_id == "2412.01234"
    assert paper.version == 3


def test_a_broken_entry_does_not_kill_the_feed():
    xml = """<feed xmlns="http://www.w3.org/2005/Atom">
      <entry><id>http://arxiv.org/abs/1</id><title></title><summary></summary></entry>
      <entry><id>http://arxiv.org/abs/2412.99999v1</id><published>2026-12-20T00:00:00Z</published>
        <updated>2026-12-20T00:00:00Z</updated><title>Kept</title><summary>Body.</summary>
        <author><name>X</name></author><category term="cs.CV"/></entry></feed>"""
    papers = parse_feed(xml)
    assert [p.arxiv_id for p in papers] == ["2412.99999"]


def test_query_url_is_built_with_the_sort_we_want():
    url = build_url('cat:cs.CL AND all:"Arabic"', 80)
    assert "sortBy=submittedDate" in url and "sortOrder=descending" in url
    assert "max_results=80" in url
