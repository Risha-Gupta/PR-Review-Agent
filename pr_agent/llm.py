# pr_agent/llm.py
from langchain_openai import ChatOpenAI
from .config import MODEL

USAGE = {"in": 0, "out": 0}
_llm = None

def generate(system: str, user: str) -> str:
    global _llm
    _llm = _llm or ChatOpenAI(model=MODEL, temperature=0, timeout=60, max_retries=2)
    resp = _llm.invoke([("system", system), ("user", user)])
    u = getattr(resp, "usage_metadata", None) or {}
    USAGE["in"] += u.get("input_tokens", 0); USAGE["out"] += u.get("output_tokens", 0)
    return resp.content