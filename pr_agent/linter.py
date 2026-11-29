# pr_agent/linter.py
import json, subprocess, tempfile, pathlib
from .config import LINT_TIMEOUT

def run_ruff(py_files: dict, valid_lines: dict) -> list[dict]:
    if not py_files:
        return []
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        for name, text in py_files.items():
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        try:
            r = subprocess.run(
                ["ruff", "check", "--output-format", "json", "--no-cache", "--isolated", "."],
                cwd=td, capture_output=True, text=True, timeout=LINT_TIMEOUT)
        except subprocess.TimeoutExpired:
            return [{"path": "-", "line": 0, "code": "TIMEOUT", "message": "linter timed out"}]
        try:
            raw = json.loads(r.stdout or "[]")
        except json.JSONDecodeError:
            return []
    out = []
    for it in raw:
        path = str(pathlib.Path(it["filename"]).relative_to(td)) if it["filename"].startswith(td) else it["filename"]
        line = it["location"]["row"]
        if line in valid_lines.get(path, []):          # only lines touched by the PR
            out.append({"path": path, "line": line, "code": it["code"], "message": it["message"]})
    return out[:50]