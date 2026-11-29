# pr_agent/api.py
import os, uuid
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel
from langgraph.types import Command
from .graph import build_graph

app = FastAPI(title="PR Review Agent")
graph = build_graph()

def auth(x_api_key: str = Header(...)):
    if x_api_key != os.environ.get("API_KEY"):
        raise HTTPException(401, "bad api key")

class NewReview(BaseModel):
    pr_url: str
    dry_run: bool = False

class Decision(BaseModel):
    action: str  # approve | edit | reject
    edited_draft: str | None = None

def cfg(i): return {"configurable": {"thread_id": i}}

def status_of(snap):
    v = snap.values
    if not v: return "not_found"
    if v.get("error"): return "failed"
    if v.get("posted"): return "posted"
    if snap.next: return "awaiting_approval"
    if (v.get("decision") or {}).get("action") == "reject": return "rejected"
    return "done"

@app.get("/health")
def health(): return {"ok": True}

@app.post("/reviews", dependencies=[Depends(auth)])
def create(body: NewReview):
    tid = uuid.uuid4().hex[:12]
    graph.invoke({"pr_url": body.pr_url, "thread_id": tid, "dry_run": body.dry_run,
                  "attempts": 0, "posted": False, "feedback": []}, cfg(tid))
    snap = graph.get_state(cfg(tid))
    return {"id": tid, "status": status_of(snap), "draft": snap.values.get("draft"),
            "error": snap.values.get("error")}

@app.get("/reviews/{rid}", dependencies=[Depends(auth)])
def get(rid: str):
    snap = graph.get_state(cfg(rid))
    st = status_of(snap)
    if st == "not_found": raise HTTPException(404, "unknown review")
    v = snap.values
    return {"id": rid, "status": st, "draft": v.get("draft"), "error": v.get("error"),
            "review_id": v.get("review_id")}

@app.post("/reviews/{rid}/decision", dependencies=[Depends(auth)])
def decide(rid: str, d: Decision):
    if d.action not in ("approve", "edit", "reject"):
        raise HTTPException(422, "action must be approve|edit|reject")
    if d.action == "edit" and not d.edited_draft:
        raise HTTPException(422, "edited_draft required for edit")
    snap = graph.get_state(cfg(rid))
    if status_of(snap) != "awaiting_approval":
        raise HTTPException(409, f"review is {status_of(snap)}, not awaiting approval")
    graph.invoke(Command(resume=d.model_dump()), cfg(rid))
    snap = graph.get_state(cfg(rid))
    return {"id": rid, "status": status_of(snap), "error": snap.values.get("error"),
            "review_id": snap.values.get("review_id")}