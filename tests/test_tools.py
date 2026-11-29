import pytest
from app.tools import parse_pr_url

def test_ok():
    assert parse_pr_url("https://github.com/a/b/pull/12") == ("a", "b", 12)
    assert parse_pr_url("https://github.com/a/b/pull/12/files") == ("a", "b", 12)

@pytest.mark.parametrize("bad", [
    "https://gitlab.com/a/b/pull/1", "https://github.com/a/b/issues/1",
    "https://github.com/a/b/pull/x", "https://evil.com/github.com/a/b/pull/1", ""])
def test_bad(bad):
    with pytest.raises(ValueError): parse_pr_url(bad)