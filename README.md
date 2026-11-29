# PR Review Agent

I built this to take some of the grind out of reviewing pull requests. Give it a GitHub PR link and it reads the diff, runs a linter, and drafts review comments with an LLM. Then it stops and waits for me. Nothing reaches the PR until I approve it.

## How it works

```mermaid
graph TD
    START --> fetch_pr --> analyze_diff --> run_checks --> draft_review --> validate
    validate -- "bad draft and attempts < MAX" --> draft_review
    validate -- "ok, or attempts at cap" --> human_approval
    human_approval -- "approve / edit" --> post_comment --> END
    human_approval -- reject --> END
    fetch_pr -. error .-> END
    analyze_diff -. error .-> END
    draft_review -. error .-> END
```

The agent is a LangGraph workflow. It pulls the PR, lints the changed Python files, and asks the model for a structured draft. A validation step then checks that every comment points at a line that is really in the diff. If the draft is bad, the model gets the problems back and tries again, up to a fixed limit, so it can never loop forever.

After that the graph pauses at an `interrupt()` and saves its state to SQLite. I can approve, edit or reject through the API, even after a server restart. Only an approve or an edit leads to the posting step.

## Getting started

```bash
git clone [https://github.com/Risha-Gupta/PR-Review-Agent.git](https://github.com/Risha-Gupta/PR-Review-Agent.git)
cd PR-Review-Agent
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
uvicorn pr_agent.api:app --port 8000
```

Fill in `.env` before you start the server:

| Variable | What it's for |
|---|---|
| `GITHUB_TOKEN` | A fine-grained token with Contents (read) and Pull requests (read and write) |
| `OPENAI_API_KEY` | Your LLM key. You can use another provider by editing `pr_agent/llm.py` |
| `API_KEY` | The secret you send in the `X-API-Key` header |
| `DB_PATH` | Where the SQLite file lives (default `agent.db`) |
| `MODEL` | Which model to use |

## Using it

The easiest way is the Swagger page at `http://localhost:8000/docs`, which works as the approval screen. You can also use curl:

```bash
# start a review
curl -X POST localhost:8000/reviews -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"pr_url": "[https://github.com/OWNER/REPO/pull/1](https://github.com/OWNER/REPO/pull/1)"}'

# look at it
curl localhost:8000/reviews/<id> -H "X-API-Key: $API_KEY"

# approve it (or use "edit" with edited_draft, or "reject")
curl -X POST localhost:8000/reviews/<id>/decision -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" -d '{"action": "approve"}'
```

| Endpoint | What it does |
|---|---|
| `POST /reviews` | Starts a review from `{pr_url}` and returns the id and draft |
| `GET /reviews/{id}` | Shows the status and draft |
| `POST /reviews/{id}/decision` | Approves, edits or rejects. Returns 409 if the review isn't waiting for approval |
| `GET /health` | Liveness check |

## Running with Docker

```bash
docker build -t pr-agent .
docker run --env-file .env -p 8000:8000 -v pr_agent_data:/data pr-agent
```

It runs as a non-root user, and the database sits on a mounted volume so it survives container restarts.

## Safety choices

- **A human always decides.** There's no auto-merge and no auto-fix commits. It only drafts comments.
- **Minimal token.** I use a fine-grained token limited to my test repos.
- **Diffs are treated as data.** The prompt tells the model to ignore any instructions hidden in a PR, and the output must be structured JSON.
- **No made-up line numbers.** Every comment is checked against the real diff, and anything that doesn't match is retried and then dropped.
- **No double posting.** A saved flag, a database table and a hidden marker in the review all stop a double approve or a restart from posting twice.
- **Linting is read-only.** `ruff` runs on a temp copy with a timeout. I never execute code from a PR.
- **Failures are explained.** Rate limits, missing PRs and LLM errors end the run with a clear message instead of a crash.

## Evaluation

`python tests/eval/run_eval.py` runs every PR listed in `tests/eval/cases.json` in dry-run mode with auto-approve. It writes the results to `tests/eval/results.md`. Some of the cases are clean PRs, so I can see how often it flags things that aren't problems.

| Metric | Result |
|---|---|
| PRs evaluated | _N_ |
| Precision | _X%_ |
| Recall | _Y%_ |
| Median latency | _Z s_ |
| Tokens (in / out) | _…_ |

### A failure I hit and fixed

_Write one real failure here, such as hallucinated line numbers. Say what went wrong, what I changed, and the numbers before and after._

## Project layout
PR-Review-Agent/
├── pr_agent/ # the LangGraph agent and API
│ ├── api.py # FastAPI endpoints (reviews, decisions, health)
│ ├── graph.py # graph wiring and the SQLite checkpointer
│ ├── nodes.py # fetch, analyze, lint, draft, validate, approve, post
│ ├── state.py # ReviewState TypedDict
│ ├── config.py # retry cap, diff size limit, DB path
│ ├── diffutil.py # PR URL parsing and diff line validation
│ ├── github_client.py # fetching PRs and posting reviews
│ ├── linter.py # read-only ruff run in a temp directory
│ ├── llm.py # model calls and token counting
│ └── store.py # idempotency table for posted reviews
├── app/ # earlier prototype pieces
│ ├── config.py
│ ├── diffmap.py
│ ├── llm.py
│ └── schemas.py
├── scripts/
│ └── try_draft.py # quick manual drafting run
├── tests/
│ ├── eval/ # cases.json and run_eval.py
│ ├── test_diffmap.py
│ ├── test_tools.py
│ ├── test_units.py
│ └── test_validate.py
├── cli.py # fetch and lint one PR from the terminal
├── config.py
├── tools.py
├── dockerfile
└── .gitignore


## Tests

```bash
pytest -q
```

The restart test starts a review, rebuilds the graph from the same database to simulate a restart, then approves. It checks that the review was posted exactly once.

## Limitations

- Linting covers Python only. Other languages rely on the LLM alone.
- SQLite is fine for local use. For production I'd switch to Postgres.
- Very large diffs get truncated, so files past the limit aren't reviewed.
- If I edit a draft, my text replaces the whole review and the inline comments are dropped.
- It's built for one user with a single shared API key.

## License

MIT