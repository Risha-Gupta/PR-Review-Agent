# pr_agent/diffutil.py
import re

PR_RE = re.compile(r"^https?://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)/?$")

def parse_pr_url(url: str):
    m = PR_RE.match(url.strip())
    if not m:
        raise ValueError(f"Not a valid GitHub PR URL: {url}")
    return m.group(1), m.group(2), int(m.group(3))

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

def commentable_lines(patch: str) -> list[int]:
    """New-file line numbers (added + context lines) visible in a unified-diff patch."""
    out, cur = [], None
    for line in patch.splitlines():
        m = HUNK_RE.match(line)
        if m:
            cur = int(m.group(1)); continue
        if cur is None or line.startswith("\\"):
            continue
        if line.startswith("-"):
            continue
        out.append(cur); cur += 1
    return out

def check_draft(draft, valid_lines: dict) -> list[str]:
    """Return a list of problems; empty means OK."""
    if not isinstance(draft, dict) or not draft.get("summary"):
        return ["Draft must be a JSON object with a non-empty 'summary'."]
    problems = []
    for i, c in enumerate(draft.get("comments", [])):
        path, line = c.get("path"), c.get("line")
        if path not in valid_lines:
            problems.append(f"comment {i}: file '{path}' is not in the diff")
        elif line not in valid_lines[path]:
            problems.append(f"comment {i}: line {line} of {path} is not in the diff")
        elif not c.get("body"):
            problems.append(f"comment {i}: empty body")
    return problems

def sanitize(draft: dict, valid_lines: dict) -> dict:
    ok = [c for c in draft.get("comments", [])
          if c.get("path") in valid_lines and c.get("line") in valid_lines[c["path"]] and c.get("body")]
    return {**draft, "comments": ok}