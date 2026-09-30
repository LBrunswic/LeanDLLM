"""C2/C1 mechanical check: model view == source up to pointer substitution; captured text is a suffix of deps[j].

usage: python c2check.py ROW
"""
import json, re, sys

D = "/data/scmd/scratch/v5c-review/dossiers"
i = int(sys.argv[1])
d = json.load(open(f"{D}/row_{i}.json"))
deps = [s["premise"] for s in d["slots"]]
ID = r"(@?[^\s()\[\]{}⟨⟩,:;]+?)"


def check(view, src, label, collapse=False):
    parts = re.split(r"⟦P(\d+)⟧", view)
    rx, js = "", []
    for k, p in enumerate(parts):
        if k % 2 == 0:
            lit = re.escape(p)
            if collapse:
                lit = re.sub(r"(\\ )+|\\\n", r"\\s+", lit)
            rx += lit
        else:
            js.append(int(p))
            rx += ID
    m = re.fullmatch(rx, src, flags=re.S)
    if not m:
        # find first divergence for reporting
        a, b = view, src
        print(f"{label}: NO FULL MATCH (lengths view {len(view)} src {len(src)})")
        # progressive: longest prefix of parts that matches
        acc = ""
        for k, p in enumerate(parts):
            acc_try = acc + (re.escape(p) if k % 2 == 0 else ID)
            if not re.match(acc_try, src, flags=re.S):
                print("   diverges in part", k, repr(p[:120]))
                mm = re.match(acc, src, flags=re.S)
                pos = mm.end() if mm else 0
                print("   source there:", repr(src[pos:pos + 160]))
                break
            acc = acc_try
        return
    bad = []
    for j, cap in zip(js, m.groups()):
        dep = deps[j] if j < len(deps) else None
        c = cap.lstrip("@")
        if dep is None or not (dep == c or dep.endswith("." + c) or c.endswith(dep.split(".")[-1]) and dep.endswith(c.split(".")[-1])):
            bad.append((j, cap, dep))
    print(f"{label}: FULL MATCH, {len(js)} pointers; suspicious captures: {bad}")


check(d["proof_model_view"], d["proof_source"] or "", "PROOF")
stmt = d["stmt_source"] or ""
tv = d["target_model_view"]
# target: drop the leading full name from the view; drop attributes/keyword/written name from the source
from_name = tv.split(" ", 1)[1] if " " in tv else ""
s2 = re.sub(r"\s+", " ", stmt).strip()
print("TARGET view head:", tv[:100])
print("SOURCE head     :", s2[:100])

# ---- target check (C1) ----
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.lean.verify import strip_attributes
s = re.sub(r"\s+", " ", strip_attributes(stmt)).strip()
kw = re.match(r"((?:private|protected|noncomputable|scoped|local|nonrec|partial|unsafe)\s+)*(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b\s*", s)
if kw:
    s_after_kw = s[kw.end():]
else:
    s_after_kw = s
k = 0
while k < len(s_after_kw) and not s_after_kw[k].isspace() and s_after_kw[k] not in "(:{[⦃":
    k += 1
src_rest = s_after_kw[k:].lstrip()
view_rest = tv.split(" ", 1)[1] if " " in tv else ""
check(view_rest, src_rest, "TARGET(rest)", collapse=True)
print("   source keyword:", kw.group(0).strip() if kw else None)
