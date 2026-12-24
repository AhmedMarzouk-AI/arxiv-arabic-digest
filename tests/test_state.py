import json

from digest.models import Paper
from digest.state import State


def paper(ident):
    return Paper(arxiv_id=ident, version=1, title="T", abstract="A",
                 published=__import__("datetime").datetime.now(),
                 updated=__import__("datetime").datetime.now(),
                 categories=["cs.CL"], authors=["X"], url="u")


def test_second_run_reports_nothing_new(tmp_path):
    path = tmp_path / "state.json"
    state = State(path)
    first = [paper("2412.00001"), paper("2412.00002")]
    assert all(state.is_new(p) for p in first)
    state.mark(first)
    state.save()

    reloaded = State(path)
    assert not reloaded.is_new(paper("2412.00001"))
    assert reloaded.is_new(paper("2412.00003"))
    assert len(reloaded) == 2


def test_state_file_is_readable_json_with_a_count(tmp_path):
    path = tmp_path / "state.json"
    state = State(path)
    state.mark([paper("2412.00009")])
    state.save()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["count"] == 1
    assert "2412.00009" in payload["seen"]
