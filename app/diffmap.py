import re
from dataclasses import dataclass, field

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

@dataclass
class FileMap:
    added: set[int] = field(default_factory=set)      # commentable lines
    context: set[int] = field(default_factory=set)
    rendered: str = ""                                # numbered patch for the prompt

def parse_patch(patch: str | None) -> FileMap:
    fm = FileMap()
    if not patch:
        return fm
    out, new_ln = [], None
    for raw in patch.splitlines():
        m = HUNK_RE.match(raw)
        if m:
            new_ln = int(m.group(1))
            out.append(raw)
            continue
        if new_ln is None or raw.startswith("\\"):   # "\ No newline at end of file"
            continue
        if raw.startswith("+"):
            fm.added.add(new_ln)
            out.append(f"L{new_ln} + {raw[1:]}")
            new_ln += 1
        elif raw.startswith("-"):
            out.append(f"     - {raw[1:]}")           # removed: no new-side number
        else:
            fm.context.add(new_ln)
            out.append(f"L{new_ln}   {raw[1:]}")
            new_ln += 1
    fm.rendered = "\n".join(out)
    return fm

def build_diff_map(files: list[dict]) -> dict[str, FileMap]:
    """files: [{'filename','status','patch'}, ...] from tools.get_pr_diff"""
    return {f["filename"]: parse_patch(f.get("patch")) for f in files
            if f.get("status") != "removed"}

def render_diff(dmap: dict[str, FileMap], max_chars: int = 60_000) -> tuple[str, list[str]]:
    parts, skipped, used = [], [], 0
    for name, fm in dmap.items():
        if not fm.rendered:
            continue
        block = f"=== FILE: {name} ===\n{fm.rendered}\n"
        if used + len(block) > max_chars:
            skipped.append(name)
            continue
        parts.append(block); used += len(block)
    return "\n".join(parts), skipped

def validate_findings(findings, dmap, allow_context=False):
    kept, dropped, seen = [], [], set()
    for f in findings:
        fm = dmap.get(f.file)
        ok = fm is not None and (f.line in fm.added or (allow_context and f.line in fm.context))
        key = (f.file, f.line, f.message.strip().lower())
        if not ok:
            dropped.append((f, "line_not_in_diff" if fm else "unknown_file"))
        elif key in seen:
            dropped.append((f, "duplicate"))
        else:
            seen.add(key); kept.append(f)
    return kept, dropped