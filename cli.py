# cli.py (repo root)
import sys, json
from app.tools import parse_pr_url, get_pr_diff, run_linter

def main(url):
    owner, repo, n = parse_pr_url(url)
    print(f"PR: {owner}/{repo}#{n}")
    d = get_pr_diff(owner, repo, n)
    print(f"Title: {d['title']} | head: {d['head_sha'][:8]}")
    print(f"Files kept: {len(d['files'])}, skipped: {len(d['skipped'])}")
    for s in d["skipped"]: print("  SKIP", s["file"], "->", s["reason"])
    for f in d["files"]:
        print(f"  {f['status']:9} {f['filename']} ({len(f['patch'])} chars{', TRUNC' if f['truncated'] else ''})")
    lint = run_linter(owner, repo, d["head_sha"], d["files"])
    print(f"Lint findings: {len(lint)}")
    print(json.dumps(lint[:10], indent=2))

if __name__ == "__main__":
    main(sys.argv[1])