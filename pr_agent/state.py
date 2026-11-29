# pr_agent/state.py
from typing import TypedDict, Optional

class ReviewState(TypedDict, total=False):
    pr_url: str
    thread_id: str
    dry_run: bool
    diff: str
    head_sha: str
    valid_lines: dict          # {"path": [new line numbers]}
    lint: list                 # [{"path","line","code","message"}]
    draft: Optional[dict]      # {"summary": str, "comments": [{"path","line","body"}]}
    feedback: list             # validation problems fed back to the LLM
    decision: Optional[dict]   # {"action": ..., "edited_draft": ...}
    attempts: int
    posted: bool
    review_id: Optional[str]
    error: Optional[str]