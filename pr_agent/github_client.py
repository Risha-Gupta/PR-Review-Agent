# pr_agent/github_client.py
import os
from github import Github, Auth
from .diffutil import parse_pr_url, commentable_lines
from .config import MAX_DIFF_CHARS

def _gh():
    return Github(auth=Auth.Token(os.environ["GITHUB_TOKEN"]), timeout=20)

def fetch_pr(url: str) -> dict:
    owner, repo, num = parse_pr_url(url)
    r = _gh().get_repo(f"{owner}/{repo}")
    pr = r.get_pull(num)
    parts, valid, files, size = [], {}, {}, 0
    for f in pr.get_files():
        if not f.patch:
            continue
        chunk = f"### FILE: {f.filename}\n{f.patch}\n"
        if size + len(chunk) > MAX_DIFF_CHARS:
            parts.append("### [diff truncated: size limit reached]\n"); break
        size += len(chunk); parts.append(chunk)
        valid[f.filename] = commentable_lines(f.patch)
        if f.filename.endswith(".py") and f.status != "removed":
            files[f.filename] = r.get_contents(f.filename, ref=pr.head.sha).decoded_content.decode("utf-8", "replace")
    return {"diff": "\n".join(parts), "head_sha": pr.head.sha, "valid_lines": valid, "py_files": files}

MARKER = "<!-- pr-agent:{tid} -->"

def post_review(url: str, thread_id: str, body: str, comments: list, head_sha: str) -> str:
    owner, repo, num = parse_pr_url(url)
    pr = _gh().get_repo(f"{owner}/{repo}").get_pull(num)
    marker = MARKER.format(tid=thread_id)
    for rv in pr.get_reviews():                       # idempotency at the source
        if rv.body and marker in rv.body:
            return str(rv.id)
    rv = pr.create_review(
        commit=r_commit(pr, head_sha), body=f"{body}\n\n{marker}", event="COMMENT",
        comments=[{"path": c["path"], "line": c["line"], "side": "RIGHT", "body": c["body"]} for c in comments],
    )
    return str(rv.id)

def r_commit(pr, sha):
    return pr.base.repo.get_commit(sha)