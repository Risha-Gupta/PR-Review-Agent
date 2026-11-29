# tests/test_units.py
import pytest
from pr_agent.diffutil import parse_pr_url, commentable_lines, check_draft, sanitize
from pr_agent import nodes
from pr_agent.config import MAX_ATTEMPTS
from langgraph.graph import END

PATCH = "@@ -1,2 +10,3 @@\n ctx\n-old\n+new1\n+new2\n"

def test_parse_url():
    assert parse_pr_url("https://github.com/a/b/pull/7") == ("a", "b", 7)
    for bad in ["https://github.com/a/b/issues/7", "foo", ""]:
        with pytest.raises(ValueError): parse_pr_url(bad)

def test_commentable_lines():
    assert commentable_lines(PATCH) == [10, 11, 12]

def test_check_draft():
    v = {"a.py": [10, 11]}
    assert check_draft({"summary": "s", "comments": [{"path": "a.py", "line": 10, "body": "x"}]}, v) == []
    assert check_draft({"summary": "s", "comments": [{"path": "a.py", "line": 99, "body": "x"}]}, v)
    assert check_draft(None, v)
    d = sanitize({"summary": "s", "comments": [{"path": "a.py", "line": 99, "body": "x"}]}, v)
    assert d["comments"] == []

def test_router():
    assert nodes.route_validate({"feedback": ["bad"], "attempts": 1}) == "draft_review"
    assert nodes.route_validate({"feedback": ["bad"], "attempts": MAX_ATTEMPTS}) == "human_approval"
    assert nodes.route_validate({"feedback": [], "attempts": 1}) == "human_approval"
    assert nodes.route_validate({"error": "x", "feedback": [], "attempts": 1}) == END

def test_idempotent_post(monkeypatch, tmp_path):
    from pr_agent import store
    import pr_agent.config as cfg
    cfg.DB_PATH = str(tmp_path / "x.db"); store.DB_PATH = cfg.DB_PATH
    c = store.conn(); calls = []
    monkeypatch.setattr(nodes.gh, "post_review", lambda *a: calls.append(1) or "r1")
    node = nodes.make_post_comment(c)
    st = {"thread_id": "t", "pr_url": "u", "head_sha": "s", "posted": False,
          "decision": {"action": "approve"}, "draft": {"summary": "s", "comments": []}}
    node(st); node(st)
    assert len(calls) == 1