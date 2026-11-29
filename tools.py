# app/tools.py
import json, re, subprocess, tempfile
from pathlib import Path
from github import Github, Auth
from app import config

PR_RE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)/?(?:[/?#].*)?$")

def parse_pr_url(url: str) -> tuple[str, str, int]:
    m = PR_RE.match(url.strip())
    if not m:
        raise ValueError(f"Not a GitHub PR URL: {url!r}")
    return m.group(1), m.group(2), int(m.group(3))

def _gh() -> Github:
    if not config.GITHUB_TOKEN:
        raise RuntimeError("GITHUB_TOKEN missing")
    return Github(auth=Auth.Token(config.GITHUB_TOKEN))

def _skip_reason(f) -> str | None:
    name = f.filename
    base = name.rsplit("/", 1)[-1]
    if base in config.SKIP_NAMES or base.endswith(".lock"):
        return "lock"
    if any(name.endswith(e) for e in config.SKIP_EXTS):
        return "binary/asset"
    if any(mk in name for mk in config.SKIP_MARKERS):
        return "generated"
    if f.patch is None:
        return "no patch (binary or too large)"
    return None

def get_pr_diff(owner: str, repo: str, n: int) -> dict:
    r = _gh().get_repo(f"{owner}/{repo}")
    pr = r.get_pull(n)
    files, skipped, total = [], [], 0
    for i, f in enumerate(pr.get_files()):
        if i >= config.MAX_FILES:
            skipped.append({"file": f.filename, "reason": "max_files exceeded"})
            continue
        why = _skip_reason(f)
        if why:
            skipped.append({"file": f.filename, "reason": why})
            continue
        patch, truncated = f.patch, False
        if len(patch) > config.MAX_PATCH_CHARS:
            patch, truncated = patch[:config.MAX_PATCH_CHARS], True
        if total + len(patch) > config.MAX_TOTAL_CHARS:
            skipped.append({"file": f.filename, "reason": "total budget exceeded"})
            continue
        total += len(patch)
        files.append({"filename": f.filename, "status": f.status,
                      "patch": patch, "truncated": truncated})
    return {"title": pr.title, "head_sha": pr.head.sha, "base": pr.base.ref,
            "files": files, "skipped": skipped}

def run_linter(owner: str, repo: str, head_sha: str, files: list[dict]) -> list[dict]:
    r = _gh().get_repo(f"{owner}/{repo}")
    py = [f["filename"] for f in files if f["filename"].endswith(".py") and f["status"] != "removed"]
    if not py:
        return []
    findings = []
    with tempfile.TemporaryDirectory() as tmp:
        for path in py:
            try:
                content = r.get_contents(path, ref=head_sha).decoded_content
            except Exception as e:
                findings.append({"file": path, "error": f"fetch failed: {e}"})
                continue
            dest = Path(tmp) / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        proc = subprocess.run(
            ["ruff", "check", "--output-format", "json", "--no-cache", "."],
            cwd=tmp, capture_output=True, text=True, timeout=60)
        if proc.returncode not in (0, 1):   # 1 = findings exist
            raise RuntimeError(f"ruff failed: {proc.stderr}")
        for d in json.loads(proc.stdout or "[]"):
            findings.append({
                "file": str(Path(d["filename"]).relative_to(Path(tmp).resolve()))
                        if Path(d["filename"]).is_absolute() else d["filename"],
                "line": d["location"]["row"], "code": d["code"], "message": d["message"]})
    return findings

def post_review(owner, repo, n, body, comments, commit_sha):
    """comments: [{'path','line','side':'RIGHT','body'}]. NOT called in Phase 1."""
    pr = _gh().get_repo(f"{owner}/{repo}").get_pull(n)
    commit = _gh().get_repo(f"{owner}/{repo}").get_commit(commit_sha)
    return pr.create_review(commit=commit, body=body, event="COMMENT", comments=comments)