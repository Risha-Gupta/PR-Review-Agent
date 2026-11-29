import sys, json
from app.tools import parse_pr_url, get_pr_diff, run_linter
from app.llm import draft_review

owner, repo, n = parse_pr_url(sys.argv[1])
files = get_pr_diff(owner, repo, n)
lint = run_linter(files)
res = draft_review(files, lint)
print(res["draft"].model_dump_json(indent=2))
print("raw:", res["raw_count"], "kept:", len(res["draft"].findings))
print("dropped:", json.dumps(res["dropped"], indent=2))
print("skipped:", res["skipped_files"])