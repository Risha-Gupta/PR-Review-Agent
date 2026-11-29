from app.diffmap import parse_patch, validate_findings, build_diff_map
from app.schemas import Finding

PATCH = """@@ -1,3 +1,4 @@
 import os
-import sys
+import json
+import re
 x = 1
@@ -10,2 +11,3 @@ def f():
     a = 1
+    b = eval(input())
     return a"""

def test_added_line_numbers():
    fm = parse_patch(PATCH)
    assert fm.added == {2, 3, 12}
    assert 1 in fm.context and 4 in fm.context

def test_rendered_has_numbers_and_no_removed_number():
    r = parse_patch(PATCH).rendered
    assert "L12 +     b = eval(input())" in r
    assert "- import sys" in r and "L1" in r

def test_empty_and_binary_patch():
    assert parse_patch(None).added == set()
    assert parse_patch("").rendered == ""

def mk(file, line, msg="something wrong here"):
    return Finding(file=file, line=line, severity="low", message=msg)

def test_validation_drops_hallucinations():
    dmap = build_diff_map([{"filename": "a.py", "status": "modified", "patch": PATCH}])
    good, bad = mk("a.py", 12), mk("a.py", 99)
    ghost, ctx = mk("zzz.py", 12), mk("a.py", 1)
    dup = mk("a.py", 12)
    kept, dropped = validate_findings([good, bad, ghost, ctx, dup], dmap)
    assert kept == [good]
    assert {r for _, r in dropped} == {"line_not_in_diff", "unknown_file", "duplicate"}

def test_context_allowed_when_flag_set():
    dmap = build_diff_map([{"filename": "a.py", "status": "modified", "patch": PATCH}])
    kept, _ = validate_findings([mk("a.py", 1)], dmap, allow_context=True)
    assert len(kept) == 1