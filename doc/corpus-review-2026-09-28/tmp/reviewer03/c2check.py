"""Reviewer 03: C2/C1 mechanical aid. Compare a stream's decoded view with its source text, masking
pointers and any written identifier that names a dep (suffix match on dotted components), then report
line-level differences. Read-only. usage: python c2check.py <row> [proof|target]
"""
import difflib, json, re, sys

row = int(sys.argv[1]); which = sys.argv[2] if len(sys.argv) > 2 else "proof"
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
view = d["proof_model_view"] if which == "proof" else d["target_model_view"]
src = d["proof_source"] if which == "proof" else d["stmt_source"]
suffixes = set()
for n in deps:
    parts = n.split(".")
    for k in range(len(parts)):
        suffixes.add(".".join(parts[k:]))
IDENT = re.compile(r"[@]?[A-Za-z_Ͱ-Ͽᴀ-ᶿ℀-⅏𝒪-𝓏][\w.'!?₀-ₜᵢ-ᵪ]*")

def mask_src(s):
    def f(m):
        t = m.group(0).lstrip("@")
        return "§" if t in suffixes or t.split(".")[0] in suffixes and False else m.group(0)
    return IDENT.sub(f, s)

v = re.sub(r"⟦P\d+⟧", "§", view)
s = mask_src(src)
if which == "target":
    # target = own name + stmt without keyword/name; compare from the first binder/colon on
    s = re.sub(r"\s+", " ", s).strip()
    v = re.sub(r"\s+", " ", v).strip()
    print("VIEW:", v[:400]); print("SRC :", s[:400])
    sm = difflib.SequenceMatcher(a=s, b=v, autojunk=False)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op != "equal":
            print(op, repr(s[a0:a1][:200]), "->", repr(v[b0:b1][:200]))
    sys.exit()
vl, sl = v.splitlines(), s.splitlines()
print(f"lines view={len(vl)} src={len(sl)}")
bad = 0
for op, a0, a1, b0, b1 in difflib.SequenceMatcher(a=sl, b=vl, autojunk=False).get_opcodes():
    if op == "equal":
        continue
    bad += 1
    print("==", op)
    for x in sl[a0:a1]: print("  SRC :", x)
    for x in vl[b0:b1]: print("  VIEW:", x)
print("differing blocks:", bad)
