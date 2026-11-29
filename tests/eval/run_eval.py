# eval/run_eval.py
import json, time, statistics, uuid, pathlib
from langgraph.types import Command
from pr_agent.graph import build_graph
from pr_agent import llm

TOL = 3  # line tolerance for matching a comment to a labelled issue

def main():
    cases = json.load(open("eval/cases.json"))
    g = build_graph("eval/eval.db")
    rows, tp, n_pred, n_exp, lat = [], 0, 0, 0, []
    for c in cases:
        tid = uuid.uuid4().hex[:10]; cfg = {"configurable": {"thread_id": tid}}
        before = dict(llm.USAGE); t0 = time.time()
        g.invoke({"pr_url": c["pr_url"], "thread_id": tid, "dry_run": True,
                  "attempts": 0, "posted": False, "feedback": []}, cfg)
        s = g.get_state(cfg)
        if s.next:
            g.invoke(Command(resume={"action": "approve"}), cfg)
            s = g.get_state(cfg)
        dt = time.time() - t0; v = s.values
        preds = (v.get("draft") or {}).get("comments", [])
        exp = c["expected"]
        matched = sum(any(p["path"] == e["path"] and abs(p["line"] - e["line"]) <= TOL for p in preds) for e in exp)
        good_preds = sum(any(p["path"] == e["path"] and abs(p["line"] - e["line"]) <= TOL for e in exp) for p in preds)
        tp += good_preds; n_pred += len(preds); n_exp += len(exp); lat.append(dt)
        rows.append((c["id"], len(exp), len(preds), matched, good_preds, round(dt, 1),
                     v.get("attempts"), v.get("error") or "", llm.USAGE["in"] - before["in"], llm.USAGE["out"] - before["out"]))
    prec = tp / n_pred if n_pred else 0
    rec = sum(r[3] for r in rows) / n_exp if n_exp else 0
    clean_fp = sum(1 for r in rows if r[1] == 0 and r[2] > 0)
    n_clean = sum(1 for r in rows if r[1] == 0)
    tin = sum(r[8] for r in rows); tout = sum(r[9] for r in rows)
    out = ["# Eval results\n", f"- PRs: {len(rows)}", f"- Precision: {prec:.2%}", f"- Recall: {rec:.2%}",
           f"- Clean PRs with false positives: {clean_fp}/{n_clean}",
           f"- Median latency: {statistics.median(lat):.1f}s", f"- Tokens in/out: {tin}/{tout}",
           f"- Errors: {sum(1 for r in rows if r[7])}", "",
           "| id | expected | predicted | recalled | correct preds | sec | attempts | error | tok in | tok out |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    pathlib.Path("eval/results.md").write_text("\n".join(out))

if __name__ == "__main__":
    main()